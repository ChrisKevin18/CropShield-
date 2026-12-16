from datetime import datetime, timezone

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select

from database.models import UploadedImage
from src.api import weather
from src.api.speech import Speech, synthesize
from src.api.auth import provision
from src.api.main import create_app
from src.recommendations.recommendation_engine import explain, RecommendationEngine, GUIDANCE


def test_preview_private_and_transient(factory,tmp_path,photo):
    with factory() as session:
        token = provision(session,"localtest","farmer")
    headers={"Authorization":"Bearer "+token}
    with TestClient(create_app(factory,tmp_path,local_dashboard=True)) as client:
        assert "id=\"start\"" in client.get("/",headers={"host":"localhost"}).text
        files={"file":("leaf.png",photo,"image/png")}
        params={"data":{"crop_type":"auto"},"files":files}
        assert client.post("/scan/preview",headers={"host":"localhost"},**params).status_code==401
        headers["host"]="localhost"
        r=client.post("/scan/preview",headers=headers,**params)
        assert r.status_code==200 and r.json()["severity"]["experimental"]
        with factory() as session:
            assert not session.scalar(select(UploadedImage))
        crop=client.post("/crops",headers=headers,json=dict(name="plant",crop_type="rice")).json()
        r=client.post("/crop-monitoring/upload",headers=headers,files=files,
                      data={"crop_id":crop["crop_id"],"capture":'{"symptoms":"spots","duration_days":3}'})
        case=client.get("/unknown-cases/"+r.json()["case_id"],headers=headers).json()
        assert case["symptoms"]=="spots" and case["duration_days"]==3 and not case["consent_for_training"]


def test_local_voices():
    for language,word in zip(("en","hi","kn","te","ml"),("crop","फसल","ಬೆಳೆ","పంట","വിള")):
        audio=synthesize(Speech(language=language,text=word))
        assert audio.startswith(b"RIFF") and len(audio)>1000 and any(audio[44:])


def test_weather(monkeypatch):
    now=int(datetime.now(timezone.utc).timestamp())
    def fetch(url,**params):
        if "geocoding" in url:
            return {"results":[dict(name="Town",latitude=1,longitude=2)]}
        return {"current_units":{"temperature_2m":"°C"},"current":{"time":now,"temperature_2m":0}}
    monkeypatch.setattr(weather,"fetch",fetch)
    assert weather.current_weather(weather.Place(city="Town"))["celsius"]==0
    assert weather.current_weather(weather.Place(latitude=0,longitude=0))["location"]=="0.00°, 0.00°"
    now=0
    with pytest.raises(weather.HTTPException) as err:
        weather.current_weather(weather.Place(city="Town"))
    assert err.value.status_code==503


def test_sourced_context():
    catalog=RecommendationEngine()
    for label in GUIDANCE:
        info=explain({"classification":{"label":label},"recommendation":catalog.entries[label]},
                     {"waterlogged":True,"wet_leaves":True,"duration_days":3})
        assert info["sources"] and not info["confirmed"] and len(info["summary"])==4
        assert "timeline" in info["context_checks"]
        if label=="wheat::nitrogen deficiency":
            assert "nitrogen" in info["context_checks"]
    assert not explain({"classification":None},{"waterlogged":True})["possible_causes"]
