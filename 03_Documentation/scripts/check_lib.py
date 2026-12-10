"""Independent cross-check of the custom footprints and symbols.

1. Each custom footprint is compared pad-by-pad with the matching KiCad 9 stock footprint
   (the stock Bosch footprints are drawn rotated 90 degrees: (x, y) -> (y, -x)).
2. Each custom symbol is compared pin-number/pin-name with the KiCad 9 stock symbol.
3. Every symbol pin number must exist as a footprint pad and vice versa.
Usage: python check_lib.py <project_root>
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexpr as K
root = sys.argv[1]
STOCK = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
lib = os.path.join(root, "01_Libraries")
K.CUSTOM_LIBS["CubeSat_Sensors"] = os.path.join(lib, "CubeSat_Sensors.kicad_sym")

def pads(path):
    t = K.parse(open(path, encoding="utf-8").read())
    out = {}
    for p in K.find(t, "pad"):
        if str(p[2]) != "smd":
            continue
        at, sz = K.find1(p, "at"), K.find1(p, "size")
        w, h = float(sz[1]), float(sz[2])
        if len(at) > 3 and int(float(at[3])) % 180 == 90:
            w, h = h, w
        if p[1]:                      # skip un-numbered paste-only pads
            out[p[1]] = (float(at[1]), float(at[2]), w, h)
    return out

cases = [
    ("BME280", "Bosch_BME280_LGA-8_2.5x2.5mm_P0.65mm",
     ("Package_LGA", "Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering"), True, ("Sensor", "BME280")),
    ("BMI088", "Bosch_BMI088_LGA-16_3x4.5mm_P0.5mm",
     ("Package_LGA", "Bosch_LGA-16_4.5x3mm_P0.5mm_LayoutBorder7x1y_ClockwisePinNumbering"), True, ("Sensor_Motion", "BMI088")),
    ("TMP117", "TI_DRV0006B_WSON-6_2x2mm_P0.65mm_NoEPLand",
     ("Package_SON", "WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm"), False, ("Sensor_Temperature", "TMP117xxDRV")),
]
ok = True
for part, fp, (slib, sfp), rot, (ssl, ssn) in cases:
    mine = pads(os.path.join(lib, "CubeSat_Sensors.pretty", fp + ".kicad_mod"))
    stock = pads(os.path.join(STOCK, slib + ".pretty", sfp + ".kicad_mod"))
    print("== %s  custom %s  vs  stock %s:%s%s" % (part, fp, slib, sfp, "  (stock rotated 90 deg)" if rot else ""))
    for n in sorted(set(mine) | set(stock), key=lambda s: (len(s), s)):
        a, b = mine.get(n), stock.get(n)
        if b and rot:   # undo stock rotation: stock (xs, ys) = (y, -x)  ->  x = -ys, y = xs
            b = (-b[1], b[0], b[3], b[2])
        if a is None:
            print("   pad %-3s only in stock %s  (%s)" % (n, b, "exposed pad - intentionally omitted, TI: leave EP unsoldered" if part == "TMP117" else "UNEXPECTED"))
            ok &= part == "TMP117" and n == "7"
            continue
        same = b is not None and all(abs(p - q) < 1e-3 for p, q in zip(a, b))
        verdict = "MATCH" if same else "DIFF"
        if not same and part == "TMP117" and b is not None:
            # stock WSON-6 is a generic IPC land; TI DRV0006B land differs in size only.
            # Pin order must still match: same row (sign of x) and same y.
            same = (a[0] > 0) == (b[0] > 0) and abs(a[1] - b[1]) < 1e-3
            verdict = "SAME PIN POSITION, land size per TI p.41 (stock = generic IPC land)" if same else "PIN ORDER DIFF"
        ok &= same
        print("   pad %-3s custom x=%7.4f y=%7.4f %.3fx%.3f   stock %s  %s" % (n, *a, ("x=%7.4f y=%7.4f %.3fx%.3f" % b) if b else "-", verdict))
    sym = K.pins(K.flat_symbol("CubeSat_Sensors", part))
    stk = K.pins(K.flat_symbol(ssl, ssn))
    print("   symbol pins (custom name / stock name / custom type):")
    for n in sorted(sym, key=int):
        print("     %-3s %-10s %-10s %s" % (n, sym[n][3], stk.get(n, (0, 0, 0, "-"))[3], sym[n][4]))
    if set(sym) != set(stk):
        print("   symbol pin numbers differ from stock:", set(sym) ^ set(stk))
    pin_pad = set(sym) == set(mine)
    ok &= pin_pad
    print("   symbol pins == footprint pads:", "OK" if pin_pad else "MISMATCH", sorted(sym, key=int))
print("ALL OK" if ok else "PROBLEMS FOUND")
