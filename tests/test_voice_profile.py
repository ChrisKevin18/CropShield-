import pytest
from fastapi.testclient import TestClient
from src.api.main import create_app
from src.api.auth import provision


def test_voice_profile_uses_crop_registration_and_checks_owner(factory, tmp_path):
    with factory() as session:
        owner = provision(session, "voice-a", "farmer")
        other = provision(session, "voice-b", "farmer")
    with TestClient(create_app(factory,tmp_path)) as client:
        headers = {"Authorization": "Bearer " + owner}
        payload = {"crop_type": "rice", "name": "Plant one", "profile": {
            "field_id": "A", "variety": "IR64", "stage": "tillering",
            "growth_sign": "shoots", "planting_date": "2025-12-10", "symptoms": "Spots"}}
        created = client.post("/crops", json=payload, headers=headers)
        assert created.status_code == 201
        assert created.json()["profile"]["age_days"] > 0
        assert client.get("/crops", headers=headers).json()[0]["profile"]["variety"] == "IR64"
        assert client.get("/crops", headers={"Authorization": "Bearer " + other}).json() == []
        payload["profile"]["age_days"] = 0
        assert client.post("/crops", json=payload, headers=headers).status_code == 422
        assert len(client.get("/crops", headers=headers).json()) == 1

def test_remove_crop_is_owner_only_and_preserves_profile(factory,tmp_path):
    from database.models import CropProfile
    with factory() as session:
        owner=provision(session,"remove-a","farmer")
        other=provision(session,"remove-b","farmer")
    with TestClient(create_app(factory,tmp_path)) as client:
        headers={"Authorization":"Bearer "+owner}
        crop=client.post("/crops",headers=headers,json={
            "name":"Mistake","crop_type":"rice","profile":{"variety":"IR64"}
        }).json()["crop_id"]
        path="/crops/"+crop
        assert client.delete(path,headers={"Authorization":"Bearer "+other}).status_code==404
        assert client.delete(path,headers=headers).status_code==204
        assert client.delete(path,headers=headers).status_code==204
        assert client.get("/crops",headers=headers).json()==[]
        with factory() as session:
            assert session.get(CropProfile,crop).details["variety"]=="IR64"
