"""If the live site already has today's forecast, copy it into site/ instead of downloading it all again."""
from common import *
base = sys.argv[1].rstrip("/"); today = datetime.datetime.now(SAST).strftime("%Y-%m-%d"); ok = True; files = {}
for f in AREAS.values():
    try: files[f] = json.load(urllib.request.urlopen(f"{base}/{f}?{int(time.time())}", timeout=60)); ok = ok and files[f].get("day") == today
    except Exception as e: print(f, e, file=sys.stderr); ok = False
if ok:
    for f, d in files.items(): save(d, "site", f)
print("reused=" + str(ok).lower())
