"""Draw the system architecture block diagram (03_Documentation/System_Architecture.svg/.png)."""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

out = os.path.join(sys.argv[1], "03_Documentation")
fig, ax = plt.subplots(figsize=(14, 7.6))
ax.set_xlim(0, 140); ax.set_ylim(0, 76); ax.axis("off")
INK, MUTE = "#1f2933", "#52606d"
C = {"pwr": "#fde8d0", "env": "#d9f0e3", "imu": "#dbe7f7", "tmp": "#fbe0e0", "com": "#ece3f7", "obc": "#e4e7eb"}

def box(x, y, w, h, title, body, col):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=col, ec=INK, lw=1.2))
    ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=10.5, weight="bold", color=INK)
    ax.text(x + w / 2, y + h - 6.0, body, ha="center", va="top", fontsize=8.3, color=MUTE, linespacing=1.35)

def arrow(x1, y1, x2, y2, label="", col=INK, lw=1.6, dy=1.0, both=False):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=col, lw=lw, shrinkA=0, shrinkB=0))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, ha="center", va="bottom", fontsize=8, color=col)

ax.text(70, 74.5, "CubeSat Environmental & Inertial Sensor Board - system architecture (v1.0)", ha="center",
        va="top", fontsize=14, weight="bold", color=INK)
ax.text(70, 70.6, "Educational design - not flight qualified. Sheet numbers refer to the KiCad hierarchy.",
        ha="center", va="top", fontsize=9, color=MUTE)

box(2, 30, 22, 22, "PDU (Project 03)", "J5 SENSOR_3V3\nregulated 3.3 V", "#ffffff")
box(30, 28, 26, 26, "01 POWER_INPUT", "J1 JST XH 2-pin\nQ1 P-FET reverse polarity\nC1 10 uF + C2 100 nF\nJP1 OBC-power option\nTP1 / TP2", C["pwr"])
box(64, 50, 28, 17, "02 ENVIRONMENTAL", "U1 Bosch BME280\nT / P / RH, I2C 0x76\nCSB=VDDIO, SDO=GND", C["env"])
box(64, 29, 28, 18, "03 INERTIAL", "U2 Bosch BMI088\naccel + gyro, 4-wire SPI\nPS=GND, 2 chip selects", C["imu"])
box(64, 8, 28, 18, "04 TEMPERATURE", "U3 TI TMP117\n+/-0.1 C, I2C 0x48\nADD0=GND, ALERT", C["tmp"])
box(104, 29, 16, 38, "05 COMM", "I2C pull-ups\nR2/R3 2.2k\n\nALERT pull-up R4\n\nCS pull-ups\nR5/R6 10k\n\nINT pull-downs\nR7/R8 100k\n\nJ3 debug header", C["com"])
box(124, 18, 14, 46, "06 OBC", "J2 JST GH\n15-pin\n\n3V3 (JP1)\n4x GND\nSCL SDA\nSCK MOSI\nMISO\nCS_ACC\nCS_GYRO\nINT1 INT2\nTEMP_ALERT", C["obc"])

arrow(24.4, 41, 29.6, 41, "3.3 V", dy=0.8)
# rail
ax.plot([56.4, 60, 60, 60], [41, 41, 58, 17], color="#c2410c", lw=2)
for y in (58, 38, 17):
    arrow(60, y, 63.6, y, col="#c2410c", lw=2)
ax.text(58.6, 61.5, "+3V3_SENSOR", fontsize=8.5, color="#c2410c", ha="center")
# I2C bus
arrow(92.4, 58, 103.6, 58, "", col="#047857", both=True)
arrow(92.4, 13, 101.5, 13, "", col="#047857", both=False)
ax.plot([101.5, 101.5], [13, 58], color="#047857", lw=1.6)
ax.text(96.8, 59.0, "I2C", fontsize=7.5, color="#047857", ha="center", va="bottom")
ax.text(102.6, 22, "shared I2C bus, 400 kHz", fontsize=7, color="#047857", ha="left", va="center", rotation=90)
ax.text(96.8, 13.8, "I2C+ALERT", fontsize=7, color="#047857", ha="center", va="bottom")
# SPI
arrow(92.4, 40, 103.6, 40, "", col="#1d4ed8", both=True)
ax.text(96.8, 40.8, "SPI + 2 CS", fontsize=7, color="#1d4ed8", ha="center", va="bottom")
arrow(92.4, 33, 103.6, 33, "", col="#1d4ed8")
ax.text(96.8, 33.8, "INT1/INT2", fontsize=7, color="#1d4ed8", ha="center", va="bottom")
arrow(120.4, 48, 123.6, 48, "", col=INK, both=True, lw=2.2)
ax.text(122, 49.5, "all", fontsize=7, ha="center", color=INK)
arrow(131, 17.6, 131, 4, "", col=MUTE)
ax.text(124, 2.5, "to spacecraft OBC (harness < 20 cm)", fontsize=8, ha="center", color=MUTE)
ax.text(43, 25.0, "+3V3_OBC from J2 pin 1 reaches the rail only\nif JP1 is closed (never two supplies at once)", fontsize=7.5, color=MUTE, ha="center", va="top")
fig.savefig(os.path.join(out, "System_Architecture.svg"), bbox_inches="tight")
fig.savefig(os.path.join(out, "System_Architecture.png"), dpi=160, bbox_inches="tight")
print("ok")
