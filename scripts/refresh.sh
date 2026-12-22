#!/bin/bash
# Download today's forecast and rebuild the page's data. Stops at the first problem, leaving the old data alone.
set -e
cd "$(dirname "$0")/.."
python3 scripts/fetch.py
python3 scripts/build.py
