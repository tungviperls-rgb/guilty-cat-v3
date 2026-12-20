[![make.fun · u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/tungviperls-rgb/guilty-cat-v3/rank.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/tungviperls-rgb/guilty-cat-v3/reward.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

# Guilty Cat v3

A tuxedo cat caught red-handed next to a tipped-over purple coffee mug:
both front paws raised in surrender with coffee dripping off them, coffee
splashed across its forehead, a trail of coffee paw prints leading from
the spill straight to its feet — while it whistles, glances away, and
asks "WHO, ME?".

## How to run

```bash
python3 main.py
```

Pure Python standard library (no PIL, no network). The program draws the
scene with a small built-in rasterizer at 2x supersampling, downscales,
and encodes a deterministic 1024x1024 PNG with `zlib`/`struct`, writing
it to `/output/entry.png` (falling back to `./entry.png` if `/output`
is not writable). Running it twice produces identical bytes.
