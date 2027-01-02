# profile-src

The sources of the animated SVG panels in [`assets/profile/`](../assets/profile/), the ones shown on the profile
[README](../README.md). The SVGs are generated: change the Python here and rebuild them, do not edit the SVG files by hand.

## What is where

| Path | What it is |
|---|---|
| `hero.py` | Builds `hero.svg`, the panel at the top (navigation bar, icon rail, hero card, a column with the "Local time" card and four tiles, "Book a 1:1 call" card). It has no options. |
| `sections.py` | Builds the other 14 SVGs: `about`, `skills`, `code`, `work`, `showcase`, `products`, `stack`, `contact` and the six small `find-*` cards. The text of each panel is written inside the function that draws it. |
| `kit.py` | Shared building blocks: theme tokens, font subsetting and embedding, icons, cards, and `finish()`, which writes each SVG as UTF-8. |
| `input/` | What the panels draw from: the avatar and profile pictures, `logo.svg`, `logos.json` (the tool logos on the stack panel) and the showcase images. |
| `fonts/` | The `.woff2` fonts. Each build subsets them to the characters a panel uses and embeds the result in the SVG. |
| `test_*.py` | Unit tests for the helpers, `kit.py`, every panel of `sections.py` and (`test_hero.py`) the hero panel. |
| `build.sh` | Runs `hero.py`, then `sections.py`. |

## Build

```sh
pip install fonttools brotli       # once
./profile-src/build.sh             # rewrites all 15 SVGs in assets/profile/ (about 15 seconds)
```

`build.sh` stops with a message if `fonttools` or `brotli` is missing. To rebuild only some panels:

```sh
python3 profile-src/hero.py                    # hero.svg
python3 profile-src/sections.py about stack    # the named panels; `cards` is the six find-* cards
```

An unknown panel name lists the valid ones.

The same sources give the same bytes on every build (`kit.py` keeps each font's own timestamp), so a rebuild changes a
panel only if its sources changed. An SVG built before that was fixed also differs once in its base64 font data (the fonts
are subset at build time). Any other difference means the committed SVG was behind its sources. Check what changed with
`git diff --stat` before committing.

## Test

```sh
python3 -m unittest discover -s profile-src
```

The tests build every panel in memory, check that it is well-formed XML with no dangling `url(#id)`, that it loads nothing
from outside and that it points at an SVG committed in `assets/profile/`, and they tie the "premium AI tools" count in the stack
panel's heading, and every other place that states it, to the number of entries in `input/logos.json`. They also check that the
profile [README](../README.md) shows every SVG committed in `assets/profile/`, each with an alt text, and that its "Read as text"
part, [`llms.txt`](../llms.txt) and `site/src/data/profile.ts` say what the panels say (the skills, the six services, the facts
about me, the two products, the handles on the six find-me cards). A few checks run
`sections.py` and `hero.py` as programs, from a copy of `profile-src/` in a temporary folder (the panel names on the command
line, `cards` among them; a `logo.svg` with no path data), so nothing is written under `assets/`. Without `fonttools` every test
is skipped; without `brotli` only the tests that read the `.woff2` fonts are: the `finish()` tests, the two command-line
checks that build panels, and the check that every tool name and category fits inside its chip on the stack panel.

## Changing a panel

1. Edit the text or drawing in `hero.py` or in the matching function of `sections.py`.
2. Rebuild that panel and open the SVG in a browser.
3. The README gives each panel an alt text that sums up the text inside it: the heading and the facts that matter, not every chip
   and label (`stack.svg` lists every tool, its alt text only says how many). If you changed the heading or one of those facts, update the alt text.
   The README's "Read as text" part repeats the skills, services, facts and products of the panels in plain text, `llms.txt`
   the skills, services and products, and `site/src/data/profile.ts` the services, facts and products, so change them there
   too: `test_sections.py` fails when they differ from the panel.

## Adding or removing a tool on the stack panel

The tool chips on `stack.svg` come from `input/logos.json`, a list with one object per tool:

| Key | Meaning |
|---|---|
| `n` | The tool's name, printed on the chip. |
| `c` | Its category. It must be spelled exactly like one of the 11 categories listed in `stack()` in `sections.py`; those are the pills at the top of the panel, and their counts are worked out from this file. An unlisted category is not shown there and its label on the chip is drawn blue. |
| `b` | The logo's background. Only `"#000000"` is read: it gives the logo a black tile. Anything else (`null`) gives a white one. |
| `w` | The logo as a base64-encoded WebP image, drawn at 22 × 22 px. |

The order of the file is the order on the panel: entries are dealt out to the three scrolling rows in turn.

After changing the list:

1. Update the number in the heading and in the text alternative at the top of `stack()`. `test_sections.py` fails until both
   equal the number of entries.
2. The same number is typed by hand in other places: the `about` and `code` panels in `sections.py`, [`README.md`](../README.md),
   [`llms.txt`](../llms.txt) and the site in `site/` (`src/data/profile.ts`, and the heading in `src/App.tsx`). Find them with
   `grep -rnw 91 README.md llms.txt profile-src/*.py site/src` (use the old number). `test_sections.py` fails until they all say
   the new number, except for the sentence on the About panel's "300+ AI tools" card, which it does not read.
   The site keeps its own copy of the tool list, `site/public/data/tools.json` ([`site/README.md`](../site/README.md) describes
   its keys); add or remove the same tool there, because the tests also compare its length with this file's.
3. Rebuild with `python3 profile-src/sections.py stack` and run the tests.
