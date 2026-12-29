import json
import os
import sys
import uuid
from pathlib import Path

args, mode, box = sys.argv[1:], os.environ.get("MODE", ""), Path("fake")
box.mkdir(exist_ok=True)
with (box / "calls").open("a") as f:
    f.write(args[1] + "\n")
if args[1] == "cost":
    print(json.dumps({"credits": int(args[args.index("--duration") + 1]) * 2 if "--duration" in args else 7}))
elif args[1] == "create":
    if mode == "no id":
        sys.exit("connection lost")
    print(json.dumps([{"id": str(uuid.uuid4())}]))
elif args[1] == "wait":
    if mode in ("slow", "failed"):
        sys.exit("timeout")
    link = Path("gone.mp4" if mode == "bad link" else "service.mp4").resolve().as_uri()
    print(json.dumps([{"id": args[2], "status": "completed", "result_url": link}]))
else:
    print(json.dumps({"id": args[2], "status": "failed" if mode == "failed" else "in_progress"}))
