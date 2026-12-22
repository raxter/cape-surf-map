# Cape surf map

An animated swell, wind and surf-rating map for the Cape Peninsula and the coast from the Overberg to Stilbaai, 14 days ahead. It rebuilds itself every morning.

## How it updates

`.github/workflows/update.yml` runs at about 04:17 Cape Town time. It downloads the forecast, builds the data files and puts the page on GitHub Pages. Two later runs do nothing new unless the first one failed. If every run fails, yesterday's map stays up.

To update it by hand: **Actions → Update the surf map → Run workflow**.

## Set up

1. **Settings → Pages → Build and deployment → Source:** choose **GitHub Actions**.
2. Run the workflow once.

## Change things

| What | Where |
|---|---|
| Surf spots, and the direction each beach faces (degrees, towards the sea) | `spots.json` |
| The rating formula | `rate` in `scripts/build.py` and in `site/index.html`; keep them the same |
| Colours, layout, controls | `site/index.html` |

To run it on your own computer: `scripts/refresh.sh`, then `python3 -m http.server -d site`. It needs only Python 3.

## Good to know

- Ratings are a rough estimate from swell height, period and wind. They ignore tide, swell angle, sandbanks and crowds. Look before you paddle out.
- Beach directions are approximate.
- After about 8 days the swell comes from a longer-range model and is less certain.

## Data

- Swell and wind: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0). The free service is for non-commercial use, and one update asks for about 1,650 points.
- Coastline: [Natural Earth](https://www.naturalearthdata.com/) (public domain).
