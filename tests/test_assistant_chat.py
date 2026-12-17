import io
import json
from urllib.error import HTTPError

from fastapi.testclient import TestClient

from src.api.auth import provision
from src.api.main import create_app
from src.recommendations import advice


def test_chat_ownership_and_search_citations(factory, tmp_path, monkeypatch):
    with factory() as session:
        token=provision(session,"chat-a","farmer")
        stranger=provision(session,"chat-b","farmer")
    headers={"Authorization":"Bearer "+token}
    calls=[]
    def answer(request, timeout):
        body=json.loads(request.data)
        calls.append(body)
        assert body["tools"]==[{"type":"web_search"}]
        assert body["store"] is False
        assert "IR64" in body["input"][-1]["content"]
        assert "Secret field" not in body["input"][-1]["content"]
        return io.BytesIO(json.dumps({"status":"completed","output":[
            {"type":"web_search_call","status":"completed"},
            {"type":"message","content":[{"type":"output_text","text":"இலைகளைப் பாருங்கள்.","annotations":[
                {"type":"url_citation","url":"https://extension.example.edu/aphids","title":"Extension"},
                {"type":"url_citation","url":"javascript:alert(1)","title":"Ignore"}
            ]}]}
        ]}).encode())
    monkeypatch.setenv("OPENAI_API_KEY","fixture")
    monkeypatch.setattr(advice,"urlopen",answer)
    with TestClient(create_app(factory,tmp_path)) as client:
        crop=client.post("/crops",headers=headers,json={
            "name":"Secret field","crop_type":"rice","profile":{"variety":"IR64"}
        }).json()
        payload={"crop_id":crop["crop_id"],"language":"ta","question":"அடுத்து என்ன செய்வது?",
                 "turns":[{"role":"user","content":"பூச்சிகள் உள்ளன."}],"share":True}
        assert client.post("/assistant/chat",json=payload,headers={"Authorization":"Bearer "+stranger}).status_code==404
        assert client.post("/assistant/chat",json={**payload,"share":False},headers=headers).json()["source"]=="local"
        result=client.post("/assistant/chat",json=payload,headers=headers).json()
        assert result=={"source":"web","answer":"இலைகளைப் பாருங்கள்.",
                        "sources":[{"url":"https://extension.example.edu/aphids","title":"Extension"}]}
        assert len(calls)==1 and calls[0]["input"][0]["content"]=="பூச்சிகள் உள்ளன."


def test_chat_search_tool_rejection_falls_back_to_knowledge(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY","fixture")
    def answer(request, timeout):
        if "tools" in json.loads(request.data):
            raise HTTPError(request.full_url,400,"Tool unavailable",{},None)
        return io.BytesIO(b'{"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"Look under leaves.","annotations":[{"type":"url_citation","url":"https://example.org/a"}]}]}]}')
    monkeypatch.setattr(advice,"urlopen",answer)
    result=advice.chat_answer(advice.ChatRequest(language="en",question="Aphids?",share=True),{})
    assert result=={"source":"knowledge","answer":"Look under leaves.","sources":[]}
