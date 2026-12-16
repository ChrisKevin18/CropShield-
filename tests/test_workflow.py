from hashlib import sha256

import pytest

from config.config import MAX_UPLOAD
from config.images import decode_image
from config.io import read_json, write_json
from database.models import TrainingLabel, VerifiedTrainingImage
from src.api.auth import provision
from src.api.main import create_app
from src.prediction.predict import Predictor
from src.unknown_disease.dataset_expansion import expand_dataset


def test_review_consent_expansion_and_permissions(factory, tmp_path, photo):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    with factory() as session:
        farmer = provision(session, "grower", "farmer")
        neighbor = provision(session, "neighbor", "farmer")
        expert = provision(session, "pathologist", "expert")
        session.add(TrainingLabel(id="wheat::leaf rust",
                                  details={"crop": "Wheat", "condition": "Leaf Rust", "category": "disease"}))
        session.commit()
    headers = lambda token: {"Authorization": f"Bearer {token}"}
    files = {"file": ("leaf.png", photo, "image/png")}
    uploads = tmp_path / "uploads"
    predictor = Predictor(active=tmp_path / "inactive.json")
    app = create_app(factory, uploads, predictor)
    with TestClient(app) as client:
        assert client.get("/health").json()["model_configured"] is False
        assert client.post("/predict", files=files).status_code == 401
        assert client.post("/predict", files={"file": ("fake.png", b"garbage", "image/png")},
                           headers=headers(farmer)).status_code == 422
        response = client.post("/predict", files=files, headers=headers(farmer), data={"crop_type": "Wheat"})
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["classification"] is None and result["recommendation"] is None
        case_id, image_id = result["case_id"], result["image_id"]
        path = f"/unknown-cases/{case_id}"
        assert client.get("/unknown-cases", headers=headers(farmer)).status_code == 403
        assert client.get(path, headers=headers(neighbor)).status_code == 404
        assert client.get(f"/images/{image_id}", headers=headers(neighbor)).status_code == 404
        assert client.get(f"/images/{image_id}", headers=headers(expert)).content == photo
        assert client.get(f"/images/{image_id}", headers=headers(farmer)).headers["cache-control"] == "no-store"
        case = client.get(path, headers=headers(farmer)).json()
        assert case["consent_for_training"] is False
        updated = client.patch(path, headers=headers(farmer), json={"revision": case["revision"],
                               "symptoms": "Orange spots", "duration_days": 5, "consent_for_training": True})
        assert updated.status_code == 200, updated.text
        version = updated.json()["revision"]
        extra = client.post(path + "/images", headers=headers(farmer), files=files)
        assert extra.status_code == 201, extra.text
        assert extra.json()["revision"] > version
        diagnosis = {"revision": version, "status": "Verified", "label": "wheat::leaf rust",
                     "comments": "Test fixture expert diagnosis.", "training_suitable": True}
        verify = path + "/verify"
        assert client.post(verify, headers=headers(farmer), json=diagnosis).status_code == 403
        assert client.post(verify, headers=headers(expert), json=diagnosis).status_code == 409
        diagnosis["revision"] = extra.json()["revision"]
        verified = client.post(verify, headers=headers(expert), json=diagnosis)
        assert verified.status_code == 200, verified.text
        assert verified.json()["status"] == "Verified"
        base = tmp_path / "initial" / "manifest.json"
        write_json(base, {"version": "initial", "architecture": "unified", "duplicate_radius": 5,
                          "classes": {"wheat::leaf rust": {"crop": "Wheat", "condition": "Leaf Rust", "category": "disease"}},
                          "records": [], "duplicate_reference": [],
                          "split_counts": {"wheat::leaf rust": {"train": 0, "validation": 0, "test": 0}}})
        with factory() as session:
            expanded = expand_dataset(session, base, "v2", uploads, tmp_path / "processed", tmp_path / "verified")
            assert expanded["added"] == 1
            assert read_json(expanded["manifest"])["records"][0]["split"] == "train"
            index = session.query(VerifiedTrainingImage).one()
            assert sha256((tmp_path / "verified" / index.original_copy).read_bytes()).digest() == sha256(photo).digest()
            retry = expand_dataset(session, expanded["manifest"], "v3", uploads,
                                   tmp_path / "processed", tmp_path / "verified")
            assert retry["added"] == 0
            assert retry["skipped"][0]["reason"] == ["duplicate_or_near_duplicate"]
        revoked = client.patch(path, headers=headers(farmer), json={"revision": verified.json()["revision"],
                               "consent_for_training": False})
        assert revoked.status_code == 200
        with factory() as session:
            result = expand_dataset(session, base, "v4", uploads, tmp_path / "processed", tmp_path / "verified")
            assert result["added"] == 0
            without_revoked = expand_dataset(session, expanded["manifest"], "v5", uploads,
                                             tmp_path / "processed", tmp_path / "verified")
            assert without_revoked["withdrawn"][0]["case_id"] == case_id
            assert not read_json(without_revoked["manifest"])["records"]
        assert client.post("/predict", content=b"", headers={**headers(farmer),
                           "Content-Length": str(MAX_UPLOAD * 2)}).status_code == 413


def test_monitoring_records_private_baseline_and_history(factory, tmp_path, photo):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    with factory() as session:
        auth = {"Authorization": f"Bearer {provision(session, 'farm', 'farmer')}"}
        other = {"Authorization": f"Bearer {provision(session, 'other', 'farmer')}"}
    with TestClient(create_app(factory, tmp_path / "uploads", Predictor(active=tmp_path / "none.json"))) as client:
        crop = client.post("/crops", headers=auth, json={"name": "Bed 2", "crop_type": "Wheat"}).json()["crop_id"]
        upload = "/crop-monitoring/upload"
        captures = []
        for _ in range(2):
            rec = client.post(upload, headers=auth, data={"crop_id": crop}, files={"file": ("leaf.png", photo)})
            assert rec.status_code == 201, rec.text
            captures.append(rec.json())
        path = f"/crop-monitoring/history/{crop}"
        assert client.get(path, headers=other).status_code == 404
        result = client.get(path, headers=auth).json()
        assert result["baseline"]["id"] == captures[0]["id"]
        assert [row["id"] for row in result["records"]] == [row["id"] for row in captures]
        trend = client.get(f"/crop-monitoring/progress/{crop}", headers=auth).json()
        assert trend["baseline_comparison"]["status"] == "Not comparable"
        assert "diagnosis_uncertain" in trend["baseline_comparison"]["reasons"]
