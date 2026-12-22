"""Downloads the day's forecasts from Open-Meteo into cache/ (about 1,600 points in all)."""
from common import *
spots = load("spots.json")

if not fresh("wind.json"):   # first and smallest, so a rate limit shows up early
    lats = [round(-36.5 + i * .4, 2) for i in range(13)]; lons = [round(16.7 + j * .4, 2) for j in range(15)]
    pts = [(a, b) for a in lats for b in lons] + [(s["lat"], s["lon"]) for area in AREAS for s in spots[area]]
    save({"lats": lats, "lons": lons, "res": ask(WIND, pts, ("wind_speed_10m", "wind_direction_10m"), "wind", wind_speed_unit="kmh")}, "cache", "wind.json")

for area in AREAS:
    if fresh(area + ".json"): continue
    geo = load("geo", area + ".json"); grid = [(a, b) for a in geo["lats"] for b in geo["lons"]]
    far = ask(MARINE, geo["long_range_points"], SWELL, area + " long range", models="ncep_gfswave025")
    near = ask(MARINE, [grid[i] for i in geo["sea"]] + [(s["lat"], s["lon"]) for s in spots[area]], SWELL, area + " swell")
    n = len(geo["sea"]); save({"grid": near[:n], "spots": near[n:], "long_range": far}, "cache", area + ".json")
