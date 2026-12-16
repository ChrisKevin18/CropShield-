import json
from datetime import date, datetime, timedelta, timezone
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from src.api.auth import provision
from src.api.main import create_app
from src.monitoring.weekly_check import summarize_week


def observation(tag="leaf-1", area=0, digest="first", view="face_on", category="healthy",
                prediction_status="identified", severity_status="estimated", symptoms=None):
    return {
        "id": digest,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "sha256": digest,
        "capture": {
            "leaf_tag": tag,
            "view": view,
            "leaf_side": "upper",
            "lighting": "indirect_daylight",
            "distance_cm": 30,
            "field_id": "plot-a",
            "planting_date": "2026-01-05",
            "variety": "local",
            "symptoms": symptoms,
        },
        "prediction": {
            "status": prediction_status,
            "confidence_band": "high" if prediction_status == "identified" else "unavailable",
            "classification": {"category": category} if prediction_status == "identified" else None,
            "model_versions": {"rice": "rice-cpu-001"},
            "quality": {"issues": []},
        },
        "severity": {
            "status": severity_status,
            "method": "test",
            "affected_area_percent": area,
            "quality": {"brightness": 100},
            "framing": {"coverage": 0.4, "aspect_ratio": 1.5, "hu_moments": [0.1]},
        },
    }


def test_report_requires_more_than_a_healthy_disease_classification():
    healthy_but_no_severity = observation(severity_status="unavailable")
    report = summarize_week([healthy_but_no_severity])
    assert report["crop_condition"] == "Unable to assess"
    assert report["disease"] == "Possible disease detected"

    visible_abnormality = summarize_week([observation(area=1)])
    assert visible_abnormality["crop_condition"] == "Needs attention"
    assert visible_abnormality["disease"] == "Possible disease detected"

    healthy = summarize_week([observation()])
    assert healthy["crop_condition"] == "Looking healthy"
    assert healthy["disease"] == "No visible symptoms"
    assert set(healthy) == {"crop_condition", "disease", "growth", "what_to_do_next"}


def test_growth_only_compares_the_same_tagged_leaf_under_matching_conditions():
    previous = observation(area=18, digest="old")
    improving = observation(area=8, digest="new")
    assert summarize_week([improving], [previous])["growth"] == "Improving"

    unrelated = observation(tag="leaf-2", area=8, digest="other")
    assert summarize_week([unrelated], [previous])["growth"] == "Insufficient data"

    different_view = observation(area=8, digest="new", view="oblique")
    assert summarize_week([different_view], [previous])["growth"] == "Insufficient data"

    same_photo = observation(area=8, digest="old")
    assert summarize_week([same_photo], [previous])["growth"] == "Insufficient data"


