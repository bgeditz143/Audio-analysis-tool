import sys
from app.db import mongo

call = mongo.calls().find_one({"_id": sys.argv[1]})
tr = call.get("transcript", {})
print("provider:", tr.get("provider"), "| language:", tr.get("language"))
print("speakers:", tr.get("speakers"))
print("--- segments ---")
for s in tr.get("segments", []):
    m, sec = divmod(int(s["start_seconds"]), 60)
    print(f"[{m:02d}:{sec:02d}] {s['speaker_role']}: {s['text']}")
