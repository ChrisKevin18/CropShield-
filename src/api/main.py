from contextlib import asynccontextmanager
from hashlib import sha256
import os
from urllib.parse import urlsplit
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile, Request
from fastapi.responses import FileResponse, JSONResponse, Response, RedirectResponse
from src.api.speech import Speech, synthesize
from pydantic import ValidationError
from sqlalchemy import or_, select, text, update, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.datastructures import Headers

from config.config import DATABASE_URL, HOSTED, MAX_UPLOAD, RUNTIME
from database.database import initialize, session_factory
from database.models import (AdditionalCaseImage, Crop, CropProfile, RemovedCrop, DailyMonitoring, DiseasePrediction, ModelVersion,
                             SeverityRecord, TrainingLabel, UnknownDiseaseCase, UploadedImage, WeeklyCheck, utc_now)
from src.api.auth import authenticate, bearer, require_role
from src.api.weather import Place, current_weather
from src.recommendations.recommendation_engine import explain
from src.api.schemas import CaptureInput, CaseInput, CaseUpdate, CropInput, ReviewInput, WeeklyCheckInput
from src.api.storage import MIMES, original_path, upload_content, write_transaction
from src.monitoring.crop_monitor import compare_observations
from src.prediction.predict import Predictor
from src.severity.severity_estimator import analyze_severity
from src.unknown_disease.expert_review import review_case
from src.unknown_disease.unknown_case_handler import apply_details, case_details, record_case

from src.monitoring.growth import stage_of
from src.recommendations.advice import AdviceRequest, ChatRequest, chat_answer, prioritize
from src.monitoring.weekly_check import summarize_week

LIMIT = MAX_UPLOAD + 256 * 1024
WEEKLY_LIMIT = 4 * MAX_UPLOAD + 1024 * 1024
PRIVATE = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


class LimitRequestBody:
    def __init__(self, app, hosted=False):
        self.app = app
        self.hosted = hosted

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PATCH", "PUT"}:
            await self.app(scope, receive, send)
            return
        limit = 4_000_000 if self.hosted else WEEKLY_LIMIT if scope["path"] == "/crop-monitoring/weekly" else LIMIT
        length = Headers(scope=scope).get("content-length")
        if length is not None and (not length.isascii() or not length.isdecimal() or len(length) > 16):
            await JSONResponse({"detail": "Invalid Content-Length."}, 400)(scope, receive, send)
            return
        if length is not None and int(length) > limit:
            await JSONResponse({"detail": "Request exceeds upload limit."}, 413)(scope, receive, send)
            return
        received = 0

        async def bounded_receive():
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > limit:
                raise HTTPException(413, "Request exceeds upload limit.")
            return message

        await self.app(scope, bounded_receive, send)


def form_json(schema, value):
    if len(value) > 20000:
        raise HTTPException(422, "Metadata exceeds the character limit.")
    try:
        return schema.model_validate_json(value)
    except ValidationError as exc:
        raise HTTPException(422, exc.errors(include_context=False, include_input=False)) from exc


