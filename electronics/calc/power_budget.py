"""Average current of the head electronics (rev C plan). Values are assumptions to be replaced by measurements.

    python power_budget.py
"""
import math

CUP_RAD = 0.034                                    # m
rev = lambda v: v / 3 / (2 * math.pi * CUP_RAD)    # rotor rev/s at wind v (cup factor 1/3)

ITEMS = [  # name, average current in uA, source / assumption
    ("nRF52840 sleep (System ON, RAM retained, RTC, LFRC)", 3.0, "assumed, measure (datasheet ~1.5-3 uA + LFRC)"),
    ("BLE advertising, 1 s interval, 0 dBm, DCDC", 13.28 * 1.5, "Online Power Profiler 13.28 uC/event, +50 % (DevZone: +54 % measured)"),
    ("TMAG5273 angle, 2 Hz (conversion + I2C)", 2 * 0.5, "assumed 0.5 uC per sample"),
    ("TMR latch TMR1215S / LF11215TMR", 1.5, "datasheet 1.5 uA"),
    ("rotor edge wake-ups at 6 m/s (2 edges/rev, 30 nC each)", 2 * rev(6) * 0.030, "assumed 3 mA x 10 us"),
    ("BMP390, forced mode once a minute", 1.45, "datasheet 3.2 uA at 1 Hz -> /60 + sleep 1.4 uA"),
    ("LIS2DW12, 1.6 Hz low-power mode 1", 1.0, "datasheet 0.38 uA; up to 2.9 uA measured (ST community)"),
    ("BQ25504 harvester quiescent", 0.33, "datasheet (BQ25570: 0.49 uA)"),
]

total = 0.0
for name, ua, src in ITEMS:
    total += ua
    print(f"{ua:7.2f} uA  {name}  [{src}]")
print(f"{total:7.2f} uA  total at 6 m/s wind;  storm (40 m/s) adds {2 * (rev(40) - rev(6)) * 0.030:.1f} uA")
for cap in (200, 280):
    print(f"cell {cap} mAh LiFePO4 14250: {cap / (total * 24e-3):.0f} days without sun")
print(f"per day {total * 24e-3:.2f} mAh; advertising is {ITEMS[1][1] / total:.0%} of the total"
      " -> the advertising interval is the main lever")
