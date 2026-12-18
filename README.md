[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/tungviperls-rgb/worlds-worst-alarm-clock/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/tungviperls-rgb/worlds-worst-alarm-clock/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

# World's Worst Alarm Clock: Wake the Cat

The alarm clock has completely given up. Instead of waking the orange cat,
it has climbed into bed beside it: tucked under the same patchwork quilt,
eyes closed, snoring, its hands drooping like a tired moustache, one bell
muffled by a striped sock, a small white surrender flag drooping from the
other bell — and the cat's paw resting on its snooze button, in its sleep.
The cat, belly-up with toe beans showing, wins without even waking.

A single square image (1024x1024), no text and no numerals anywhere —
tick marks only on the clock face, snoring shown with bubbles, not letters.

Entry for the make.fun bounty:
https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3

## How it is made

`main.py` is pure Python standard library: a small anti-aliased rasterizer
(ellipses, capsules, polygons, arcs, stars) with a hand-written PNG
encoder (`zlib`/`struct`). Texture is procedural and seeded — thousands of
fur strokes, a stitched patchwork quilt with woven dot pattern and grain,
wood-grain headboard, speckled wall, moonlit round window. Fully
deterministic: every run produces byte-identical output.

## Run

```bash
python3 main.py
```

Writes `/output/entry.png` (1024x1024) and mirrors it to
`./output/entry.png` next to the script.
