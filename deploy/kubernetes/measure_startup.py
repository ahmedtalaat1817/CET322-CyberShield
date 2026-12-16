"""Measure app-only 0-to-2 startup with an already provisioned database."""
import json
import time
from pathlib import Path
import verify as v

out=v.OUT/'app-startup.json'
if out.exists():
    raise SystemExit('Existing startup evidence preserved.')
before=v.rows()
v.k('scale','deployment','webapp-deployment','--replicas=0')
try:
    v.until(lambda:not any(p['status']['phase']=='Running' for p in v.obj('get','pods','-l','app=webapp')['items']))
    started=time.monotonic()
    v.k('scale','deployment','webapp-deployment','--replicas=2')
    v.ready(2)
    elapsed=round(time.monotonic()-started,3)
    assert v.rows()==before
    report={'app_zero_to_two_http_ready_seconds':elapsed,'scope':'Images cached, existing Minikube cluster and PostgreSQL/PVC already ready; includes kubectl scale and readiness checks. Not cluster boot or first image import.','final_replicas':2,'rows_unchanged':len(before)}
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
finally:
    v.k('scale','deployment','webapp-deployment','--replicas=2')
    v.ready(2)
