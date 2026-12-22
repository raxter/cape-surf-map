import json, os, sys, time, datetime, urllib.request, urllib.parse, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AREAS = {"peninsula": "data.json", "overberg": "data-overberg.json"}   # area -> file the page loads
SAST = datetime.timezone(datetime.timedelta(hours=2))
MARINE = os.environ.get("MARINE_URL", "https://marine-api.open-meteo.com/v1/marine")
WIND = os.environ.get("WIND_URL", "https://api.open-meteo.com/v1/forecast")
SWELL = ("swell_wave_height", "swell_wave_direction", "swell_wave_period")
os.makedirs(os.path.join(ROOT, "cache"), exist_ok=True)

def path(*p): return os.path.join(ROOT, *p)
def load(*p):
    with open(path(*p)) as f: return json.load(f)
def save(obj, *p):
    with open(path(*p), "w") as f: json.dump(obj, f, separators=(",", ":"))

def fresh(name):
    """True if this file was already downloaded today (SAST), so it is never fetched twice in a day."""
    p = path("cache", name)
    return os.path.exists(p) and datetime.datetime.fromtimestamp(os.path.getmtime(p), SAST).date() == datetime.datetime.now(SAST).date()

def ask(url, points, hourly, label, **extra):
    """Hourly forecast for many points. Stops at once on a rate limit; retries only dropped connections."""
    out = []
    for k in range(0, len(points), 100):
        c = points[k:k + 100]
        q = urllib.parse.urlencode({"latitude": ",".join(str(p[0]) for p in c), "longitude": ",".join(str(p[1]) for p in c), "hourly": ",".join(hourly),
                                    "forecast_days": 14, "timezone": "Africa/Johannesburg", "cell_selection": "sea", **extra})
        for attempt in range(3):
            try:
                r = json.load(urllib.request.urlopen(url + "?" + q, timeout=90)); break
            except urllib.error.HTTPError as e:
                if e.code < 500: sys.exit(f"{label}: HTTP {e.code} {e.read()[:200]}")
            except Exception as e: print(f"{label}: {e}, trying again")
            time.sleep(15)
        else: sys.exit(f"{label}: no answer")
        r = r if isinstance(r, list) else [r]
        if len(r) != len(c): sys.exit(f"{label}: asked for {len(c)} points, got {len(r)}")
        out += [{"hourly": x["hourly"]} for x in r]
        if not os.environ.get("NO_PAUSE"): time.sleep(12)   # stay under the per-minute limit
    print(f"{label}: {len(points)} points"); return out
