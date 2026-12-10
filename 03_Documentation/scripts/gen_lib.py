"""Generate the project symbol + footprint library for the three sensors.

Every number below comes from the official manufacturer datasheets stored in 02_Datasheets:

BME280  Bosch Sensortec BST-BME280-DS001-23 Rev 1.23 (Bosch_BME280_DS002.pdf)
  - Table 35 pin description ............ p.38
  - Landing pattern (top view) .......... p.43, Figure 21
      pads 0.50 (x) x 0.35 (y) mm, pitch 0.65 mm, pad inner edge 0.775 mm from centre
      -> pad centre x = +/-(0.775 + 0.25) = +/-1.025 mm, y = +/-0.325, +/-0.975 mm
      pin 1 TOP-RIGHT, 1..4 down the right column, 5..8 up the left column (clockwise, top view)
  - Package 2.5 x 2.5 x 0.93 mm, metal lid with vent hole ... p.42

BMI088  Bosch Sensortec BST-BMI088-DS000-19 Rev 1.9 (Bosch_BMI088_DS001.pdf)
  - Table 14 pin description ............ p.52
  - Landing pattern (top view) .......... p.55, Figure 11
      side pads 0.675 (x) x 0.25 (y) mm, pitch 0.5 mm, pad inner edge 0.925 mm from centre
      -> side pad centre x = +/-(0.925 + 0.3375) = +/-1.2625 mm, y = -1.5 ... +1.5 mm
      end pads 8 and 16: 0.25 (x) x 0.675 (y), inner edge 1.675 mm -> centre y = +/-2.0125 mm
      pin 1 TOP-RIGHT, 1..7 down the right column, 8 bottom, 9..15 up the left column, 16 top
  - Package 3.0 x 4.5 x 0.95 mm ......... p.54/55

TMP117  Texas Instruments SNOSD82D (TI_TMP117.pdf), DRV0006B WSON-6 2 x 2 mm
  - Table 5-1 pin functions ............. p.4
  - Package outline ..................... p.40 (body 2.0 x 2.0, EP 1.0 x 1.6, leads 0.3 x 0.25..0.35)
  - Example board layout ................ p.41: pads 0.45 (x) x 0.30 (y), pitch 0.65,
      pad centre-to-centre across the package 1.95 mm -> x = +/-0.975 mm.
      The TI land pattern has NO thermal-pad land: TI recommends leaving the exposed pad
      UNSOLDERED for best accuracy (p.35/36: "if soldered, it must be left floating or grounded").
      pin 1 TOP-LEFT, 1..3 down the left column, 4..6 up the right column (top view)

Usage: python gen_lib.py <01_Libraries dir>
"""
import os
import sys
import uuid

NS = uuid.UUID("7c1e4d22-9a3b-4f61-8d0e-5b2a6c9f3e11")
LIB = "CubeSat_Sensors"
DS = {
    "BME280": "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme280-ds002.pdf",
    "BMI088": "https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi088-ds001.pdf",
    "TMP117": "https://www.ti.com/lit/ds/symlink/tmp117.pdf",
}


def uid(*p):
    return str(uuid.uuid5(NS, "/".join(map(str, p))))


