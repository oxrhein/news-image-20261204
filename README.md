# Friday 4 December 2026: 48 dated stories, 13 regions, 15 fields — Kim in Beijing, Bitcoin below $51,000, Alaska M7.5 quake

[![make.fun](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/competitions/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/oxrhein/news-image-20261204/rank.svg)](https://make.fun/competitions/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/oxrhein/news-image-20261204/reward.svg)](https://make.fun/competitions/news-image-20261204)

One image that sums up the world's news of **Friday 4 December 2026**:
**48 dated stories across 13 regions and 15 fields**, drawn by a pure-stdlib
Python program (no PIL, no network) into a single 1024×1024 PNG.

## The day in three pictures

- **Kim in Beijing** — Kim Jong Un arrives by armoured train for his first
  state visit to China; Kim and Xi hold Beijing talks, Xi pledging steadfast
  support.
- **Bitcoin below $51,000** — Bitcoin crashes 14% to its lowest in over two
  years after the NSA urges an immediate shift to post-quantum encryption,
  and Apple, Google, Microsoft, Amazon, OpenAI, Anthropic and Oracle back the
  call.
- **Alaska M7.5 quake** — A tsunami warning follows a magnitude 7.5 quake off
  the Aleutian Islands.

## The 48 stories

13 regions: North America (7), South America (4), Western Europe (4),
Eastern Europe (3), Central Asia (1), Middle East (6), North Africa (1),
Sub-Saharan Africa (6), South Asia (5), East Asia (4), Southeast Asia (2),
Caribbean (1), Global / UN (4). 15 fields: politics, conflict, diplomacy,
markets, tech, crypto, climate, health, sport, culture, society, economy,
energy, justice, migration. Every story is dated 4 December 2026 and names
its source outlet in the image.

## How it works

`main.py` (Python 3.13, standard library only) draws the broadsheet with a
built-in 5×7 bitmap font and a tiny PNG encoder (`zlib` + `struct`), then
writes `entry.png` to `$MAKEFUN_OUTPUT_DIR`. The program is fully
deterministic: two runs produce byte-identical output.

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
# stories=48 regions=13 fields=15
# wrote /output/entry.png bytes=43132 dimensions=1024x1024
```

## Entry

- Competition: [news-image-20261204](https://make.fun/competitions/news-image-20261204)
  — "Sum up 4 December's world news in one image", $100 in prizes.
- Built in a session that started after the competition opened (4 Dec 2026).
