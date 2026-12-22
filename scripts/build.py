"""Turns cache/ into the two data files the page loads. Standard library only."""
import base64, math
from common import *

NOW = datetime.datetime.now(SAST)
T0 = NOW.replace(hour=NOW.hour // 3 * 3).strftime("%Y-%m-%dT%H:00")   # first time on the slider
FADE = 24                                                             # hours over which the long-range model takes over
wind = load("cache", "wind.json"); WLA, WLO = wind["lats"], wind["lons"]; WSTEP = WLA[1] - WLA[0]
times = wind["res"][0]["hourly"]["time"]; NT = len(times); START = times.index(T0)
median = lambda x: sorted(x)[len(x) // 2]

def wind_uv(k, i):
    h = wind["res"][k]["hourly"]; v, d = h["wind_speed_10m"][i], h["wind_direction_10m"][i]
    return None if v is None or d is None else (v * math.sin(math.radians(d)), v * math.cos(math.radians(d)), v)

def wind_at(la, lo, i):
    """Wind between grid points: (km/h, direction it blows from)."""
    y = min(max((la - WLA[0]) / WSTEP, 0), len(WLA) - 1); x = min(max((lo - WLO[0]) / WSTEP, 0), len(WLO) - 1)
    r, c = min(int(y + 1e-9), len(WLA) - 2), min(int(x + 1e-9), len(WLO) - 2); fy, fx = y - r, x - c; u = v = s = t = 0
    for dr, dc, w in ((0, 0, (1 - fy) * (1 - fx)), (0, 1, (1 - fy) * fx), (1, 0, fy * (1 - fx)), (1, 1, fy * fx)):
        p = wind_uv((r + dr) * len(WLO) + c + dc, i) if w > 1e-6 else None
        if p: u += w * p[0]; v += w * p[1]; s += w * p[2]; t += w
    return (s / t, math.degrees(math.atan2(u, v)) % 360) if t > .2 else None

def rate(h, p, s, wd, face):
    """Session rating, 1-10. Swell power, cut by wind: onshore bites from about 5 km/h, offshore only above about 20.
    The page has the same formula for its rating colours; change both together."""
    if None in (h, p, s, wd): return None
    w = (1 + math.cos(math.radians(wd - face))) / 2
    e = w * (max(0, s - 5) / 13) ** 1.5 + (1 - w) * (max(0, s - 20) / 20) ** 2
    return round(min(10, max(1, 10 * (1 - math.exp(-h * h * p / 45)) * math.exp(-e))), 2)

def long_range(geo, far, la, lo):
    """NOAA GFS swell at a place, from a few points weighted by distance: [(height, u, v, period)] per hour."""
    ws = [1 / ((la - a) ** 2 + ((lo - b) * .83) ** 2 + .01) for a, b in geo["long_range_points"]]; out = []
    for i in range(NT):
        S = [0] * 5
        for w, r in zip(ws, far):
            h, d, p = (r["hourly"][k][i] for k in SWELL)
            if None in (h, d, p): continue
            a = math.radians(d); S = [x + y for x, y in zip(S, (w * h, w * h * math.sin(a), w * h * math.cos(a), w * p, w))]
        out.append((S[0] / S[4], S[1], S[2], S[3] / S[4]) if S[4] else out[-1] if out else (0.1, 0, 1, 8))
    return out

def two_weeks(hourly, geo, far, la, lo):
    """The main swell model while it lasts, then GFS matched to it at this exact place, faded in over a day.
    Returns ([(height, direction, period)] per hour, last hour of the main model) or None on land."""
    m = [tuple(hourly[k][i] for k in SWELL) for i in range(NT)]; ok = [i for i in range(NT) if None not in m[i]]
    if len(ok) < 48: return None
    last, g = ok[-1], long_range(geo, far, la, lo)
    size = min(1.6, max(.1, median([m[i][0] / max(.3, g[i][0]) for i in ok]))); period = median([m[i][2] / g[i][3] for i in ok])
    turn = [math.radians(m[i][1]) - math.atan2(g[i][1], g[i][2]) for i in ok]; turn = math.atan2(sum(map(math.sin, turn)), sum(map(math.cos, turn)))
    out = []
    for i in range(NT):
        f = 0 if i <= last - FADE else 1 if i > last else (i - last + FADE) / (FADE + 1)
        if f == 0: out.append(m[i] if None not in m[i] else out[-1] if out else m[ok[0]]); continue
        h, a, p = g[i][0] * size, math.atan2(g[i][1], g[i][2]) + turn, g[i][3] * period
        if f < 1 and None not in m[i]:
            b = math.radians(m[i][1]); a = math.atan2((1 - f) * math.sin(b) + f * math.sin(a), (1 - f) * math.cos(b) + f * math.cos(a))
            h, p = m[i][0] * (1 - f) + h * f, m[i][2] * (1 - f) + p * f
        out.append((h, math.degrees(a) % 360, p))
    return out, last

def build(area, spots, spot_offset):
    geo, c = load("geo", area + ".json"), load("cache", area + ".json"); lats, lons, far = geo["lats"], geo["lons"], c["long_range"]
    if c["grid"][0]["hourly"]["time"][0] != times[0]: sys.exit("cache files start on different days; delete cache/ and run again")
    steps = range(START, NT, 3); cells = {}; ends = []
    for i, r in zip(geo["sea"], c["grid"]):
        la, lo = lats[i // len(lons)], lons[i % len(lons)]; s = two_weeks(r["hourly"], geo, far, la, lo)
        if s: cells[i] = (la, lo, s[0]); ends.append(s[1])
    # 5 bytes a point: height/0.05, direction/2, period*10, wind km/h, wind direction/2. 255 = no data; wind can be missing on its own
    b = bytearray()
    for t in steps:
        for i in range(len(lats) * len(lons)):
            if i not in cells: b += bytes([255] * 5); continue
            la, lo, s = cells[i]; h, d, p = s[t]; w = wind_at(la, lo, t)
            b += bytes([min(254, round(h / .05)), round(d / 2) % 180, min(254, round(p * 10))]) + (bytes([min(254, round(w[0])), round(w[1] / 2) % 180]) if w else b"\xff\xff")
    out = []
    for k, (sp, r) in enumerate(zip(spots, c["spots"])):
        s = two_weeks(r["hourly"], geo, far, sp["lat"], sp["lon"])[0][START:]; w = wind["res"][len(WLA) * len(WLO) + spot_offset + k]["hourly"]
        H, D, P = [round(x[0], 2) for x in s], [round(x[1]) for x in s], [round(x[2], 1) for x in s]; W, WD = w["wind_speed_10m"][START:], w["wind_direction_10m"][START:]
        out.append({"n": sp["name"], "lat": sp["lat"], "lon": sp["lon"], "f": sp["faces"], "side": sp["label"], "h": H, "d": D, "p": P, "w": W, "wd": WD, "r": [rate(*x, sp["faces"]) for x in zip(H, P, W, WD)]})
    save({"day": NOW.strftime("%Y-%m-%d"), "issued": NOW.strftime("%d %b %Y, %H:%M SAST"), "t0": T0, "stepH": 3, "nt": len(steps), "longT": max(ends) - FADE - START,
          "windT": max([-1] + [i for i, v in enumerate(out[0]["w"]) if v is not None]), "lats": lats, "lons": lons, "box": geo["box"], "land": geo["land"], "spots": out,
          "windSrc": {"name": "Open-Meteo Forecast API", "url": "https://open-meteo.com/en/docs", "note": "wind on a grid of about 40 km"}, "grid": base64.b64encode(bytes(b)).decode()}, "site", AREAS[area])
    best = max(((r, i, s["n"]) for s in out for i, r in enumerate(s["r"]) if r), default=None)
    print(area, len(cells), "sea points,", len(steps), "steps; best", best and (best[0], best[2], times[START + best[1]]))

spots = load("spots.json"); offset = 0
for area in AREAS: build(area, spots[area], offset); offset += len(spots[area])
