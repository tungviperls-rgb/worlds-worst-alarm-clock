[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/tungviperls-rgb/worlds-worst-alarm-clock/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/tungviperls-rgb/worlds-worst-alarm-clock/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

# World's Worst Alarm Clock: Wake the Cat (v6)

The alarm clock has given up on ringing and gone physical: it is hauling the
blanket off the bed with both hands, feet skidding, sweat flying, teeth
gritted. The orange cat, fast asleep on its pillow at dawn, holds the other
corner with a single paw — and is winning without even waking up.

A wordless 1024×1024 illustration drawn entirely in code: a pure-stdlib
scanline rasterizer renders the scene at 2× supersampling, box-downsamples
it, and writes the PNG with a hand-rolled encoder. No text or numerals
anywhere; the clock face uses dots and ticks only.

Bounty: https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3

## Run

```sh
python3 main.py
```

Writes `entry.png` (1024×1024) into `$MAKEFUN_OUTPUT_DIR`, or `./output/`
when that variable is not set. Deterministic: repeated runs produce
byte-identical output.