def fm(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ------------------------------------------------------------------ symbols --
# (number, name, electrical type, side, position); side L/R: position = y (lib units, y up),
# side T/B: position = x
SYMBOLS = {
    "BME280": dict(
        w=10.16, h=10.16, fp="CubeSat_Sensors:Bosch_BME280_LGA-8_2.5x2.5mm_P0.65mm",
        desc="Bosch BME280 combined humidity / pressure (300-1100 hPa) / temperature sensor, I2C or SPI, "
             "VDD 1.71-3.6 V, VDDIO 1.2-3.6 V, LGA-8 2.5x2.5x0.93 mm metal lid",
        kw="humidity pressure temperature environmental Bosch I2C SPI",
        pins=[("8", "VDD", "power_in", "L", 7.62), ("6", "VDDIO", "power_in", "L", 5.08),
              ("2", "CSB", "input", "L", 0.0), ("5", "SDO", "bidirectional", "L", -5.08),
              ("4", "SCK", "input", "R", 2.54), ("3", "SDI", "bidirectional", "R", -2.54),
              ("1", "GND", "power_in", "B", -2.54), ("7", "GND", "power_in", "B", 2.54)]),
    "BMI088": dict(
        w=12.7, h=15.24, fp="CubeSat_Sensors:Bosch_BMI088_LGA-16_3x4.5mm_P0.5mm",
        desc="Bosch BMI088 6-axis IMU: accelerometer +/-3..24 g (16 bit) + gyroscope +/-125..2000 dps (16 bit), "
             "SPI (PS=GND) or I2C (PS=VDDIO), VDD 2.4-3.6 V, VDDIO 1.2-3.6 V, LGA-16 3x4.5x0.95 mm",
        kw="IMU accelerometer gyroscope 6-axis Bosch SPI I2C",
        pins=[("3", "VDD", "power_in", "L", 12.7), ("11", "VDDIO", "power_in", "L", 10.16),
              ("7", "PS", "input", "L", 2.54), ("2", "NC", "passive", "L", -2.54),
              ("8", "SCK/SCL", "input", "R", 12.7), ("9", "SDI/SDA", "bidirectional", "R", 10.16),
              ("15", "SDO1", "tri_state", "R", 7.62), ("10", "SDO2", "tri_state", "R", 5.08),
              ("14", "~{CSB1}", "input", "R", 2.54), ("5", "~{CSB2}", "input", "R", 0.0),
              ("16", "INT1", "bidirectional", "R", -5.08), ("1", "INT2", "bidirectional", "R", -7.62),
              ("12", "INT3", "bidirectional", "R", -10.16), ("13", "INT4", "bidirectional", "R", -12.7),
              ("4", "GNDA", "power_in", "B", -2.54), ("6", "GNDIO", "power_in", "B", 2.54)]),
    "TMP117": dict(
        w=7.62, h=7.62, fp="CubeSat_Sensors:TI_DRV0006B_WSON-6_2x2mm_P0.65mm_NoEPLand",
        desc="TI TMP117 high-accuracy digital temperature sensor, +/-0.1 C (-20..50 C), 16 bit 7.8125 mC, "
             "I2C/SMBus, V+ 1.7-5.5 V, WSON-6 (DRV) 2x2 mm, exposed pad left unsoldered (not connected to GND)",
        kw="temperature sensor precision I2C SMBus TI",
        pins=[("5", "V+", "power_in", "L", 5.08), ("4", "ADD0", "input", "L", -5.08),
              ("1", "SCL", "input", "R", 2.54), ("6", "SDA", "bidirectional", "R", 0.0),
              ("3", "ALERT", "open_collector", "R", -2.54), ("2", "GND", "power_in", "B", 0.0)]),
}
MPN = {"BME280": ("Bosch Sensortec", "BME280"), "BMI088": ("Bosch Sensortec", "BMI088"),
       "TMP117": ("Texas Instruments", "TMP117AIDRVR")}


def sym_pin(num, name, typ, side, pos, w, h):
    L = 2.54
    if side == "L":
        at = (-(w + L), pos, 0)
    elif side == "R":
        at = (w + L, pos, 180)
    elif side == "T":
        at = (pos, h + L, 270)
    else:
        at = (pos, -(h + L), 90)
    return ('\t\t\t(pin %s line (at %s %s %d) (length 2.54)\n'
            '\t\t\t\t(name "%s" (effects (font (size 1.27 1.27))))\n'
            '\t\t\t\t(number "%s" (effects (font (size 1.27 1.27))))\n\t\t\t)') % (
        typ, fm(at[0]), fm(at[1]), at[2], name, num)


def prop(name, val, x, y, hide=False, just=None):
    e = "(font (size 1.27 1.27))"
    if just:
        e += " (justify %s)" % just
    if hide:
        e += " (hide yes)"
    return '\t\t(property "%s" "%s" (at %s %s 0) (effects %s))' % (name, val, fm(x), fm(y), e)


def symbol_lib():
    o = ['(kicad_symbol_lib', '\t(version 20241209)', '\t(generator "gen_lib.py")', '\t(generator_version "9.0")']
    for name, s in SYMBOLS.items():
        w, h = s["w"], s["h"]
        o += ['\t(symbol "%s"' % name, '\t\t(pin_names (offset 1.016))', '\t\t(exclude_from_sim no)',
              '\t\t(in_bom yes)', '\t\t(on_board yes)']
        o.append(prop("Reference", "U", -w, h + 1.27, just="left"))
        o.append(prop("Value", name, -w, -(h + 1.27), just="left"))
        o.append(prop("Footprint", s["fp"], 0, -(h + 5.08), hide=True))
        o.append(prop("Datasheet", DS[name], 0, -(h + 7.62), hide=True))
        o.append(prop("Description", s["desc"], 0, -(h + 10.16), hide=True))
        o.append(prop("Manufacturer", MPN[name][0], 0, -(h + 12.7), hide=True))
        o.append(prop("MPN", MPN[name][1], 0, -(h + 15.24), hide=True))
        o.append(prop("ki_keywords", s["kw"], 0, 0, hide=True))
        o.append('\t\t(symbol "%s_0_1"\n\t\t\t(rectangle (start %s %s) (end %s %s) '
                 '(stroke (width 0.254) (type default)) (fill (type background)))\n\t\t)' % (
                     name, fm(-w), fm(h), fm(w), fm(-h)))
        o.append('\t\t(symbol "%s_1_1"' % name)
        for p in s["pins"]:
            o.append(sym_pin(*p, w=w, h=h))
        o += ['\t\t)', '\t\t(embedded_fonts no)', '\t)']
    o.append(')')
    return "\n".join(o) + "\n"


# --------------------------------------------------------------- footprints --
def pads_bme280():
    p = {}
    for i, y in enumerate([-0.975, -0.325, 0.325, 0.975]):      # 1..4 right column, top -> bottom
        p[str(1 + i)] = (1.025, y, 0.50, 0.35)
    for i, y in enumerate([0.975, 0.325, -0.325, -0.975]):      # 5..8 left column, bottom -> top
        p[str(5 + i)] = (-1.025, y, 0.50, 0.35)
    return p


def pads_bmi088():
    p = {}
    ys = [-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5]
    for i, y in enumerate(ys):                                  # 1..7 right column, top -> bottom
        p[str(1 + i)] = (1.2625, y, 0.675, 0.25)
    p["8"] = (0.0, 2.0125, 0.25, 0.675)                         # bottom centre
    for i, y in enumerate(reversed(ys)):                        # 9..15 left column, bottom -> top
        p[str(9 + i)] = (-1.2625, y, 0.675, 0.25)
    p["16"] = (0.0, -2.0125, 0.25, 0.675)                       # top centre
    return p


def pads_tmp117():
    p = {}
    for i, y in enumerate([-0.65, 0.0, 0.65]):                  # 1..3 left column, top -> bottom
        p[str(1 + i)] = (-0.975, y, 0.45, 0.30)
    for i, y in enumerate([0.65, 0.0, -0.65]):                  # 4..6 right column, bottom -> top
        p[str(4 + i)] = (0.975, y, 0.45, 0.30)
    return p


FOOTPRINTS = {
    "Bosch_BME280_LGA-8_2.5x2.5mm_P0.65mm": dict(
        part="BME280", body=(2.5, 2.5), pads=pads_bme280, pin1="TR", shape="rect",
        descr="Bosch BME280 LGA-8 2.5x2.5x0.93 mm metal-lid package, 0.65 mm pitch. Land pattern per Bosch BME280 "
              "datasheet Rev 1.23 Fig. 21 p.43: pads 0.50x0.35 mm, inner pad edge 0.775 mm from centre. PIN 1 TOP-RIGHT, "
              "clockwise numbering (top view). Keep the vent hole in the lid free.",
        note="Vent hole on lid: do not cover (conformal coat / potting)"),
    "Bosch_BMI088_LGA-16_3x4.5mm_P0.5mm": dict(
        part="BMI088", body=(3.0, 4.5), pads=pads_bmi088, pin1="TR", shape="rect",
        descr="Bosch BMI088 LGA-16 3.0x4.5x0.95 mm, 0.5 mm pitch. Land pattern per Bosch BMI088 datasheet Rev 1.9 "
              "Fig. 11 p.55: side pads 0.675x0.25 mm (inner edge 0.925 mm from centre), end pads 8/16 0.25x0.675 mm "
              "(inner edge 1.675 mm). PIN 1 TOP-RIGHT (top view). Bosch: no vias/tracks/copper on the top layer under the sensor.",
        note="Bosch p.55: top-layer wiring no-go area under the sensor"),
    "TI_DRV0006B_WSON-6_2x2mm_P0.65mm_NoEPLand": dict(
        part="TMP117", body=(2.0, 2.0), pads=pads_tmp117, pin1="TL", shape="roundrect",
        descr="TI DRV0006B WSON-6 2x2x0.8 mm, 0.65 mm pitch, for TMP117. Land pattern per TI SNOSD82D p.41: pads "
              "0.45x0.30 mm, 1.95 mm centre-to-centre. The exposed thermal pad is intentionally NOT given a land: "
              "TI recommends leaving it unsoldered for best accuracy (SNOSD82D 10.1). PIN 1 TOP-LEFT (top view).",
        note="EP unsoldered per TI; keep copper pour away from U for thermal isolation"),
}


def footprint(n, d):
    bw, bh = d["body"]
    o = ['(footprint "%s"' % n, '\t(version 20241229)', '\t(generator "gen_lib.py")', '\t(generator_version "9.0")',
         '\t(layer "F.Cu")', '\t(descr "%s %s")' % (d["descr"], DS[d["part"]]),
         '\t(tags "%s %s")' % (d["part"], n.split("_")[2])]

    def fprop(name, val, x, y, layer, hide=False, size=1.0, th=0.15):
        h = " (hide yes)" if hide else ""
        return ('\t(property "%s" "%s" (at %s %s 0) (layer "%s") (uuid "%s")\n'
                '\t\t(effects (font (size %s %s) (thickness %s))%s)\n\t)') % (
            name, val, fm(x), fm(y), layer, uid(n, name), fm(size), fm(size), fm(th), h)

    o.append(fprop("Reference", "REF**", 0, -(bh / 2 + 1.1), "F.SilkS"))
    o.append(fprop("Value", d["part"], 0, bh / 2 + 1.1, "F.Fab"))
    o.append(fprop("Datasheet", DS[d["part"]], 0, 0, "F.Fab", hide=True))
    o.append(fprop("Description", d["descr"][:120], 0, 0, "F.Fab", hide=True))
    o.append('\t(attr smd)')
    k = 0

    def line(a, b, layer, w):
        nonlocal k
        k += 1
        return ('\t(fp_line (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (layer "%s") (uuid "%s"))'
                % (fm(a[0]), fm(a[1]), fm(b[0]), fm(b[1]), fm(w), layer, uid(n, "l", k)))

    pads = d["pads"]()
    # pad extents -> silkscreen corner marks outside copper (>= 0.2 mm clearance)
    px = max(abs(x) + w / 2 for x, y, w, h in pads.values())
    py = max(abs(y) + h / 2 for x, y, w, h in pads.values())
    sx, sy = max(bw / 2, px) + 0.2, max(bh / 2, py) + 0.2
    ln = 0.4
    for ax in (-1, 1):
        for ay in (-1, 1):
            o.append(line((ax * sx, ay * sy), (ax * (sx - ln), ay * sy), "F.SilkS", 0.12))
            o.append(line((ax * sx, ay * sy), (ax * sx, ay * (sy - ln)), "F.SilkS", 0.12))
    dx = sx + 0.35 if d["pin1"] == "TR" else -(sx + 0.35)
    o.append('\t(fp_circle (center %s %s) (end %s %s) (stroke (width 0.12) (type solid)) (fill yes) '
             '(layer "F.SilkS") (uuid "%s"))' % (fm(dx), fm(-sy), fm(dx + 0.15), fm(-sy), uid(n, "dot")))
    # fab outline with chamfer at pin-1 corner
    ch, hx, hy = 0.4, bw / 2, bh / 2
    if d["pin1"] == "TR":
        pts = [(-hx, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy), (-hx, hy), (-hx, -hy)]
    else:
        pts = [(-hx + ch, -hy), (hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy + ch), (-hx + ch, -hy)]
    for a, b in zip(pts, pts[1:]):
        o.append(line(a, b, "F.Fab", 0.1))
    cx, cy = round(max(hx, px) + 0.25, 3), round(max(hy, py) + 0.25, 3)
    cpts = [(-cx, -cy), (cx, -cy), (cx, cy), (-cx, cy), (-cx, -cy)]
    for a, b in zip(cpts, cpts[1:]):
        o.append(line(a, b, "F.CrtYd", 0.05))
    o.append(('\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab") (uuid "%s")\n'
              '\t\t(effects (font (size 0.5 0.5) (thickness 0.08)))\n\t)') % uid(n, "fabref"))
    o.append(('\t(fp_text user "%s" (at 0 %s 0) (layer "Cmts.User") (uuid "%s")\n'
              '\t\t(effects (font (size 0.4 0.4) (thickness 0.06)))\n\t)') % (d["note"], fm(cy + 1.6), uid(n, "note")))
    for num, (x, y, w, h) in sorted(pads.items(), key=lambda t: int(t[0])):
        shape = "roundrect" if d["shape"] == "roundrect" else "rect"
        extra = " (roundrect_rratio 0.1667)" if shape == "roundrect" else ""
        o.append('\t(pad "%s" smd %s (at %s %s) (size %s %s) (layers "F.Cu" "F.Paste" "F.Mask")%s (uuid "%s"))' % (
            num, shape, fm(x), fm(y), fm(w), fm(h), extra, uid(n, "pad", num)))
    o.append('\t(embedded_fonts no)')
    o.append(')')
    return "\n".join(o) + "\n"


def self_check():
    b = pads_bme280()
    assert len(b) == 8 and b["1"][0] > 0 and b["1"][1] < 0                      # pin 1 top-right
    assert abs((b["1"][0] - 0.25) - 0.775) < 1e-9                               # inner edge 0.775
    assert abs(b["2"][1] - b["1"][1] - 0.65) < 1e-9
    m = pads_bmi088()
    assert len(m) == 16 and m["1"][0] > 0 and m["1"][1] < 0
    assert abs((m["1"][0] - 0.3375) - 0.925) < 1e-9                             # inner edge 0.925
    assert abs((m["8"][1] - 0.3375) - 1.675) < 1e-9                             # inner edge 1.675
    assert abs((m["7"][1] - m["1"][1]) - 3.0) < 1e-9                            # 6 x 0.5 mm
    t = pads_tmp117()
    assert len(t) == 6 and t["1"][0] < 0 and t["1"][1] < 0                      # pin 1 top-left
    assert abs((t["6"][0] - t["1"][0]) - 1.95) < 1e-9


def main(libdir):
    self_check()
    with open(os.path.join(libdir, LIB + ".kicad_sym"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(symbol_lib())
    pretty = os.path.join(libdir, LIB + ".pretty")
    os.makedirs(pretty, exist_ok=True)
    for n, d in FOOTPRINTS.items():
        with open(os.path.join(pretty, n + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(footprint(n, d))
        print("wrote", n)
    print("wrote", LIB + ".kicad_sym with", ", ".join(SYMBOLS))


if __name__ == "__main__":
    main(sys.argv[1])
