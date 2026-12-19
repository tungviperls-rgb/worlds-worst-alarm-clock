[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/tungviperls-rgb/worlds-worst-alarm-clock/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/tungviperls-rgb/worlds-worst-alarm-clock/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

# World's Worst Alarm Clock: Wake the Cat (v7)

Ringing has failed, so the alarm clock has escalated: it has brought in a
construction crane and is winching the cat's whole bed into the air, hauling
the control lever with both hands, feet braced, sweat flying. The orange cat
dangles high above the floor on its pillow, tail and one paw hanging over the
edge, sleep bubbles rising — still fast asleep.

A wordless 1024×1024 illustration drawn entirely in code: a pure-stdlib
scanline rasterizer renders the scene at 2× supersampling, box-downsamples
it, and writes the PNG with a hand-rolled encoder. No text or numerals
anywhere; the clock face uses dots and ticks only.

Bounty: https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3

## Run

```sh
python3 main.py
```

Writes `entry.png` (1024×1024) into `$MAKEFUN_OUTPUT_DIR`, or `output/`
beside `main.py` when that variable is not set. Deterministic: repeated runs produce
byte-identical output.