def create_app(factory=None, upload_dir=None, predictor=None, local_dashboard=False, dashboard_enabled=None,
               hosted=False, objects=None):
    if hosted:
        from sqlalchemy.engine import make_url
        from src.prediction.hosted import HostedPredictor

        if factory is None and make_url(DATABASE_URL).get_backend_name() in ("postgres", "postgresql"):
            factory = session_factory()
        if objects is None:
            from src.api.object_storage import PrivateObjects
            objects = PrivateObjects()
        predictor = predictor or HostedPredictor(objects, os.getenv("CROPSHIELD_RELEASE_SHA256"))
        dashboard_enabled = True
        local_dashboard = False
    else:
        factory = factory or session_factory()
    upload_dir = Path(upload_dir or RUNTIME / "uploads")
    predictor = predictor or Predictor()
    if dashboard_enabled is None:
        dashboard_enabled = os.getenv("CROPSHIELD_ENABLE_DASHBOARD", "").casefold() in {"1", "true", "yes"}
    dashboard_enabled = dashboard_enabled or local_dashboard

    @asynccontextmanager
    async def lifespan(_):
        if not hosted:
            initialize(factory)
        yield

    app = FastAPI(title="CropShield AI", version="0.1.0", lifespan=lifespan)
    app.add_middleware(LimitRequestBody, hosted=hosted)
    if local_dashboard:
        from starlette.middleware.trustedhost import TrustedHostMiddleware
        from src.api.auth import provision
        from secrets import token_hex
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def private_responses(request, call_next):
        response = await call_next(request)
        for key, value in PRIVATE.items():
            response.headers[key] = value
        return response

    def db_session():
        if factory is None:
            raise HTTPException(503, "PostgreSQL is not configured.")
        with factory() as session:
            try:
                yield session
            except SQLAlchemyError as exc:
                session.rollback()
                raise HTTPException(503, "Database operation unavailable.") from exc

    def current_user(session=Depends(db_session), credentials=Depends(bearer)):
        return authenticate(session, credentials)

    def farmer(account=Depends(current_user)):
        return require_role(account, "farmer")

    def expert(account=Depends(current_user)):
        return require_role(account, "expert")

    def farmer_crop(session, crop_id, owner):
        crop = session.get(Crop, crop_id)
        if crop is None or crop.farmer_id != owner.id:
            raise HTTPException(404, "Crop not found.")
        return crop

    def accessible_case(session, case_id, user):
        case = session.get(UnknownDiseaseCase, case_id)
        if case is None or (user.role != "expert" and case.farmer_id != user.id):
            raise HTTPException(404, "Case not found.")
        return case

    def run_prediction(image, crop):
        result, candidates = predictor.predict(image,crop)
        if hosted and "model_not_available" in result.get("reasons",()):
            raise HTTPException(503, "The verified disease model is unavailable.")
        return result,candidates

    def store_analysis(session, image, outcome, candidates, severity=None):
        session.add(DiseasePrediction(image_id=image.id, outcome=outcome, internal_candidates=candidates))
        if severity is not None:
            session.add(SeverityRecord(image_id=image.id, outcome=severity))

    @app.get("/", include_in_schema=False)
    def dashboard():
        if dashboard_enabled:
            endpoint = urlsplit(getattr(objects,"endpoint",None) or "")
            storage_origin = ("https://" + endpoint.netloc) if endpoint.scheme=="https" and endpoint.netloc else ""
            csp = ("default-src 'self'; img-src 'self' blob:; media-src 'self' blob:; script-src 'self'; "
                   f"connect-src 'self' {storage_origin}; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
            return FileResponse(Path(__file__).with_name("dashboard.html"),media_type="text/html",
                                headers={"Content-Security-Policy":csp})
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=app.docs_url)

    if dashboard_enabled:
        @app.get("/ui/{asset}", include_in_schema=False)
        def ui(asset: str):
            if asset not in {"languages.js", "dashboard.js", "assistant.js", "field.js", "icon-192.png", "icon-512.png"}:
                raise HTTPException(404)
            media_type = "image/png" if asset.endswith(".png") else "text/javascript"
            return FileResponse(Path(__file__).with_name(asset), media_type=media_type)

        @app.get("/manifest.webmanifest", include_in_schema=False)
        def manifest():
            return FileResponse(Path(__file__).with_name("manifest.webmanifest"),
                                media_type="application/manifest+json")

        @app.get("/service-worker.js", include_in_schema=False)
        def service_worker():
            return FileResponse(Path(__file__).with_name("service-worker.js"),
                                media_type="text/javascript",
                                headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})

    if local_dashboard:
        @app.post("/local/session", include_in_schema=False)
        def local_session(request: Request, session=Depends(db_session)):
            if (request.client.host != "127.0.0.1"
                    or request.headers.get("origin") not in {"http://127.0.0.1:8000", "http://localhost:8000"}
                    or request.headers.get("origin") != "http://" + request.headers.get("host", "")
                    or request.headers.get("x-cropshield") != "dashboard"):
                raise HTTPException(403, "Open the local dashboard.")
            return {"token": provision(session, "local-" + token_hex(12), "farmer")}

    @app.get("/health")
    def health(session=Depends(db_session)):
        try:
            session.execute(text("SELECT 1"))
            if hosted:
                session.execute(text("SELECT 1 FROM farmers LIMIT 1"))
        except SQLAlchemyError as exc:
            raise HTTPException(503, "Database unavailable or not initialized.") from exc
        try:
            registry = predictor.check_assets() if hosted else predictor.registry()
        except (OSError, ValueError, KeyError) as exc:
            raise HTTPException(503, "Verified model assets or object storage unavailable.") from exc
        return {"status": "ok", "model_configured": bool(registry),
                "model_versions": registry.get("models", {}), "local_preview": registry.get("local_preview", False),
                "dashboard_auth": "local" if local_dashboard else "token", "hosted_uploads": hosted}

    @app.post("/speech")
    def speech(payload: Speech, owner=Depends(farmer)):
        try:
            return Response(synthesize(payload),media_type="audio/wav")
        except (ImportError, OSError, RuntimeError) as exc:
            raise HTTPException(503, "voice_unavailable") from exc

    @app.post("/weather/current")
    def weather(place: Place, owner=Depends(farmer)):
        return current_weather(place)

    @app.post("/scan/preview")
    def preview(file: UploadFile = File(), crop_type: str = Form(min_length=1, max_length=80), capture: str = Form("{}"),
                owner=Depends(farmer)):
        """Evaluate a frame without adding a monitoring record or expert case."""
        _, image, _ = upload_content(file)
        outcome, _ = run_prediction(image, crop_type)
        details = form_json(CaptureInput, capture).model_dump(mode="json")
        outcome["analysis"] = explain(outcome, details)
        return {"prediction": outcome, "severity": analyze_severity(image), "capture":details,
                "growth":stage_of(outcome.get("detected_crop") or crop_type, details)}

    @app.post("/predict")
    def predict(file: UploadFile = File(), crop_type: str | None = Form(None, max_length=80),
                owner=Depends(farmer), session=Depends(db_session)):
        data, image, fmt = upload_content(file)
        outcome, candidates = run_prediction(image, crop_type)
        result = dict(outcome, analysis=explain(outcome, {}))
        with (write_transaction(session, upload_dir, objects) if hosted else write_transaction(session, upload_dir)) as store:
            saved = store.save(owner.id, data, fmt)
            store_analysis(session, saved, outcome, candidates)
            result["image_id"] = saved.id
            if result["status"] == "unknown":
                result["case_id"] = record_case(session, saved, crop_type).id
        return result

    @app.post("/severity")
    def severity(file: UploadFile = File(), owner=Depends(farmer), session=Depends(db_session)):
        data, image, fmt = upload_content(file)
        outcome = analyze_severity(image)
        with (write_transaction(session, upload_dir, objects) if hosted else write_transaction(session, upload_dir)) as store:
            saved = store.save(owner.id, data, fmt)
            session.add(SeverityRecord(image_id=saved.id, outcome=outcome))
        return {"image_id": saved.id, **outcome}

    @app.post("/crops", status_code=201)
    def create_crop(payload: CropInput, owner=Depends(farmer), session=Depends(db_session)):
        crop = Crop(farmer_id=owner.id, name=payload.name, crop_type=payload.crop_type)
        profile = payload.profile.model_dump(mode="json", exclude_none=True) if payload.profile else {}
        if payload.profile:
            from src.monitoring.growth import SIGNS, STAGES
            stages = STAGES.get(crop.crop_type.casefold(), "").split()
            if (not stages or (profile.get("stage") and profile["stage"] not in stages)
                    or (profile.get("growth_sign") and SIGNS.get(profile["growth_sign"]) not in stages)):
                raise HTTPException(422, "Choose a supported crop and growth observation.")
        session.add(crop)
        if profile:
            session.flush()
            session.add(CropProfile(crop_id=crop.id, details=profile))
        session.commit()
        return {"crop_id": crop.id, "name": crop.name, "crop_type": crop.crop_type,
                "created_at": crop.created_at,
                "field_id": profile.get("field_id"), "profile": {k:v for k,v in profile.items() if k!="field_location"}}

    @app.delete("/crops/{crop_id}", status_code=204)
    def remove_crop(crop_id: str, owner=Depends(farmer), session=Depends(db_session)):
        crop = farmer_crop(session, crop_id, owner)
        if session.get(RemovedCrop, crop.id) is None:
            try:
                session.add(RemovedCrop(crop_id=crop.id))
                session.commit()
            except IntegrityError:
                session.rollback()
                if session.get(RemovedCrop, crop.id) is None:
                    raise
        return Response(status_code=204)

    @app.get("/crops")
    def crops(owner=Depends(farmer), session=Depends(db_session)):
        rows = session.execute(select(Crop,DailyMonitoring.capture,CropProfile.details).outerjoin(CropProfile,CropProfile.crop_id==Crop.id)
            .outerjoin(DailyMonitoring,DailyMonitoring.image_id==Crop.baseline_image_id)
            .where(Crop.farmer_id==owner.id, ~Crop.id.in_(select(RemovedCrop.crop_id))).order_by(Crop.created_at))
        return [{"crop_id": crop.id, "name": crop.name, "crop_type": crop.crop_type,
                 "created_at": crop.created_at,
                 "field_id": (capture or {}).get("field_id") or (profile or {}).get("field_id"),
                 "profile": {k:v for k,v in (profile or {}).items() if k!="field_location"}} for crop,capture,profile in rows]

    def observations_query(crop_id, include_weekly=False):
        query = (select(DailyMonitoring, DiseasePrediction.outcome, SeverityRecord.outcome)
                .join(DiseasePrediction, DiseasePrediction.image_id == DailyMonitoring.image_id)
                .join(SeverityRecord, SeverityRecord.image_id == DailyMonitoring.image_id)
                .where(DailyMonitoring.crop_id == crop_id))
        if not include_weekly:
            query = query.where(DailyMonitoring.capture["weekly_check_id"].as_string().is_(None))
        return query

    def observation(row):
        day, prediction, severity_info = row
        return {"id": day.id, "image_id": day.image_id, "captured_at": day.captured_at,
                "growth":stage_of(day.capture.get("growth_crop") or (prediction.get("classification") or {}).get("crop"),day.capture),
                "capture": day.capture, "prediction": prediction, "severity": severity_info}

    @app.post("/crop-monitoring/upload", status_code=201)
    def monitoring_upload(crop_id: str = Form(max_length=32), file: UploadFile = File(),
                          capture: str = Form("{}"), owner=Depends(farmer), session=Depends(db_session)):
        crop = farmer_crop(session, crop_id, owner)
        parameters = form_json(CaptureInput, capture)
        profile = session.get(CropProfile, crop.id)
        if profile:
            identity = {k:v for k,v in profile.details.items() if k in ("field_id","variety","planting_date")}
            parameters = CaptureInput.model_validate({**identity, **parameters.model_dump(exclude_none=True)})
        data, image, fmt = upload_content(file)
        outcome, candidates = run_prediction(image, crop.crop_type)
        details = parameters.model_dump(mode="json")
        outcome["analysis"] = explain(outcome, details)
        if parameters.weather_celsius is not None:
            outcome["reported_weather"] = {"celsius":parameters.weather_celsius,"time":parameters.weather_time}
        severity_info = analyze_severity(image)
        case_id = None
        with (write_transaction(session, upload_dir, objects) if hosted else write_transaction(session, upload_dir)) as store:
            saved = store.save(owner.id, data, fmt)
            store_analysis(session, saved, outcome, candidates, severity_info)
            day = DailyMonitoring(crop_id=crop.id, image_id=saved.id,
                                  captured_at=parameters.captured_at or saved.uploaded_at,
                                  capture={**details,"growth_crop":crop.crop_type})
            session.add(day)
            session.execute(update(Crop).where(Crop.id == crop.id, Crop.baseline_image_id.is_(None))
                            .values(baseline_image_id=saved.id))
            if outcome["status"] == "unknown":
                details = parameters.model_dump(include=set(CaseInput.model_fields), exclude_none=True, mode="json")
                case_id = record_case(session, saved, crop.crop_type, details).id
        return {**observation((day, outcome, severity_info)), "case_id": case_id}

    @app.post("/crop-monitoring/weekly", status_code=201)
    def weekly_upload(crop_id: str = Form(max_length=32), files: list[UploadFile] = File(),
                      metadata: str = Form("{}"), owner=Depends(farmer), session=Depends(db_session)):
        source_crop = farmer_crop(session, crop_id, owner)
        request = form_json(WeeklyCheckInput, metadata)
        if len(files) != len(request.captures) or (request.capture_mode == "fixed_burst" and len(files) != 5):
            raise HTTPException(422, "Submit matching capture details for each photo.")
        if request.new_plant_id and request.capture_mode != "fixed_burst":
            raise HTTPException(422, "Use the five-photo camera session for a new plant.")
        crop = source_crop
        new_plant = False
        if request.new_plant_id:
            plant_id = request.new_plant_id.hex
            existing = session.get(Crop, plant_id)
            if existing:
                crop = farmer_crop(session, plant_id, owner)
                link = session.get(CropProfile, plant_id)
                if not link or link.details.get("weekly_parent_id") != source_crop.id:
                    raise HTTPException(409, "That plant ID is already in use.")
            else:
                crop = Crop(id=plant_id, farmer_id=owner.id, crop_type=source_crop.crop_type,
                            name=f"CS-PLANT-{plant_id[:12].upper()}")
                new_plant = True
        if session.get(RemovedCrop, crop.id):
            raise HTTPException(404)
        if session.scalar(select(WeeklyCheck.id).where(
                WeeklyCheck.crop_id == crop.id, WeeklyCheck.week_start == request.week_start.isoformat())):
            raise HTTPException(409, "A weekly check already exists for this plant and week.")

        profile = session.get(CropProfile, source_crop.id if new_plant else crop.id)
        identity = {k:v for k,v in profile.details.items() if k in ("field_id","variety","planting_date")} if profile else {}
        if not identity.get("field_id") and source_crop.baseline_image_id:
            baseline = session.scalar(select(DailyMonitoring).where(DailyMonitoring.image_id==source_crop.baseline_image_id))
            if baseline and baseline.capture.get("field_id"):
                identity["field_id"] = baseline.capture["field_id"]
        location = request.gps.model_dump() if request.gps else (profile.details.get("field_location") if profile else None)
        location_status = ("approximate" if request.gps.accuracy_m is None or request.gps.accuracy_m>100 else "gps") if request.gps else ("field" if location else "unavailable")
        prepared, hashes = [], set()
        for upload, capture in zip(files, request.captures):
            data, image, fmt = upload_content(upload)
            digest = sha256(data).hexdigest()
            if digest in hashes and request.capture_mode != "fixed_burst":
                raise HTTPException(422, "Each weekly photo must be different.")
            hashes.add(digest)
            outcome, candidates = run_prediction(image, crop.crop_type)
            details = {**identity, **capture.model_dump(exclude_none=True, mode="json")}
            outcome["analysis"] = explain(outcome, details)
            severity_info = analyze_severity(image)
            prepared.append({
                "data": data,
                "format": fmt,
                "sha256": digest,
                "capture": details,
                "captured_at": capture.captured_at,
                "prediction": outcome,
                "candidates": candidates,
                "severity": severity_info,
            })

        previous_check = session.scalar(select(WeeklyCheck).where(
            WeeklyCheck.crop_id == crop.id,
            WeeklyCheck.week_start < request.week_start.isoformat()
        ).order_by(WeeklyCheck.week_start.desc()).limit(1))
        previous_photos = []
        if previous_check:
            rows = session.execute(
                observations_query(crop.id, include_weekly=True)
                .where(DailyMonitoring.capture["weekly_check_id"].as_string() == previous_check.id)
            ).all()
            previous_hashes = dict(zip(previous_check.photo_ids, previous_check.photo_hashes))
            previous_photos = [
                {**observation(row), "sha256": previous_hashes.get(row[0].image_id)}
                for row in rows
            ]

        now = utc_now()
        current_photos = [
            {
                "id": f"weekly-{index}",
                "captured_at": photo["capture"].get("captured_at") or now,
                "capture": {**photo["capture"], "field_id": photo["capture"].get("field_id")},
                "prediction": photo["prediction"],
                "severity": photo["severity"],
                "sha256": photo["sha256"],
            }
            for index, photo in enumerate(prepared)
        ]
        report = summarize_week(current_photos, previous_photos)
        report["location_status"] = location_status
        weekly = WeeklyCheck(crop_id=crop.id, week_start=request.week_start.isoformat(),
                             report=report, photo_ids=[], photo_hashes=[])
        try:
            with (write_transaction(session, upload_dir, objects) if hosted else write_transaction(session, upload_dir)) as store:
                if new_plant:
                    session.add(crop)
                    session.flush()
                    inherited = {**identity, "weekly_parent_id":source_crop.id}
                    if profile and profile.details.get("field_location"):
                        inherited["field_location"] = profile.details["field_location"]
                    session.add(CropProfile(crop_id=crop.id, details=inherited))
                session.add(weekly)
                session.flush()
                photo_ids = []
                for photo in prepared:
                    saved = store.save(owner.id, photo["data"], photo["format"])
                    photo_ids.append(saved.id)
                    store_analysis(session, saved, photo["prediction"], photo["candidates"], photo["severity"])
                    session.add(DailyMonitoring(
                        crop_id=crop.id,
                        image_id=saved.id,
                        captured_at=photo["captured_at"] or saved.uploaded_at,
                        capture={**photo["capture"], "growth_crop": crop.crop_type,
                                 "weekly_check_id": weekly.id, "weekly_location":location},
                    ))
                    if photo["prediction"]["status"] == "unknown":
                        details = photo["capture"]
                        case_details = {
                            key: details[key] for key in CaseInput.model_fields
                            if key in details
                        }
                        record_case(session, saved, crop.crop_type, case_details)
                weekly.photo_ids = photo_ids
                weekly.photo_hashes = [photo["sha256"] for photo in prepared]
        except IntegrityError as exc:
            raise HTTPException(409, "A weekly check already exists for this crop and week.") from exc

        return {"id": weekly.id, "crop_id": crop.id, "plant_name":crop.name, "week_start": weekly.week_start,
                "captured_at": min((photo["captured_at"] for photo in prepared if photo["captured_at"]),
                                   default=now),
                "created_at": weekly.created_at, "photo_count": len(weekly.photo_ids), "report": report}

    @app.get("/crop-monitoring/weekly/{crop_id}")
    def weekly_history(crop_id: str, limit: int = Query(52, ge=1, le=200),
                       owner=Depends(farmer), session=Depends(db_session)):
        farmer_crop(session, crop_id, owner)
        reports = list(session.scalars(select(WeeklyCheck).where(WeeklyCheck.crop_id == crop_id)
                                       .order_by(WeeklyCheck.week_start.desc()).limit(limit)))
        result = []
        for row in reports:
            capture = session.execute(
                select(DailyMonitoring.capture)
                .where(DailyMonitoring.image_id.in_(row.photo_ids))
                .order_by(DailyMonitoring.captured_at)
                .limit(1)
            ).scalar_one_or_none() if row.photo_ids else None
            result.append({
                "id": row.id,
                "week_start": row.week_start,
                "captured_at": (capture or {}).get("captured_at") or row.created_at,
                "created_at": row.created_at,
                "photo_ids": row.photo_ids,
                "report": row.report,
            })
        return {"crop_id": crop_id, "reports": result}

    @app.post("/crop-monitoring/{crop_id}/advice/{scan_id}")
    def advice(crop_id:str, scan_id:str, payload:AdviceRequest, owner=Depends(farmer), session=Depends(db_session)):
        farmer_crop(session,crop_id,owner)
        query=observations_query(crop_id)
        row=session.execute(query.where(DailyMonitoring.id==scan_id)).first()
        if row is None:
            raise HTTPException(404)
        prior=session.execute(query.where(DailyMonitoring.captured_at<row[0].captured_at)
                              .order_by(DailyMonitoring.captured_at.desc()).limit(1)).first()
        return prioritize(observation(row),prior[1] if prior else None,payload)

    @app.post("/assistant/chat")
    def assistant_chat(payload: ChatRequest, owner=Depends(farmer), session=Depends(db_session)):
        context = {}
        if payload.crop_id:
            crop = farmer_crop(session, payload.crop_id, owner)
            context["crop"] = crop.crop_type
            profile = session.get(CropProfile, crop.id)
            for key in ("variety", "planting_date", "stage"):
                if profile and profile.details.get(key):
                    context[key] = profile.details[key]
            rows = session.execute(observations_query(crop.id)
                .order_by(DailyMonitoring.captured_at.desc(), DailyMonitoring.id.desc()).limit(2))
            context["previous_predictions"] = []
            for row in rows:
                scan = observation(row)
                prediction = scan["prediction"]
                if not context["previous_predictions"] and scan["growth"].get("stage"):
                    context["stage"] = scan["growth"]["stage"]
                context["previous_predictions"].append({
                    "date": scan["captured_at"][:10],
                    "condition": (prediction.get("classification") or {}).get("label"),
                    "confidence": prediction.get("confidence") if prediction.get("classification") else None,
                })
            weekly = session.scalar(select(WeeklyCheck).where(WeeklyCheck.crop_id==crop.id)
                                    .order_by(WeeklyCheck.week_start.desc()).limit(1))
            if weekly:
                context["weekly"] = {"week":weekly.week_start, **weekly.report}
        if payload.scan_label:
            context["current_preview"] = payload.scan_label
        if payload.temperature is not None:
            context["forecast_context"] = {"temperature_c":payload.temperature,"summary":payload.forecast}
        # Avoid holding a database connection while the external request runs.
        session.rollback()
        return chat_answer(payload, context)

    @app.get("/crop-monitoring/history/{crop_id}")
    def history(crop_id: str, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), newest: bool = False,
                owner=Depends(farmer), session=Depends(db_session)):
        crop = farmer_crop(session, crop_id, owner)
        query = observations_query(crop_id)
        first = session.execute(query.where(DailyMonitoring.image_id == crop.baseline_image_id)).first()
        total = session.scalar(select(func.count()).select_from(DailyMonitoring).where(
            DailyMonitoring.crop_id == crop.id,
            DailyMonitoring.capture["weekly_check_id"].as_string().is_(None)))
        order = [DailyMonitoring.captured_at, DailyMonitoring.id]
        query = query.order_by(*([field.desc() for field in order] if newest else order))
        page = session.execute(query.offset(offset).limit(limit)).all()
        cases = {case.image_id:case for case in session.scalars(select(UnknownDiseaseCase).where(
                 UnknownDiseaseCase.farmer_id==owner.id, UnknownDiseaseCase.image_id.in_([r[0].image_id for r in page])))}
        return {"crop_id": crop_id, "baseline": observation(first) if first else None,
                "total": total, "records": [dict(observation(row), case_id=getattr(cases.get(row[0].image_id),"id",None),
                          review_status=getattr(cases.get(row[0].image_id),"status",None)) for row in page]}

    @app.get("/crop-monitoring/progress/{crop_id}")
    def progress(crop_id: str, owner=Depends(farmer), session=Depends(db_session)):
        crop = farmer_crop(session, crop_id, owner)
        query = observations_query(crop_id)
        first = session.execute(query.where(DailyMonitoring.image_id == crop.baseline_image_id)).first()
        latest = session.execute(query.order_by(DailyMonitoring.captured_at.desc(), DailyMonitoring.id.desc()).limit(2)).all()
        if first is None or len(latest) < 2:
            return {"crop_id": crop_id, "status": "Insufficient history"}
        baseline, current, previous = observation(first), observation(latest[0]), observation(latest[1])
        return {"crop_id": crop_id, "baseline_comparison": compare_observations(baseline, current),
                "previous_comparison": compare_observations(previous, current)}

    @app.get("/recommendations/{disease_name}")
    def recommendation(disease_name: str, crop: str | None = Query(None, max_length=80)):
        matches = predictor.recommendations.search(disease_name, crop)
        if not matches:
            raise HTTPException(404, "Sourced guidance unavailable for this condition.")
        if len(matches) > 1:
            raise HTTPException(409, "Specify the crop for this condition.")
        return matches[0]

    @app.post("/unknown-cases/submit", status_code=201)
    def submit_case(file: UploadFile = File(), metadata: str = Form("{}"),
                    owner=Depends(farmer), session=Depends(db_session)):
        fields = form_json(CaseInput, metadata)
        data, image, fmt = upload_content(file)
        outcome, candidates = run_prediction(image, fields.crop_type)
        with (write_transaction(session, upload_dir, objects) if hosted else write_transaction(session, upload_dir)) as store:
            saved = store.save(owner.id, data, fmt)
            store_analysis(session, saved, outcome, candidates)
            case = record_case(session, saved, fields.crop_type, fields.model_dump(exclude={"crop_type"}))
        return case_details(session, case)

    @app.get("/unknown-cases")
    def unknown_cases(status: str | None = Query(None, max_length=32), limit: int = Query(50, ge=1, le=100),
                      offset: int = Query(0, ge=0), reviewer=Depends(expert), session=Depends(db_session)):
        query = select(UnknownDiseaseCase)
        if status:
            query = query.where(UnknownDiseaseCase.status == status)
        query = query.order_by(UnknownDiseaseCase.uploaded_at.desc(), UnknownDiseaseCase.id).offset(offset).limit(limit)
        return [case_details(session, case, expert=True) for case in session.scalars(query)]

    @app.get("/unknown-cases/{case_id}")
    def get_case(case_id: str, user=Depends(current_user), session=Depends(db_session)):
        return case_details(session, accessible_case(session, case_id, user), expert=user.role == "expert")

    @app.patch("/unknown-cases/{case_id}")
    def update_case(case_id: str, payload: CaseUpdate, owner=Depends(farmer), session=Depends(db_session)):
        case = accessible_case(session, case_id, owner)
        if payload.revision != case.revision:
            raise HTTPException(409, "Case changed. Reload it and retry.")
        fields = payload.model_dump(exclude={"revision"}, exclude_unset=True)
        if case.status in {"Verified", "Unusable Image"} and set(fields) - {"consent_for_training"}:
            raise HTTPException(409, "The final case allows consent updates only.")
        with (write_transaction(session, upload_dir, objects) if hosted else write_transaction(session, upload_dir)):
            apply_details(case, fields)
        return case_details(session, case)

    @app.post("/unknown-cases/{case_id}/images", status_code=201)
    def attach_case_image(case_id: str, file: UploadFile = File(), owner=Depends(farmer), session=Depends(db_session)):
        case = accessible_case(session, case_id, owner)
        if case.status in {"Verified", "Unusable Image"}:
            raise HTTPException(409, "This case has completed review.")
        data, _, fmt = upload_content(file)
        with (write_transaction(session, upload_dir, objects) if hosted else write_transaction(session, upload_dir)) as store:
            saved = store.save(owner.id, data, fmt)
            case.revision += 1
            session.add(AdditionalCaseImage(case_id=case_id, image_id=saved.id))
        return {"image_id": saved.id, "revision": case.revision}

    @app.post("/unknown-cases/{case_id}/verify")
    def verify(case_id: str, payload: ReviewInput, reviewer=Depends(expert), session=Depends(db_session)):
        case = accessible_case(session, case_id, reviewer)
        try:
            with (write_transaction(session, upload_dir, objects) if hosted else write_transaction(session, upload_dir)):
                review_case(session, case, reviewer, **payload.model_dump())
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return case_details(session, case, expert=True)

    @app.get("/expert/labels")
    def labels(reviewer=Depends(expert), session=Depends(db_session)):
        return [{"label": entry.id, **entry.details}
                for entry in session.scalars(select(TrainingLabel).order_by(TrainingLabel.id))]

    @app.get("/images/{image_id}")
    def read_image(image_id: str, user=Depends(current_user), session=Depends(db_session)):
        image = session.get(UploadedImage, image_id)
        if image is None:
            raise HTTPException(404, "Image not found.")
        if user.role == "expert":
            related = session.scalar(select(UnknownDiseaseCase.id)
                                     .outerjoin(AdditionalCaseImage, AdditionalCaseImage.case_id == UnknownDiseaseCase.id)
                                     .where(or_(UnknownDiseaseCase.image_id == image_id,
                                                AdditionalCaseImage.image_id == image_id)).limit(1))
            allowed = related is not None
        else:
            allowed = image.farmer_id == user.id
        if not allowed:
            raise HTTPException(404, "Image not found.")
        if hosted:
            key = "images/" + original_path(upload_dir, image.path).name
            try:
                if objects.size(key) > 4_000_000:
                    return RedirectResponse(objects.download(key), status_code=307, headers=PRIVATE)
                data = objects.get(key, 4_000_000)
                if sha256(data).hexdigest() != image.sha256:
                    raise ValueError("Image checksum mismatch.")
                return Response(data,media_type=MIMES[image.format],headers=PRIVATE)
            except FileNotFoundError as exc:
                raise HTTPException(404, "Image not found.") from exc
            except (OSError, ValueError) as exc:
                raise HTTPException(503, "Image storage unavailable.") from exc
        path = original_path(upload_dir, image.path)
        if not path.is_file():
            raise HTTPException(404, "Image not found.")
        return FileResponse(path, media_type=MIMES[image.format], headers=PRIVATE,
                            filename=image.path, content_disposition_type="attachment")

    @app.get("/model/versions")
    def versions(user=Depends(current_user), session=Depends(db_session)):
        active = set(predictor.registry().get("models", {}).values())
        versions = session.scalars(select(ModelVersion).order_by(ModelVersion.registered_at.desc()))
        return [{"version": row.id, "dataset_version": row.dataset_version, "scope": row.scope,
                 "backbone": row.backbone, "active": row.id in active, "registered_at": row.registered_at}
                for row in versions]

    return app


app = create_app(hosted=HOSTED)
