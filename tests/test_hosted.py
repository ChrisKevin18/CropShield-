from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from src.api.auth import provision
from src.api.main import create_app
from src.prediction.hosted import HostedPredictor


class Objects:
    endpoint = "https://storage.example.invalid"

    def __init__(self):
        self.items = {}

    def size(self, key):
        if key not in self.items:
            raise FileNotFoundError(key)
        return len(self.items[key])

    def get(self, key, limit):
        assert self.size(key) <= limit
        return self.items[key]

    def put(self,key,data,media_type):
        self.items[key]=data

    def delete(self,key):
        self.items.pop(key,None)


class Predictor:
    def registry(self):
        return {"models":{"rice":"verified"}}

    def check_assets(self):
        return self.registry()

    def predict(self,image,crop):
        return {"classification":{"label":"rice::rice blast","crop":"Rice","condition":"Rice Blast","category":"disease"},
                "status":"identified","confidence":.9,"quality":{"issues":[]}},{}


def test_hosted_flow_and_private_storage(factory,tmp_path,photo):
    objects=Objects()
    with factory() as session:
        farmer=provision(session,"hosted-owner","farmer")
        other=provision(session,"hosted-other","farmer")
    owner={"Authorization":"Bearer "+farmer}
    with TestClient(create_app(factory,tmp_path,predictor=Predictor(),hosted=True,objects=objects)) as client:
        assert client.get("/health").json()["hosted_uploads"]
        assert 'weeklyCaptureStart' in client.get("/").text
        assert client.post("/local/session").status_code == 404
        assert client.get("/crops").status_code == 401
        crop=client.post("/crops",json={"name":"A1","crop_type":"rice"},headers=owner).json()["crop_id"]
        path="/crop-monitoring/upload"
        upload=client.post(path,headers=owner,data={"crop_id":crop},files={"file":("leaf.png",photo,"image/png")})
        assert upload.status_code==201,upload.text
        result=upload.json()
        assert result["prediction"]["classification"]["label"] == "rice::rice blast"
        assert len(objects.items)==1 and not list(tmp_path.glob("*.png"))
        image="/images/"+result["image_id"]
        assert client.get(image,headers={"Authorization":"Bearer "+other}).status_code==404
        assert client.get(image,headers=owner).content==photo
        assert client.get("/crop-monitoring/history/"+crop,headers=owner).json()["total"]==1
        assert client.post(path,headers=owner,content=b"x"*4_000_001).status_code==413


def test_hosted_release_checks_pinned_manifest_and_missing_assets():
    import json
    from pytest import raises

    o=Objects()
    models={k:k+"-verified" for k in ("rice","maize","wheat")}
    names=[*models.values(),"router"]
    content=b"fixture"
    manifest=dict(architecture="crop_specific",selector="router",models=models,crops=list(models),
                  artifacts={k:dict(metadata={"version":k},sha256=sha256(content).hexdigest(),bytes=len(content)) for k in names})
    raw=json.dumps(manifest).encode()
    release=sha256(raw).hexdigest()
    o.items[f"releases/{release}/release.json"]=raw
    inference=HostedPredictor(o,release)
    with raises(OSError):
        inference.check_assets()
    for k in names:
        o.items[inference.artifact_key(k)]=content
    assert inference.check_assets()["models"]==models
    o.items[f"releases/{release}/release.json"]+=b" "
    with raises(ValueError,match="checksum"):
        HostedPredictor(o,release).registry()
