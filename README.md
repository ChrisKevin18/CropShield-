# CropShield AI

CropShield helps farmers check rice, maize, and wheat leaves from a photo. It gives a likely condition and confidence, or asks for a clearer photo when it is unsure.

- Scan one leaf or take five photos in **Weekly** to track the same plant over time.
- Review plant history, weather alerts, and uncertain scans that need expert review.
- Ask questions by voice or text and listen in English, Tamil, Telugu, Kannada, or Malayalam. General AI chat needs an optional backend OpenAI key.

## Run locally

From PowerShell in this folder:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt -r requirements-test.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe local_dashboard.py
```

Copy the evaluated Keras and TensorFlow Lite bundles into `models/versions/` and `models/tensorflow_lite/` before starting the dashboard. Model weights and datasets are kept outside Git. If you only want to inspect the API, run `python -m uvicorn src.api.main:app` in the installed environment and open [API docs](http://127.0.0.1:8000/docs).

## Try it

1. Open [CropShield](http://127.0.0.1:8000/) and register a plant through **Talk to CropShield**.
2. Capture or upload a clear leaf photo. Review the estimate, then save it to your plant.
3. Use **Weekly** to capture five photos five seconds apart. Choose the same Plant ID each week and compare results in Weekly History.

The model workflow is **extract → inspect and deduplicate → split → train → evaluate → export**. See the [project audit](reports/CROPSHIELD_COMPLETE_PROJECT_AUDIT.md) for the commands and architecture references, the [dataset report](reports/dataset-analysis.md) for inputs, and the [model benchmark](reports/model-benchmark.md) for results and limitations.

## Deploy to Vercel

See the [Vercel deployment guide](DEPLOY_VERCEL.md) for PostgreSQL, private storage, model publishing and setup. Vercel runs both the dashboard and prediction API.
