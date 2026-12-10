"""Independent connectivity check: every sensor / connector pin must be on the intended net.

Reads the netlist exported by kicad-cli (04_Exports/CubeSat_Multi_Sensor.net) and compares it with
the pin map below, which was written from the datasheets (not from the generator script).
Also checks that every symbol pin exists as a pad of its assigned footprint and vice versa.
Usage: python verify_nets.py <project_root>
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexpr as K

EXPECT = {
    # BME280 (Bosch Table 35, I2C column)
    "U1.1": "GND", "U1.2": "BME280_CS", "U1.3": "I2C_SDA", "U1.4": "I2C_SCL", "U1.5": "GND",
    "U1.6": "+3V3_SENSOR", "U1.7": "GND", "U1.8": "+3V3_SENSOR",
    # BMI088 (Bosch Table 14, SPI column; INT2/INT4 DNC)
    "U2.1": None, "U2.2": "GND", "U2.3": "+3V3_SENSOR", "U2.4": "GND", "U2.5": "IMU_CS_GYRO", "U2.6": "GND",
    "U2.7": "GND", "U2.8": "IMU_SCK", "U2.9": "IMU_MOSI", "U2.10": "IMU_MISO", "U2.11": "+3V3_SENSOR",
    "U2.12": "IMU_INT2", "U2.13": None, "U2.14": "IMU_CS_ACC", "U2.15": "IMU_MISO", "U2.16": "IMU_INT1",
    # TMP117 (TI Table 5-1)
    "U3.1": "I2C_SCL", "U3.2": "GND", "U3.3": "TEMP_ALERT", "U3.4": "GND", "U3.5": "+3V3_SENSOR", "U3.6": "I2C_SDA",
    # OBC connector J2
    "J2.1": "+3V3_OBC", "J2.2": "GND", "J2.3": "I2C_SCL", "J2.4": "I2C_SDA", "J2.5": "GND", "J2.6": "IMU_SCK",
    "J2.7": "IMU_MOSI", "J2.8": "IMU_MISO", "J2.9": "GND", "J2.10": "IMU_CS_ACC", "J2.11": "IMU_CS_GYRO",
    "J2.12": "IMU_INT1", "J2.13": "IMU_INT2", "J2.14": "TEMP_ALERT", "J2.15": "GND", "J2.MP": None,
    # power input
    "J1.1": "+3V3_IN", "J1.2": "GND", "Q1.3": "+3V3_IN", "Q1.2": "+3V3_SENSOR", "JP1.1": "+3V3_OBC", "JP1.2": "+3V3_IN",
    # pull-ups / pull-downs
    "R2.1": "+3V3_SENSOR", "R2.2": "I2C_SCL", "R3.1": "+3V3_SENSOR", "R3.2": "I2C_SDA",
    "R4.1": "+3V3_SENSOR", "R4.2": "TEMP_ALERT", "R5.1": "+3V3_SENSOR", "R5.2": "IMU_CS_ACC",
    "R6.1": "+3V3_SENSOR", "R6.2": "IMU_CS_GYRO", "R7.1": "IMU_INT1", "R7.2": "GND", "R8.1": "IMU_INT2", "R8.2": "GND",
    "JP2.1": "+3V3_SENSOR", "JP2.2": "BME280_CS",
    # decoupling: pin 1 on the rail, pin 2 on GND
    **{"C%d.1" % i: "+3V3_SENSOR" for i in range(1, 8)}, **{"C%d.2" % i: "GND" for i in range(1, 8)},
    # debug header J3
    "J3.1": "+3V3_SENSOR", "J3.2": "GND", "J3.3": "I2C_SCL", "J3.4": "I2C_SDA", "J3.5": "TEMP_ALERT",
    "J3.6": "IMU_SCK", "J3.7": "IMU_MOSI", "J3.8": "IMU_MISO", "J3.9": "IMU_CS_ACC", "J3.10": "IMU_CS_GYRO",
    "J3.11": "IMU_INT1", "J3.12": "IMU_INT2",
    # test points
    "TP1.1": "+3V3_SENSOR", "TP2.1": "GND", "TP3.1": "I2C_SCL", "TP4.1": "I2C_SDA", "TP5.1": "IMU_SCK",
    "TP6.1": "IMU_MOSI", "TP7.1": "IMU_MISO", "TP8.1": "IMU_CS_ACC", "TP9.1": "IMU_CS_GYRO", "TP10.1": "IMU_INT1",
    "TP11.1": "IMU_INT2", "TP12.1": "TEMP_ALERT",
}

root = sys.argv[1]
t = K.parse(open(os.path.join(root, "04_Exports", "CubeSat_Multi_Sensor.net"), encoding="utf-8").read())
got = {}
for n in K.find(K.find1(t, "nets"), "net"):
    name = K.find1(n, "name")[1]
    short = name.rsplit("/", 1)[-1]
    nodes = K.find(n, "node")
    for x in nodes:
        key = K.find1(x, "ref")[1] + "." + K.find1(x, "pin")[1]
        got[key] = None if name.startswith("unconnected-") else short
ok = True
print("PIN-TO-NET CHECK (expected from datasheets vs kicad-cli netlist)")
for k in sorted(EXPECT, key=lambda s: (re.sub(r"\d", "", s.split(".")[0]), int(re.sub(r"\D", "", s.split(".")[0]) or 0), s)):
    e, g = EXPECT[k], got.get(k, "MISSING")
    res = "OK" if e == g else "FAIL"
    ok &= res == "OK"
    print("  %-7s expected %-13s netlist %-13s %s" % (k, e or "(no connect)", g or "(no connect)", res))
extra = sorted(set(got) - set(EXPECT))
for k in extra:
    if not k.startswith(("R1.", "Q1.1")):
        print("  not in map:", k, got[k])
print("nets checked:", len(EXPECT), "->", "ALL OK" if ok else "FAILURES")

print("\nSYMBOL-PIN vs FOOTPRINT-PAD CHECK")
FPDIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
libs = {"CubeSat_Sensors": os.path.join(root, "01_Libraries", "CubeSat_Sensors.pretty")}
pins = {}
for k in got:
    r, p = k.split(".", 1)
    pins.setdefault(r, set()).add(p)
ok2 = True
for c in K.find(K.find1(t, "components"), "comp"):
    ref, fp = K.find1(c, "ref")[1], K.find1(c, "footprint")[1]
    lib, name = fp.split(":")
    path = os.path.join(libs.get(lib, os.path.join(FPDIR, lib + ".pretty")), name + ".kicad_mod")
    pads = set(re.findall(r'\(pad "([^"]+)"', open(path, encoding="utf-8").read()))
    res = "OK" if pads == pins[ref] else "MISMATCH"
    ok2 &= res == "OK"
    srt = lambda s: sorted(s, key=lambda v: (len(v), v))
    print("  %-5s %-64s pins %-40s pads %-40s %s" % (ref, fp, ",".join(srt(pins[ref])), ",".join(srt(pads)), res))
print("components checked:", len(K.find(K.find1(t, "components"), "comp")), "->", "ALL OK" if ok2 else "PROBLEMS")
sys.exit(0 if ok and ok2 else 1)
