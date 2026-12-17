# Deploy CropShield on Vercel

Vercel runs the dashboard, FastAPI, and all disease inference. A managed PostgreSQL database and private S3-compatible bucket provide data storage only. No reverse proxy or separately hosted application is required. The laptop launcher still uses SQLite and TensorFlow/Keras.

## Project settings

Import **ChrisKevin18/CropShield-** into Vercel using **crop-shield**, branch **main**, root **./**, and preset **FastAPI**. Leave build and install overrides empty. `app.py` exposes `src.api.main:app`; `pyproject.toml` selects Python 3.12. No Uvicorn process, containers, or scheduled background services are started inside a function. The frontend uses same-origin URLs; there is no cross-origin API configuration.

## Server environment

| Variable | Value |
|---|---|
| `CROPSHIELD_DATABASE_URL` | PostgreSQL DSN with TLS required, preferably the provider's pooled URL for serving |
| `CROPSHIELD_S3_ENDPOINT` | HTTPS data bucket API origin, no bucket path |
| `CROPSHIELD_S3_REGION` | Signing region, for example `auto` for R2 |
| `CROPSHIELD_S3_BUCKET` | Private bucket name |
| `CROPSHIELD_S3_ACCESS_KEY`, `CROPSHIELD_S3_SECRET_KEY` | Bucket-scoped read/write credentials |
| `CROPSHIELD_RELEASE_SHA256` | Release checksum printed by the packaging tool |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Optional, server-only conversational farming guidance |

Vercel sets `VERCEL=1`. Set `CROPSHIELD_HOSTED=1` only to exercise the same hosted mode locally. Missing PostgreSQL configuration, a missing schema or absent release objects cause an unhealthy /health response. No farmer is auto-provisioned in hosted mode. Preview and production should use separate data stores and credentials whenever running write tests.

## Initialize or migrate data

From a trusted operator environment, export the server variables above to the process without committing them. Use the provider's direct PostgreSQL DSN for the setup/import operation. Install requirements-vercel.txt on Linux Python 3.12 for runtime tooling, or the standard requirements.txt on the laptop for migration and account management.

```powershell
python -m database.hosted_setup
# Optional import into an empty destination. Stop writers and back up first.
python -m database.hosted_setup --sqlite var/cropshield.db --images var/uploads
# Only for a new account. Reusing a handle rotates its existing token.
python main.py account farmer judges
```

The schema initializer creates the existing SQLAlchemy tables. The importer preserves record IDs, farmer token hashes, crop history, original image bytes, predictions, weekly checks, and review/consent rows. It reads SQLite in read-only mode, verifies every referenced original hash, refuses a nonempty PostgreSQL destination, and inserts rows in one transaction. Already-copied identical objects can be reused after a failed import. It does not delete source data. Offline training datasets and checkpoint files remain separate.

The app returns protected images from its own API after checking access. Larger migrated objects use a short-lived signed bucket link to avoid the function response cap. Configure the bucket CORS to allow GET from the exact Vercel deployment origins used for these images; keep the bucket private. New browser uploads conserve the function request budget by downscaling large images before sending at most five 700 KB files. Direct API callers must send a multipart body below 4,000,000 bytes. The source SQLite originals are preserved during migration.

## Publish real models

Use the workstation's existing TensorFlow environment, evaluated bundles and matching validation manifest. Use a fresh output directory. This export does not retrain models.

```powershell
python -m src.training.hosted_release var/vercel-release --upload
```

The script verifies existing Lite file fingerprints and parity records, converts the existing Keras crop router to Lite and checks it on validation images, then writes/uploads immutable model files and a checksum-pinned release manifest. The default condition bundles match the evaluated mixed laptop preview. Hosted routing and confidence gates use the shared CropShield predictor. The extra laptop-only Keras confirmation head and its narrow-leaf bypass are not enabled on Vercel. Inputs the hosted predictor cannot assess remain uncertain. This difference needs a hosted field acceptance check before a broad launch.

Set the printed release checksum in Vercel and deploy. The function caches at most two Lite interpreters per warm instance and downloads only verified binaries from the private bucket. Existing conditions are about 94 MB each outside the bundle. Cold start, peak native memory and the five-photo analysis duration must be measured on the actual Vercel plan. The app will not substitute mock diagnoses if a model fails to load.

Local preflight resolved 36 Linux x86-64 Python 3.12 wheels totalling about 368 MiB uncompressed before Vercel build overhead. This is below the documented Python bundle limit, but is not a hosted build measurement. The prepared release passed 36 router parity examples and uses condition exports with 32 prior parity examples each. A local hosted-mode smoke test ran a real automatic wheat prediction, saved it, read its original and retrieved it in history using the Windows TensorFlow Lite interpreter, temporary SQLite and a private-object fixture. Actual Vercel LiteRT, PostgreSQL and remote storage remain to be verified.

## Acceptance

1. Confirm the deployed commit and verify /health reports models configured.
2. Visit / and sign in with an authorized farmer token. Never paste it into an issue or repository.
3. Upload an approved validation leaf and confirm an actual configured model ran.
4. Save a scan for a test plant, retrieve its photo and load History again in a fresh tab.
5. Save all five Weekly frames. Check ownership from a separate account and test camera, microphone and location permissions on the intended phone.
6. Verify deployment logs, function duration, object storage persistence and database backup before a public rollout.

Platform references [FastAPI on Vercel](https://vercel.com/docs/frameworks/backend/fastapi), [Python runtime](https://vercel.com/docs/functions/runtimes/python) and [function limits](https://vercel.com/docs/functions/limitations).
