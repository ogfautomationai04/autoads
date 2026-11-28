# -*- coding: utf-8 -*-
"""Chay 1 workflow trong container n8n bang CLI va tom tat ket qua tung node.
python n8n/workflows/run_test.py <workflow_id>
"""
import json, os, subprocess, sys

wid = sys.argv[1]
env = dict(os.environ, MSYS_NO_PATHCONV="1")
cmd = ["docker", "exec", "-e", "N8N_CUSTOM_EXTENSIONS=/opt/n8n-custom-nodes", "-e", "N8N_RUNNERS_BROKER_PORT=5699",
       "-e", "N8N_DIAGNOSTICS_ENABLED=false", "n8n", "n8n", "execute", "--id", wid, "--rawOutput"]
p = subprocess.run(cmd, capture_output=True, env=env)
out = p.stdout.decode("utf-8", "replace")
print("EXIT", p.returncode)
i = out.find("\n{")
if i < 0:
    err = p.stderr.decode("utf-8", "replace")
    print("\n".join(l for l in err.splitlines() if "Rudder" not in l and "Python" not in l)[-2500:])
    sys.exit(1)
d, _ = json.JSONDecoder().raw_decode(out[i + 1:])
rd = d["data"]["resultData"] if "data" in d else d["resultData"]
if rd.get("error"):
    print("WORKFLOW ERROR:", rd["error"].get("message"))
for name, runs in rd["runData"].items():
    n = sum(len(o or []) for r in runs for o in (r.get("data") or {}).get("main", []))
    err = [r["error"].get("message") for r in runs if r.get("error")]
    print(f"{name:45s} runs={len(runs):2d} items={n:3d}", ("ERR: " + str(err)[:200]) if err else "")
show = sys.argv[2:] or ["Chi phí lượt chạy"]
for name in show:
    for r in rd["runData"].get(name, []):
        for o in (r.get("data") or {}).get("main", []):
            for it in o or []:
                print(json.dumps(it["json"], ensure_ascii=False, indent=1)[:4000])
