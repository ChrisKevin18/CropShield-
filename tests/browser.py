import tempfile,os,subprocess,sys,time
from pathlib import Path
from urllib.request import urlopen
import json
with tempfile.TemporaryDirectory() as temp:
    os.environ["CROPSHIELD_RUNTIME"]=temp
    from local_dashboard import prepare
    from src.api.auth import provision
    from database.database import session_factory
    os.environ["CROPSHIELD_ACTIVE_REGISTRY"]=str(prepare())
    import gc
    gc.collect()
    factory=session_factory()
    with factory() as s:
        os.environ["CHECK_LOGIN"]=provision(s,"test","farmer")
    factory.kw["bind"].dispose()
    gc.collect()
    os.environ['NODE_PATH']=str(Path('.install-temp/browser/node_modules').resolve())
    proc=subprocess.Popen([sys.executable,"-c","from src.api.main import create_app;import uvicorn;uvicorn.run(create_app(local_dashboard=True),host='127.0.0.1',port=8197,log_level='warning')"])
    try:
        for i in range(50):
            if proc.poll() is not None: raise RuntimeError()
            try:
                urlopen('http://127.0.0.1:8197/health')
                break
            except OSError: time.sleep(.3)
        subprocess.run(['node','tests/browser.cjs'],check=True)
    finally:
        proc.terminate()
        proc.wait()
