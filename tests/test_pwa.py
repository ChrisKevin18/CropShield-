import json

from fastapi.testclient import TestClient

from src.api.main import create_app


def test_hosted_pwa_assets_do_not_enable_local_account_bootstrap(factory, tmp_path):
    with TestClient(create_app(factory, tmp_path, dashboard_enabled=True)) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert 'rel="manifest"' in page.text

        manifest = client.get("/manifest.webmanifest")
        assert manifest.status_code == 200
        assert json.loads(manifest.text)["display"] == "standalone"

        worker = client.get("/service-worker.js")
        assert worker.status_code == 200
        assert worker.headers["service-worker-allowed"] == "/"

        assert client.get("/ui/icon-192.png").status_code == 200
        assert client.get("/ui/icon-512.png").status_code == 200
        assert client.get("/health").json()["dashboard_auth"] == "token"
        assert client.post("/local/session").status_code == 404


def test_disabled_dashboard_still_redirects_to_api_docs(factory, tmp_path):
    with TestClient(create_app(factory, tmp_path)) as client:
        response = client.get("/", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "/docs"
