import io
import json
import pytest
from fastapi.testclient import TestClient
from src.monitoring.growth import stage_of
from src.api.main import create_app
from src.api.auth import provision
from src.api.speech import Speech, synthesize
from src.recommendations import advice


def test_growth_and_correction():
    assert stage_of("wheat", {"age_days":34})["stage"] is None
    assert stage_of("maize", {"growth_sign":"silk"})["stage"]=="silking"
    assert stage_of("rice", {"growth_sign":"silk"})["stage"] is None
    assert stage_of("wheat", {"growth_sign":"headOut"})["stage"]=="heading"
    assert stage_of("rice", {"growth_sign":"shoots","stage":"booting"})["origin"]=="reported"


def test_tamil_audio():
    assert len(synthesize(Speech(language="ta",text="பயிர்"))) > 1000
    with pytest.raises(ValueError):
        Speech(language="tcy",text="test")


def test_cloud_limits(monkeypatch):
    current=dict(prediction=dict(status="identified",classification={"label":"rice::rice blast"}),
                 capture={"field_id":"secretField","symptoms":"grey","variety":"IR64"},
                 severity={},image_id="secretImage")
    options=advice.AdviceRequest(language="kn",share=True)
    monkeypatch.delenv("OPENAI_API_KEY",raising=False)
    assert advice.prioritize(current,None,options)["source"]=="local"
    calls=[]
    def unavailable(*args,**kwargs):
        calls.append(1)
        raise TimeoutError
    monkeypatch.setenv("OPENAI_API_KEY","mock")
    monkeypatch.setattr(advice,"urlopen",unavailable)
    assert advice.prioritize(current,None,options)["source"]=="local"
    options.share=False
    assert advice.prioritize(current,None,options)["source"]=="local"
    options.share=True
    current["prediction"]["status"]="unknown"
    assert advice.prioritize(current,None,options)["source"]=="local"
    assert len(calls)==1
    current["prediction"]["status"]="identified"
    reply={"language":"kn","steps":["watch","verify"]}
    def fake(req,timeout):
        assert b"secret" not in req.data and b"grey" in req.data and b"IR64" in req.data and b"mock" not in req.data
        text=json.dumps(reply)
        return io.BytesIO(json.dumps({"status":"completed","output":[{"content":[
            {"type":"output_text","text":text}]}]}).encode())
    monkeypatch.setattr(advice,"urlopen",fake)
    assert advice.prioritize(current,None,options)["source"]=="openai"
    reply["language"]="en"
    assert advice.prioritize(current,None,options)["source"]=="local"
    reply.update(language="kn",steps=["unapproved chemical advice"])
    assert advice.prioritize(current,None,options)["source"]=="local"


def test_saved_growth_and_advice_isolation(factory,tmp_path,photo):
    with factory() as session:
        a,b=[provision(session,name,"farmer") for name in ("aa","bb")]
    with TestClient(create_app(factory,tmp_path)) as client:
        headers={"Authorization":"Bearer "+a}
        crop=client.post("/crops",headers=headers,json=dict(name="plot",crop_type="rice")).json()
        key=crop["crop_id"]
        scan=client.post("/crop-monitoring/upload",headers=headers,files={"file":("x.png",photo,"image/png")},
            data={"crop_id":key,"capture":json.dumps(dict(field_id="A",growth_sign="shoots"))}).json()
        assert scan["growth"]["stage"]=="tillering"
        assert client.get("/crops",headers=headers).json()[0]["field_id"]=="A"
        base="/crop-monitoring/"
        assert client.get(base+"history/"+key,headers=headers).json()["baseline"]["capture"]["field_id"]=="A"
        path=base+key+"/advice/"+scan["id"]
        opts={"language":"ta","share":False}
        assert client.post(path,headers=headers,json=opts).json()["source"]=="local"
        headers["Authorization"]="Bearer "+b
        assert client.post(path,headers=headers,json=opts).status_code in (403,404)
