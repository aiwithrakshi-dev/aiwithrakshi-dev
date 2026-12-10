#!/usr/bin/env sh
# Rebuilds every animated profile panel in ../assets/profile from the sources here.
# Requires Python 3 with fonttools + brotli:  pip install fonttools brotli
set -e
cd "$(dirname "$0")"
python3 -c "import fontTools, brotli" 2>/dev/null || {
  echo "profile-src needs Python 3 with fonttools and brotli:  pip install fonttools brotli" >&2
  exit 1
}
python3 hero.py
python3 sections.py