def test_weekly_api_groups_photos_and_keeps_them_out_of_daily_history(factory, tmp_path, photo, monkeypatch):
    from src.api import main

    class UnknownPredictor:
        def predict(self, image, crop):
            return {
                "status": "unknown",
                "classification": None,
                "confidence_band": "unavailable",
                "quality": {"issues": []},
            }, {}

    monkeypatch.setattr(main, "analyze_severity", lambda image: {"status": "unavailable", "reason": "test"})
    with factory() as session:
        auth = {"Authorization": f"Bearer {provision(session, 'weekly-farmer', 'farmer')}"}
        other = {"Authorization": f"Bearer {provision(session, 'weekly-other', 'farmer')}"}

    first_image = Image.open(BytesIO(photo)).copy()
    first_image.putpixel((0, 0), (3, 5, 7))
    first_buffer = BytesIO()
    first_image.save(first_buffer, format="PNG")
    second_image = Image.open(BytesIO(photo)).copy()
    second_image.putpixel((0, 0), (9, 11, 13))
    second_buffer = BytesIO()
    second_image.save(second_buffer, format="PNG")
    current_monday = date.today() - timedelta(days=date.today().weekday())

    def metadata_for(week_start):
        return json.dumps({
            "week_start": week_start.isoformat(),
            "capture_mode": "fixed_burst",
            "captures": [
                {"leaf_tag": f"frame-{index + 1}", "view": "face_on", "leaf_side": "upper",
                 "lighting": "indirect_daylight", "distance_cm": 30,
                 "captured_at": (datetime.combine(week_start, datetime.min.time(), tzinfo=timezone.utc)
                                 + timedelta(seconds=index)).isoformat()}
                for index in range(5)
            ],
        })

    def files_for(first, second):
        return [
            ("files", (f"frame-{index + 1}.png", first if index % 2 == 0 else second, "image/png"))
            for index in range(5)
        ]

    with TestClient(create_app(factory, tmp_path / "uploads", UnknownPredictor())) as client:
        crop = client.post("/crops", headers=auth,
                           json={"name": "Bed 1", "crop_type": "rice"}).json()["crop_id"]
        rejected = client.post(
            "/crop-monitoring/weekly",
            headers=auth,
            data={"crop_id": crop, "metadata": metadata_for(current_monday - timedelta(days=7))},
            files=[("files", ("leaf-1.png", first_buffer.getvalue(), "image/png"))],
        )
        assert rejected.status_code == 422
        previous_week = current_monday - timedelta(days=7)
        response = client.post(
            "/crop-monitoring/weekly",
            headers=auth,
            data={"crop_id": crop, "metadata": metadata_for(previous_week)},
            files=files_for(first_buffer.getvalue(), second_buffer.getvalue()),
        )
        assert response.status_code == 201, response.text
        result = response.json()
        assert result["photo_count"] == 5
        assert result["captured_at"].startswith(previous_week.isoformat())
        assert result["report"]["crop_condition"] == "Unable to assess"
        assert result["report"]["disease"] == "Possible disease detected"

        latest = client.post(
            "/crop-monitoring/weekly",
            headers=auth,
            data={"crop_id": crop, "metadata": metadata_for(current_monday)},
            files=files_for(first_buffer.getvalue(), second_buffer.getvalue()),
        )
        assert latest.status_code == 201, latest.text
        assert latest.json()["report"]["growth"] == "Insufficient data"

        history = client.get(f"/crop-monitoring/weekly/{crop}", headers=auth)
        assert len(history.json()["reports"]) == 2
        assert history.json()["reports"][0]["week_start"] == current_monday.isoformat()
        assert len(history.json()["reports"][0]["photo_ids"]) == 5
        assert history.json()["reports"][0]["captured_at"].startswith(current_monday.isoformat())
        daily = client.get(f"/crop-monitoring/history/{crop}", headers=auth).json()
        assert daily["total"] == 0
        assert daily["records"] == []
        assert client.get(f"/crop-monitoring/progress/{crop}", headers=auth).json()["status"] == "Insufficient history"
        assert client.get(f"/crop-monitoring/weekly/{crop}", headers=other).status_code == 404

        duplicate = client.post(
            "/crop-monitoring/weekly",
            headers=auth,
            data={"crop_id": crop, "metadata": metadata_for(current_monday)},
            files=files_for(first_buffer.getvalue(), second_buffer.getvalue()),
        )
        assert duplicate.status_code == 409

        manual_metadata = json.loads(metadata_for(current_monday - timedelta(days=14)))
        manual_metadata["capture_mode"] = "manual"
        manual = client.post(
            "/crop-monitoring/weekly",
            headers=auth,
            data={"crop_id": crop, "metadata": json.dumps(manual_metadata)},
            files=[("files", ("same.png", first_buffer.getvalue(), "image/png")) for _ in range(5)],
        )
        assert manual.status_code == 422

        short = json.loads(metadata_for(current_monday - timedelta(days=21)))
        short["capture_mode"] = "manual"
        short["captures"] = short["captures"][:2]
        accepted = client.post("/crop-monitoring/weekly",headers=auth,
            data={"crop_id":crop,"metadata":json.dumps(short)},
            files=files_for(first_buffer.getvalue(),second_buffer.getvalue())[:2])
        assert accepted.status_code == 201, accepted.text
        assert accepted.json()["photo_count"] == 2
