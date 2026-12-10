"""Generate the CubeSat Environmental & Inertial Sensor Board (KiCad 9 hierarchical schematic).

Project 05. Same method as Projects 03/04: native KiCad 9 S-expression files are written by
script. Passive parts, connectors, jumpers, the MOSFET and power symbols are copied from the
official KiCad 9.0 libraries; the three sensors (BME280, BMI088, TMP117) come from the project
library 01_Libraries/CubeSat_Sensors (built by gen_lib.py from the manufacturer datasheets).
Wire end points are computed from the library pin data, so every wire ends exactly on a pin.
Connectivity is verified independently afterwards (kicad-cli netlist + ERC + verify_nets.py).

Usage:  python gen_board.py <project_root>      (writes into <project_root>/00_Project)
"""
import json
import os
import sys
import uuid as _uuid

import kisexpr as K

PROJECT = "CubeSat_Multi_Sensor"
DATE = "2026-12-10"
REV = "1.0"
COMPANY = "Educational design - NOT flight qualified"
NS = _uuid.UUID("5a7d2c10-3b9e-4c2f-9e61-0d8b4f7a2c55")


def uid(*parts):
    return str(_uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def f(v):
    return K.fmt(float(v))


def eff(justify=None, hide=False, size=1.27, bold=False):
    s = "(effects (font (size %s %s)%s)" % (f(size), f(size), " (bold yes)" if bold else "")
    if justify:
        s += " (justify %s)" % justify
    if hide:
        s += " (hide yes)"
    return s + ")"


ROOT_UUID = uid("root")


class Part:
    def __init__(self, sheet, lib_id, ref, value, x, y, rot, mirror, flat, fields):
        self.sheet, self.lib_id, self.ref, self.value = sheet, lib_id, ref, value
        self.x, self.y, self.rot, self.mirror = x, y, rot, mirror
        self.flat, self.fields = flat, fields
        self.pin_data = K.pins(flat)

    def p(self, num):
        px, py, _, _, _ = self.pin_data[str(num)]
        if self.mirror:
            px = -px
        dx, dy = K.xform(px, py, self.rot)
        return (round(self.x + dx, 4), round(self.y + dy, 4))


class Sheet:
    def __init__(self, key, filename, title, paper="A4", page="1"):
        self.key, self.filename, self.title, self.paper, self.page = key, filename, title, paper, page
        self.parts, self.wires, self.labels, self.hlabels = [], [], [], []
        self.texts, self.rects, self.sheets, self.ncs = [], [], [], []
        self.libs = {}
        self.pwr_count = 0
        self.path = "/" + ROOT_UUID if key == "root" else None
        self.uuid = ROOT_UUID if key == "root" else uid("sheetfile", key)

    def part(self, lib, name, ref, value, x, y, rot=0, mirror=False, fp=None,
             ref_at=None, val_at=None, fields=None, ref_just=None, val_just=None, show_fields=()):
        flat = K.flat_symbol(lib, name)
        lib_id = lib + ":" + name
        self.libs[lib_id] = flat
        props = {p[1]: p[2] for p in K.find(flat, "property")}
        flds = {
            "Reference": ref,
            "Value": value,
            "Footprint": fp if fp is not None else props.get("Footprint", ""),
            "Datasheet": props.get("Datasheet", ""),
            "Description": props.get("Description", ""),
        }
        if fields:
            flds.update(fields)
        pt = Part(self, lib_id, ref, value, x, y, rot, mirror, flat, flds)
        pt.ref_at, pt.val_at = ref_at, val_at
        pt.ref_just, pt.val_just = ref_just, val_just
        pt.show_fields = show_fields
        self.parts.append(pt)
        return pt

    def gnd(self, x, y, rot=0):
        self.pwr_count += 1
        ref = "#PWR%s%02d" % (self.page, self.pwr_count)
        if rot == 0:
            return self.part("power", "GND", ref, "GND", x, y, ref_at=(x, y + 6.35), val_at=(x, y + 4.4))
        return self.part("power", "GND", ref, "GND", x, y, rot=rot,
                         ref_at=(x - 6.35, y), val_at=(x - 4.6, y), ref_just="", val_just="")

    def pwr_flag(self, x, y, rot=0):
        self.pwr_count += 1
        ref = "#FLG%s%02d" % (self.page, self.pwr_count)
        return self.part("power", "PWR_FLAG", ref, "PWR_FLAG", x, y, rot=rot,
                         ref_at=(x, y - 1.9), val_at=(x, y - 4.2))

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.wires.append((a, b))

    def label(self, name, x, y, rot=0):
        self.labels.append((name, x, y, rot))

    def hlabel(self, name, x, y, rot, shape):
        self.hlabels.append((name, x, y, rot, shape))

    def nc(self, x, y):
        self.ncs.append((x, y))

    def text(self, s, x, y, size=1.27, bold=False):
        self.texts.append((s, x, y, size, bold))

    def rect(self, x1, y1, x2, y2, title=None):
        self.rects.append((x1, y1, x2, y2))
        if title:
            self.text(title, x1 + 1.27, y1 + 1.27, size=1.5, bold=True)

    def junctions(self):
        cnt = {}
        for a, b in self.wires:
            for p in (a, b):
                cnt[p] = cnt.get(p, 0) + 1
        pinpts = set()
        for pt in self.parts:
            for n in pt.pin_data:
                pinpts.add(pt.p(n))
        for p in list(cnt):
            if p in pinpts:
                cnt[p] += 1
        for (a, b) in self.wires:
            for p in list(cnt):
                if p in (a, b):
                    continue
                if a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]):
                    cnt[p] += 2
                if a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                    cnt[p] += 2
        return sorted(p for p, c in cnt.items() if c >= 3)

    def split_wires(self):
        """Break every wire at points where another wire ends on it (T-junction), as eeschema does
        when you draw such a connection. Without this, kicad-cli does not join a wire that ends in the
        middle of another one."""
        ends = set(p for w in self.wires for p in w)
        out = []
        for a, b in self.wires:
            cuts = [p for p in ends if p not in (a, b) and (
                (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or
                (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])))]
            pts = sorted([a, b] + cuts, key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
            out += list(zip(pts, pts[1:]))
        self.wires = out

    def render(self, comments=()):
        self.split_wires()
        o = ["(kicad_sch", '\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")',
             "\t(uuid %s)" % q(self.uuid), '\t(paper "%s")' % self.paper]
        tb = '\t(title_block\n\t\t(title %s)\n\t\t(date "%s")\n\t\t(rev "%s")\n\t\t(company %s)' % (
            q(self.title), DATE, REV, q(COMPANY))
        for i, c in enumerate(comments, 1):
            tb += "\n\t\t(comment %d %s)" % (i, q(c))
        o.append(tb + "\n\t)")
        o.append("\t(lib_symbols")
        for lid, flat in sorted(self.libs.items()):
            fl = K.deepcopy(flat)
            fl[1] = lid
            o.append(K.dump(fl, 2))
        o.append("\t)")
        for j in self.junctions():
            o.append("\t(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid %s))" % (
                f(j[0]), f(j[1]), q(uid(self.key, "j", j))))
        for (x, y) in self.ncs:
            o.append("\t(no_connect (at %s %s) (uuid %s))" % (f(x), f(y), q(uid(self.key, "nc", x, y))))
        for i, (a, b) in enumerate(self.wires):
            o.append("\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid %s))" % (
                f(a[0]), f(a[1]), f(b[0]), f(b[1]), q(uid(self.key, "w", i, a, b))))
        for i, (x1, y1, x2, y2) in enumerate(self.rects):
            o.append("\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type dash) (color 0 72 132 1)) (fill (type none)) (uuid %s))" % (
                f(x1), f(y1), f(x2), f(y2), q(uid(self.key, "r", i))))
        for i, (s, x, y, size, bold) in enumerate(self.texts):
            o.append("\t(text %s (exclude_from_sim no) (at %s %s 0) %s (uuid %s))" % (
                q(s), f(x), f(y), eff("left top", size=size, bold=bold), q(uid(self.key, "t", i))))
        for i, (name, x, y, rot) in enumerate(self.labels):
            just = "left bottom" if rot in (0, 90) else "right bottom"
            o.append("\t(label %s (at %s %s %d) (fields_autoplaced yes) %s (uuid %s))" % (
                q(name), f(x), f(y), rot, eff(just), q(uid(self.key, "l", i, name))))
        for i, (name, x, y, rot, shape) in enumerate(self.hlabels):
            just = "left" if rot == 0 else "right"
            o.append("\t(hierarchical_label %s (shape %s) (at %s %s %d) (fields_autoplaced yes) %s (uuid %s))" % (
                q(name), shape, f(x), f(y), rot, eff(just), q(uid(self.key, "h", i, name))))
        for pt in self.parts:
            o.append(self.render_part(pt))
        for sh in self.sheets:
            o.append(sh)
        if self.key == "root":
            o.append('\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)')
        o.append("\t(embedded_fonts no)")
        o.append(")")
        return "\n".join(o) + "\n"

    def render_part(self, pt):
        u = uid(self.key, "sym", pt.ref)
        is_pwr = pt.ref.startswith("#")
        s = "\t(symbol (lib_id %s) (at %s %s %d)%s (unit 1) (exclude_from_sim no) (in_bom %s) (on_board %s) (dnp no) (uuid %s)\n" % (
            q(pt.lib_id), f(pt.x), f(pt.y), pt.rot, " (mirror y)" if pt.mirror else "",
            "no" if is_pwr else "yes", "no" if is_pwr else "yes", q(u))
        rx, ry = pt.ref_at or (pt.x + 2.54, pt.y - 1.27)
        vx, vy = pt.val_at or (pt.x + 2.54, pt.y + 1.27)
        rj = pt.ref_just if pt.ref_just is not None else ("left" if pt.ref_at is None else None)
        vj = pt.val_just if pt.val_just is not None else ("left" if pt.val_at is None else None)
        rj = rj or None
        vj = vj or None
        fa = 0
        if pt.rot in (90, 270) and not is_pwr:
            fa = 90
        if pt.rot == 90:
            sw = {"left": "right", "right": "left"}
            rj, vj = sw.get(rj, rj), sw.get(vj, vj)
        for k, v in pt.fields.items():
            if k == "Reference":
                s += "\t\t(property \"Reference\" %s (at %s %s %d) %s)\n" % (q(v), f(rx), f(ry), fa, eff(rj, hide=is_pwr))
            elif k == "Value":
                s += "\t\t(property \"Value\" %s (at %s %s %d) %s)\n" % (q(v), f(vx), f(vy), fa, eff(vj))
            else:
                show = k in pt.show_fields
                s += "\t\t(property %s %s (at %s %s 0) %s)\n" % (
                    q(k), q(v), f(vx), f(vy + 2.54), eff(vj, hide=not show))
        for n in pt.pin_data:
            s += "\t\t(pin %s (uuid %s))\n" % (q(n), q(uid(self.key, "pin", pt.ref, n)))
        s += "\t\t(instances (project %s (path %s (reference %s) (unit 1))))\n\t)" % (
            q(PROJECT), q(self.path), q(pt.ref))
        return s


def sheet_symbol(root, child, x, y, w, h, pins, page, title_extra=""):
    """pins: list of (name, side, ypos, type)."""
    su = uid("sheetsym", child.key)
    child.path = "/%s/%s" % (ROOT_UUID, su)
    s = "\t(sheet (at %s %s) (size %s %s) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced yes)\n" % (
        f(x), f(y), f(w), f(h))
    s += "\t\t(stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid %s)\n" % q(su)
    s += "\t\t(property \"Sheetname\" %s (at %s %s 0) %s)\n" % (q(child.key), f(x), f(y - 0.7116), eff("left bottom"))
    s += "\t\t(property \"Sheetfile\" %s (at %s %s 0) %s)\n" % (q(child.filename), f(x), f(y + h + 0.5884), eff("left top"))
    for name, side, py, typ in pins:
        if side == "right":
            s += "\t\t(pin %s %s (at %s %s 0) (uuid %s) %s)\n" % (q(name), typ, f(x + w), f(py), q(uid("sp", child.key, name)), eff("right"))
        else:
            s += "\t\t(pin %s %s (at %s %s 180) (uuid %s) %s)\n" % (q(name), typ, f(x), f(py), q(uid("sp", child.key, name)), eff("left"))
    s += "\t\t(instances (project %s (path %s (page %s))))\n\t)" % (q(PROJECT), q("/" + ROOT_UUID), q(page))
    root.sheets.append(s)
    if title_extra:
        root.text(title_extra, x + 1.27, y + 2.54, size=1.27)


# =============================================================================
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"
FP_C1206 = "Capacitor_SMD:C_1206_3216Metric"
FP_R0603 = "Resistor_SMD:R_0603_1608Metric"
FP_TP = "TestPoint:TestPoint_Pad_D1.5mm"
FP_XH2 = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"
FP_GH15 = "Connector_JST:JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical"
FP_HDR12 = "Connector_PinHeader_2.54mm:PinHeader_1x12_P2.54mm_Vertical"
FP_JP_OPEN = "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"
FP_JP_BRIDGED = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
FP_BME = "CubeSat_Sensors:Bosch_BME280_LGA-8_2.5x2.5mm_P0.65mm"
FP_BMI = "CubeSat_Sensors:Bosch_BMI088_LGA-16_3x4.5mm_P0.5mm"
FP_TMP = "CubeSat_Sensors:TI_DRV0006B_WSON-6_2x2mm_P0.65mm_NoEPLand"
C100N = "100nF 16V X7R 0603"


def cap(sh, ref, val, x, rail_y, spec, fp=None, note=None):
    """Vertical ceramic capacitor hanging below a horizontal wire at rail_y."""
    cy = rail_y + 6.35
    fp = fp or (FP_C1206 if spec.endswith("1206") else FP_C0603)
    c = sh.part("Device", "C", ref, val, x, cy, fp=fp,
                fields={"Spec": spec, "Datasheet": "", "Description": "Ceramic capacitor, X7R"})
    sh.wire((x, rail_y), c.p(1))
    sh.gnd(*c.p(2))
    if note:
        sh.text(note, x - 5.08, cy + 10.16, size=1.0)
    return c


def res(sh, ref, val, x, top_y, spec):
    """Vertical resistor whose pin 1 is wired up to top_y."""
    r = sh.part("Device", "R", ref, val, x, top_y + 6.35, fp=FP_R0603,
                fields={"Spec": spec, "Datasheet": "", "Description": "Thick-film chip resistor"})
    sh.wire((x, top_y), r.p(1))
    return r


def tp(sh, ref, net_desc, x, rail_y):
    y = rail_y - 5.08
    sh.wire((x, rail_y), (x, y))
    return sh.part("Connector", "TestPoint", ref, net_desc, x, y, fp=FP_TP,
                   ref_at=(x + 1.905, y - 4.445), val_at=(x + 1.905, y - 2.54),
                   ref_just="left", val_just="left",
                   fields={"Datasheet": "", "Spec": "1.5 mm round SMD test pad (no part to buy)"})


X_IN = 48.26   # x of the hierarchical input labels (leaves room for the label text inside the frame)


def rail_in(sh, rail, x_end, label_x=53.34):
    """+3V3_SENSOR hierarchical input on the left, rail wire along y=rail."""
    sh.hlabel("+3V3_SENSOR", X_IN, rail, 180, "input")
    sh.label("+3V3_SENSOR", label_x, rail)
    return (X_IN, rail)


def gnd_pins(sh, pins, ux, yg):
    """Join bottom ground pins with a short bus and one GND symbol."""
    xs = sorted(p[0] for p in pins)
    pts = [(xs[0], yg)] + [(x, yg) for x in xs[1:]]
    if ux not in xs:
        pts = sorted(pts + [(ux, yg)])
    sh.wire(*pts)
    for p in pins:
        sh.wire(p, (p[0], yg))
    sh.wire((ux, yg), (ux, yg + 2.54))
    sh.gnd(ux, yg + 2.54)


# =============================================================================
#  Sheet 01  POWER_INPUT
# =============================================================================
def build_power_input():
    sh = Sheet("POWER_INPUT", "01_POWER_INPUT.kicad_sch", "Multi-Sensor Board - 01 POWER_INPUT", page="2")
    y = 60.96
    sh.rect(20.32, 43.18, 66.04, 78.74, "3.3 V INPUT CONNECTOR")
    j1 = sh.part("Connector_Generic", "Conn_01x02", "J1", "PWR_3V3_IN", 38.1, y, mirror=True, fp=FP_XH2,
                 ref_at=(38.1, y - 3.81), val_at=(38.1, y + 6.35),
                 fields={"Datasheet": "https://www.jst-mfg.com/product/pdf/eng/eXH.pdf",
                         "Description": "3.3 V power input: pin 1 = +3V3_IN, pin 2 = GND",
                         "Manufacturer": "JST", "MPN": "B2B-XH-A (header) / XHP-2 (housing)",
                         "Spec": "2-pin, 2.50 mm pitch, 3 A / 250 V AC/DC"})
    assert j1.p(1) == (43.18, y) and j1.p(2) == (43.18, 63.5), (j1.p(1), j1.p(2))
    sh.text("J1 Pin 1: +3V3_IN\nJ1 Pin 2: GND\nMates with PDU J5\n(SENSOR_3V3, Project 03)", 22.86, 68.58, size=1.0)
    sh.wire(j1.p(2), (50.8, 63.5), (50.8, 71.12))
    sh.gnd(50.8, 71.12)
    xj = 60.96
    sh.wire(j1.p(1), (xj, y))
    sh.label("+3V3_IN", 45.72, y)
    sh.rect(68.58, 43.18, 101.6, 99.06, "INPUT PROTECTION")
    q1 = sh.part("Transistor_FET", "DMG2301L", "Q1", "DMG2301L", 83.82, y + 2.54, rot=90,
                 ref_at=(83.82, y - 6.35), val_at=(83.82, y - 3.81), ref_just="", val_just="",
                 fields={"Manufacturer": "Diodes Inc.", "MPN": "DMG2301L-7",
                         "Spec": "P-ch MOSFET -20 V, VGS +/-8 V, RDS(on) 150 mOhm max @ -2.5 V, SOT-23"})
    assert q1.p(3) == (78.74, y) and q1.p(2) == (88.9, y) and q1.p(1) == (83.82, round(y + 7.62, 4)), (
        q1.p(1), q1.p(2), q1.p(3))
    sh.wire((xj, y), q1.p(3))
    r1 = res(sh, "R1", "10k", 83.82, q1.p(1)[1], "10 kOhm 1% 0.1 W 0603")
    sh.gnd(*r1.p(2))
    sh.text("Q1: reverse-polarity\nprotection (P-FET)", 71.12, 91.44, size=1.0)
    sh.rect(20.32, 81.28, 66.04, 99.06, "OBC POWER OPTION")
    yj = 91.44
    sh.hlabel("+3V3_OBC", 33.02, yj, 180, "input")
    jp = sh.part("Jumper", "SolderJumper_2_Open", "JP1", "OPEN", 46.99, yj, fp=FP_JP_OPEN,
                 ref_at=(46.99, yj - 3.81), val_at=(46.99, yj + 2.54), ref_just="", val_just="",
                 fields={"Spec": "2-pad solder jumper, default OPEN (no part to buy)"})
    assert jp.p(1) == (43.18, yj) and jp.p(2) == (50.8, yj), (jp.p(1), jp.p(2))
    sh.wire((33.02, yj), jp.p(1))
    sh.wire(jp.p(2), (xj, yj), (xj, y))
    sh.rect(104.14, 43.18, 200.66, 99.06, "+3V3_SENSOR RAIL: BULK + DECOUPLING + TEST POINTS")
    sh.wire(q1.p(2), (111.76, y), (132.08, y), (152.4, y), (165.1, y), (195.58, y))
    cap(sh, "C1", "10uF", 111.76, y, "10uF 10V X7R 1206", note="C1 bulk\n10uF 1206")
    cap(sh, "C2", "100nF", 132.08, y, C100N, note="C2 HF bypass\n100nF 0603")
    tp(sh, "TP1", "+3V3_SENSOR", 152.4, y)
    sh.pwr_flag(165.1, y)
    sh.label("+3V3_SENSOR", 170.18, y)
    sh.hlabel("+3V3_SENSOR", 195.58, y, 0, "output")
    sh.pwr_flag(177.8, 86.36)
    sh.wire((177.8, 86.36), (177.8, 88.9))
    sh.gnd(177.8, 88.9)
    tp(sh, "TP2", "GND", 190.5, 88.9)
    sh.gnd(190.5, 88.9)
    sh.text("PWR_FLAG on GND and +3V3_SENSOR: both are\nsupplied from off-board through passive parts\n(connector, Q1), which ERC cannot see.", 144.78, 68.58, size=1.0)
    sh.text(
        "DESIGN NOTES - POWER_INPUT\n"
        "1. J1 (JST XH 2-pin, 2.50 mm) is the normal input: regulated 3.3 V from the CubeSat PDU (Project 03, J5 SENSOR_3V3).\n"
        "2. JP1 (solder jumper, default OPEN) lets the OBC connector power the board instead (J2 pin 1, +3V3_OBC).\n"
        "   Close JP1 ONLY if J1 is not used. Never feed J1 and J2 pin 1 at the same time (two supplies in parallel).\n"
        "3. Q1 DMG2301L P-MOSFET reverse-polarity protection: drain = input, source = output, gate to GND via R1.\n"
        "   Correct polarity: body diode conducts, then VGS ~ -3.3 V turns Q1 on (RDS(on) <= 150 mOhm @ -2.5 V).\n"
        "   Load ~6 mA typ / ~11 mA worst case -> drop < 2 mV. Reversed input: VGS >= 0, Q1 stays off. VGS(max) = +/-8 V.\n"
        "4. Over-voltage is NOT clamped on this board. Absolute maximum supply: BMI088 4.0 V, BME280 4.25 V, TMP117 6 V.\n"
        "   The 3.3 V source must be regulated. A TVS that clamps below 4 V does not exist with low leakage: see limitations.\n"
        "5. C1 10 uF bulk + C2 100 nF at the input. Every sensor has its own 100 nF at its supply pins (sheets 02-04).",
        20.32, 106.68, size=1.27)
    return sh


# =============================================================================
#  Sheet 02  ENVIRONMENTAL_SENSOR  (BME280, I2C)
# =============================================================================
def build_env():
    sh = Sheet("ENVIRONMENTAL_SENSOR", "02_ENVIRONMENTAL_SENSOR.kicad_sch",
               "Multi-Sensor Board - 02 ENVIRONMENTAL_SENSOR", page="3")
    ux, uy = 165.1, 101.6
    u = sh.part("CubeSat_Sensors", "BME280", "U1", "BME280", ux, uy, fp=FP_BME,
                ref_at=(ux - 10.16, uy - 13.97), val_at=(ux + 3.81, uy - 13.97), ref_just="left", val_just="left",
                fields={"Manufacturer": "Bosch Sensortec", "MPN": "BME280",
                        "Spec": "T/P/RH sensor, 300-1100 hPa, VDD 1.71-3.6 V, I2C addr 0x76 (SDO=GND), LGA-8 2.5x2.5 mm"})
    P = {n: u.p(n) for n in u.pin_data}
    assert P["8"] == (152.4, 93.98) and P["6"] == (152.4, 96.52) and P["2"] == (152.4, 101.6) and P["5"] == (152.4, 106.68), P
    assert P["4"] == (177.8, 99.06) and P["3"] == (177.8, 104.14) and P["1"] == (162.56, 114.3) and P["7"] == (167.64, 114.3), P
    rail = 63.5
    xjp, xio, xv = 121.92, 139.7, 144.78
    rail_in(sh, rail, xv)
    sh.wire((X_IN, rail), (93.98, rail), (109.22, rail), (xjp, rail), (xio, rail), (xv, rail))
    cap(sh, "C3", "100nF", 93.98, rail, C100N, note="C3: VDD\npin 8")
    cap(sh, "C4", "100nF", 109.22, rail, C100N, note="C4: VDDIO\npin 6")
    sh.wire((xv, rail), (xv, P["8"][1]), P["8"])
    sh.wire((xio, rail), (xio, P["6"][1]), P["6"])
    # CSB tied to VDDIO through a normally-BRIDGED solder jumper -> I2C mode (datasheet 6.1, 7.2)
    jp = sh.part("Jumper", "SolderJumper_2_Bridged", "JP2", "BRIDGED", 125.73, P["2"][1], fp=FP_JP_BRIDGED,
                 ref_at=(125.73, P["2"][1] - 3.81), val_at=(125.73, P["2"][1] + 2.54), ref_just="", val_just="",
                 fields={"Spec": "2-pad solder jumper, default BRIDGED (copper link, no part to buy)"})
    assert jp.p(1) == (xjp, 101.6) and jp.p(2) == (129.54, 101.6), (jp.p(1), jp.p(2))
    sh.wire((xjp, rail), jp.p(1))
    sh.wire(jp.p(2), P["2"])
    sh.label("BME280_CS", 132.08, P["2"][1])
    # SDO -> GND: I2C address 0x76
    sh.wire(P["5"], (147.32, P["5"][1]), (147.32, 111.76))
    sh.gnd(147.32, 111.76)
    gnd_pins(sh, [P["1"], P["7"]], ux, 119.38)
    # I2C outputs
    xh = 213.36
    sh.wire(P["4"], (xh, P["4"][1]))
    sh.hlabel("ENV_SCL", xh, P["4"][1], 0, "input")
    ysda = 111.76
    sh.wire(P["3"], (185.42, P["3"][1]), (185.42, ysda), (xh, ysda))
    sh.hlabel("ENV_SDA", xh, ysda, 0, "bidirectional")
    sh.label("ENV_SCL", 200.66, P["4"][1])
    sh.label("ENV_SDA", 200.66, ysda)
    tp(sh, "TP3", "ENV_SCL", 190.5, P["4"][1])
    tp(sh, "TP4", "ENV_SDA", 195.58, ysda)
    sh.text("JP2 bridged: CSB = VDDIO\n-> I2C interface selected", 113.03, 106.68, size=1.0)
    sh.text("SDO = GND\n-> I2C address 0x76", 121.92, 114.3, size=1.0)
    sh.rect(91.44, 50.8, 243.84, 129.54, "BME280 ENVIRONMENTAL SENSOR (T / P / RH, I2C, 3.3 V)")
    sh.text(
        "DESIGN NOTES - ENVIRONMENTAL_SENSOR   (pins verified against Bosch BME280 datasheet Rev 1.23, Table 35 p.38, Fig. 17 p.39)\n"
        "Pin | Name  | I2C connection on this board                 Pin | Name  | I2C connection on this board\n"
        " 8  | VDD   | +3V3_SENSOR, C3 100 nF                         1  | GND   | GND\n"
        " 6  | VDDIO | +3V3_SENSOR, C4 100 nF                         7  | GND   | GND\n"
        " 2  | CSB   | BME280_CS = VDDIO via JP2 (bridged) -> I2C     4  | SCK   | ENV_SCL (I2C clock)\n"
        " 5  | SDO   | GND -> 7-bit address 1110110b = 0x76            3  | SDI   | ENV_SDA (I2C data, open drain)\n"
        "Bosch 7.2: 'A direct connection between CSB and VDDIO is required'. JP2 is a bridged copper link = direct connection.\n"
        "Cutting JP2 and driving BME280_CS from the OBC would switch the part to SPI (it then also needs SDO routed): not used in v1.\n"
        "SDO must not float (address undefined, datasheet 6.2). No SPI pins are left floating: CSB tied high, SDO tied low.\n"
        "Pressure range 300-1100 hPa: for a pressurised/enclosed compartment or ground test only. It cannot measure vacuum.\n"
        "I2C pull-ups (shared with TMP117) are on sheet 05. Keep the lid vent hole open (no conformal coat over it).",
        20.32, 137.16, size=1.27)
    return sh


# =============================================================================
#  Sheet 03  INERTIAL_SENSOR  (BMI088, 4-wire SPI)
# =============================================================================
def build_imu():
    sh = Sheet("INERTIAL_SENSOR", "03_INERTIAL_SENSOR.kicad_sch",
               "Multi-Sensor Board - 03 INERTIAL_SENSOR", paper="A3", page="4")
    ux, uy = 152.4, 101.6
    u = sh.part("CubeSat_Sensors", "BMI088", "U2", "BMI088", ux, uy, fp=FP_BMI,
                ref_at=(ux - 12.7, uy - 19.05), val_at=(ux + 2.54, uy - 19.05), ref_just="left", val_just="left",
                fields={"Manufacturer": "Bosch Sensortec", "MPN": "BMI088",
                        "Spec": "6-axis IMU, accel +/-24 g, gyro +/-2000 dps, VDD 2.4-3.6 V, SPI (PS=GND), LGA-16 3x4.5 mm"})
    P = {n: u.p(n) for n in u.pin_data}
    assert P["3"] == (137.16, 88.9) and P["11"] == (137.16, 91.44) and P["7"] == (137.16, 99.06) and P["2"] == (137.16, 104.14), P
    assert P["8"] == (167.64, 88.9) and P["13"] == (167.64, 114.3) and P["4"] == (149.86, 119.38) and P["6"] == (154.94, 119.38), P
    rail = 63.5
    xio, xv = 121.92, 129.54
    rail_in(sh, rail, xv)
    sh.wire((X_IN, rail), (93.98, rail), (109.22, rail), (xio, rail), (xv, rail))
    cap(sh, "C5", "100nF", 93.98, rail, C100N, note="C5: VDD\npin 3")
    cap(sh, "C6", "100nF", 109.22, rail, C100N, note="C6: VDDIO\npin 11")
    sh.wire((xv, rail), (xv, P["3"][1]), P["3"])
    sh.wire((xio, rail), (xio, P["11"][1]), P["11"])
    # PS = GND (SPI) and NC (pin 2) = GND, datasheet Table 14 / Fig. 8
    xg = 132.08
    sh.wire(P["7"], (xg, P["7"][1]), (xg, P["2"][1]), (xg, 109.22))
    sh.wire(P["2"], (xg, P["2"][1]))
    sh.gnd(xg, 109.22)
    sh.text("PS = GND -> SPI\nNC (pin 2) = GND\n(Bosch Table 14)", 109.22, 101.6, size=1.0)
    gnd_pins(sh, [P["4"], P["6"]], ux, 124.46)
    # SPI + interrupt fan-out to rows 7.62 mm apart
    xh = 254.0
    rows = [  # (pin, net, fan-out x, row y, label shape)
        ("8", "IMU_SCK", 175.26, 63.5, "input"),
        ("9", "IMU_MOSI", 180.34, 73.66, "input"),
        ("15", "IMU_MISO", 185.42, 83.82, "output"),
        ("14", "IMU_CS_ACC", None, 99.06, "input"),
        ("5", "IMU_CS_GYRO", 185.42, 114.3, "input"),
        ("16", "IMU_INT1", 180.34, 124.46, "output"),
        ("12", "IMU_INT2", 175.26, 134.62, "output"),
    ]
    tpn = 5
    for i, (pin, net, fx, ry, shape) in enumerate(rows):
        px, py = P[pin]
        if fx is None:
            sh.wire((px, py), (xh, py))
        else:
            sh.wire((px, py), (fx, py), (fx, ry), (xh, ry))
        sh.hlabel(net, xh, ry, 0, shape)
        sh.label(net, 236.22, ry)
        tp(sh, "TP%d" % tpn, net, 195.58 + 5.08 * i, ry)   # staggered so the stubs do not line up
        tpn += 1
    # SDO2 joins SDO1 -> shared MISO (datasheet Fig. 8)
    sh.wire(P["10"], (172.72, P["10"][1]), (172.72, P["15"][1]))
    # unused interrupt pins INT2 (accel #2) and INT4 (gyro #2): DNC per datasheet
    sh.nc(*P["1"])
    sh.nc(*P["13"])
    sh.text("INT2 (pin 1) and INT4 (pin 13) not used:\nleft open - Bosch Table 14 '*If INT are\nnot used, do not connect them (DNC)!'", 170.18, 140.97, size=1.0)
    sh.text("SDO1 + SDO2 -> IMU_MISO\n(tri-state when CSB high)", 170.18, 86.36, size=1.0)
    sh.rect(88.9, 48.26, 284.48, 152.4, "BMI088 6-AXIS IMU (accelerometer + gyroscope, 4-wire SPI, 3.3 V)")
    sh.text(
        "DESIGN NOTES - INERTIAL_SENSOR   (all pins verified against Bosch BMI088 datasheet Rev 1.9, Table 14 p.52, Fig. 8 SPI connection p.53)\n"
        "Pin | Name    | Connection                          Pin | Name    | Connection\n"
        " 3  | VDD     | +3V3_SENSOR, C5 100 nF               11 | VDDIO   | +3V3_SENSOR, C6 100 nF\n"
        " 4  | GNDA    | GND                                   6  | GNDIO   | GND\n"
        " 7  | PS      | GND -> SPI protocol selected          2  | NC      | GND (datasheet: connect to GND)\n"
        " 8  | SCK     | IMU_SCK  (shared clock)               9  | SDI     | IMU_MOSI (shared data in)\n"
        " 15 | SDO1    | IMU_MISO (accel data out)             10 | SDO2    | IMU_MISO (gyro data out, tri-state)\n"
        " 14 | CSB1    | IMU_CS_ACC  (accel chip select, low)  5  | CSB2    | IMU_CS_GYRO (gyro chip select, low)\n"
        " 16 | INT1    | IMU_INT1 (accel interrupt 1)          12 | INT3    | IMU_INT2 (gyro interrupt 1)\n"
        " 1  | INT2    | not connected (DNC)                   13 | INT4    | not connected (DNC)\n"
        "The accelerometer and the gyroscope are two separate SPI slaves inside one package; they share SCK/MOSI/MISO and have their own CS.\n"
        "Accelerometer starts in I2C mode: after power-up the OBC must give one rising edge on IMU_CS_ACC (e.g. dummy read of ACC_CHIP_ID).\n"
        "Accelerometer reads return one dummy byte first. Accelerometer is in suspend after POR: write 0x04 to ACC_PWR_CTRL (datasheet ch. 3).\n"
        "CS pull-ups (10k) and INT pull-downs (100k) are on sheet 05. SPI mode 0 or 3, max 10 MHz.",
        20.32, 160.02, size=1.27)
    return sh


# =============================================================================
#  Sheet 04  TEMPERATURE_SENSOR  (TMP117, I2C)
# =============================================================================
def build_temp():
    sh = Sheet("TEMPERATURE_SENSOR", "04_TEMPERATURE_SENSOR.kicad_sch",
               "Multi-Sensor Board - 04 TEMPERATURE_SENSOR", page="5")
    ux, uy = 165.1, 101.6
    u = sh.part("CubeSat_Sensors", "TMP117", "U3", "TMP117AIDRVR", ux, uy, fp=FP_TMP,
                ref_at=(ux - 7.62, uy - 11.43), val_at=(ux + 1.27, uy - 11.43), ref_just="left", val_just="left",
                fields={"Manufacturer": "Texas Instruments", "MPN": "TMP117AIDRVR",
                        "Spec": "+/-0.1 C (-20..50 C), 16 bit, V+ 1.7-5.5 V, I2C addr 0x48 (ADD0=GND), WSON-6 2x2 mm"})
    P = {n: u.p(n) for n in u.pin_data}
    assert P["5"] == (154.94, 96.52) and P["4"] == (154.94, 106.68) and P["2"] == (165.1, 111.76), P
    assert P["1"] == (175.26, 99.06) and P["6"] == (175.26, 101.6) and P["3"] == (175.26, 104.14), P
    rail = 63.5
    xv = 144.78
    rail_in(sh, rail, xv)
    sh.wire((X_IN, rail), (114.3, rail), (xv, rail))
    cap(sh, "C7", "100nF", 114.3, rail, C100N, note="C7: V+\npin 5")
    sh.wire((xv, rail), (xv, P["5"][1]), P["5"])
    sh.wire(P["4"], (149.86, P["4"][1]), (149.86, 111.76))
    sh.gnd(149.86, 111.76)
    sh.wire(P["2"], (165.1, 114.3))
    sh.gnd(165.1, 114.3)
    sh.text("ADD0 = GND\n-> I2C address 0x48", 134.62, 109.22, size=1.0)
    xh = 220.98
    sh.wire(P["1"], (180.34, P["1"][1]), (180.34, 86.36), (xh, 86.36))
    sh.hlabel("TEMP_SCL", xh, 86.36, 0, "input")
    sh.wire(P["6"], (xh, P["6"][1]))
    sh.hlabel("TEMP_SDA", xh, P["6"][1], 0, "bidirectional")
    sh.wire(P["3"], (180.34, P["3"][1]), (180.34, 116.84), (xh, 116.84))
    sh.hlabel("TEMP_ALERT", xh, 116.84, 0, "output")
    for net, yy in (("TEMP_SCL", 86.36), ("TEMP_SDA", P["6"][1]), ("TEMP_ALERT", 116.84)):
        sh.label(net, 205.74, yy)
    tp(sh, "TP12", "TEMP_ALERT", 193.04, 116.84)
    sh.text("ALERT: open drain, active LOW\n(default), pull-up on sheet 05", 182.88, 120.65, size=1.0)
    sh.rect(91.44, 50.8, 248.92, 132.08, "TMP117 PRECISION TEMPERATURE SENSOR (I2C, 3.3 V)")
    sh.text(
        "DESIGN NOTES - TEMPERATURE_SENSOR   (pins verified against TI TMP117 datasheet SNOSD82D, Table 5-1 p.4, DRV package)\n"
        "Pin | Name  | Connection on this board          Pin | Name  | Connection on this board\n"
        " 5  | V+    | +3V3_SENSOR, C7 100 nF              1  | SCL   | TEMP_SCL (shared I2C clock)\n"
        " 2  | GND   | GND                                 6  | SDA   | TEMP_SDA (shared I2C data)\n"
        " 4  | ADD0  | GND -> address 1001000b = 0x48      3  | ALERT | TEMP_ALERT (open drain, 10k pull-up)\n"
        " EP | thermal pad: NOT soldered (no land), TI 10.1: unsoldered pad gives the best accuracy\n"
        "BME280 = 0x76 and TMP117 = 0x48 -> no address conflict, so both share one I2C bus (joined on the ROOT sheet).\n"
        "TI 8.2: 0.1 uF bypass as close as possible to V+. Accuracy +/-0.1 C from -20 to 50 C, +/-0.15 C from -40 to 70 C.\n"
        "Self-heating: keep conversion duty cycle low (1 Hz, 8 averages = 16 uA typ). Thermal-isolation layout notes in the documentation.",
        20.32, 139.7, size=1.27)
    return sh


# =============================================================================
#  Sheet 05  COMMUNICATION_INTERFACE
# =============================================================================
COMM_NETS = [  # (net, hier-label shape)
    ("I2C_SCL", "bidirectional"), ("I2C_SDA", "bidirectional"), ("TEMP_ALERT", "bidirectional"),
    ("IMU_SCK", "bidirectional"), ("IMU_MOSI", "bidirectional"), ("IMU_MISO", "bidirectional"),
    ("IMU_CS_ACC", "bidirectional"), ("IMU_CS_GYRO", "bidirectional"),
    ("IMU_INT1", "bidirectional"), ("IMU_INT2", "bidirectional"),
]


def build_comm():
    sh = Sheet("COMMUNICATION_INTERFACE", "05_COMMUNICATION_INTERFACE.kicad_sch",
               "Multi-Sensor Board - 05 COMMUNICATION_INTERFACE", paper="A3", page="6")
    # bus entry column
    y0 = 63.5
    # each sheet pin: hierarchical label -> short wire -> local label at the wire end (the local
    # labels then connect by name to the pull-ups and to J3 on this sheet)
    sh.hlabel("+3V3_SENSOR", X_IN, 50.8, 180, "input")
    sh.wire((X_IN, 50.8), (55.88, 50.8))
    sh.label("+3V3_SENSOR", 55.88, 50.8)
    for i, (net, shape) in enumerate(COMM_NETS):
        y = y0 + 7.62 * i
        sh.hlabel(net, X_IN, y, 180, shape)
        sh.wire((X_IN, y), (55.88, y))
        sh.label(net, 55.88, y)
    sh.rect(22.86, 40.64, 71.12, 139.7, "SHEET PINS")
    # pull-up block
    rail = 63.5
    pu = [("R2", "2.2k", "I2C_SCL", "2.2 kOhm 1% 0.1 W 0603 (I2C SCL pull-up)"),
          ("R3", "2.2k", "I2C_SDA", "2.2 kOhm 1% 0.1 W 0603 (I2C SDA pull-up)"),
          ("R4", "10k", "TEMP_ALERT", "10 kOhm 1% 0.1 W 0603 (open-drain ALERT pull-up)"),
          ("R5", "10k", "IMU_CS_ACC", "10 kOhm 1% 0.1 W 0603 (CS idle-high pull-up)"),
          ("R6", "10k", "IMU_CS_GYRO", "10 kOhm 1% 0.1 W 0603 (CS idle-high pull-up)")]
    xs = [83.82 + 15.24 * i for i in range(len(pu))]
    sh.wire((78.74, rail), *[(x, rail) for x in xs])
    sh.label("+3V3_SENSOR", 78.74, rail)
    for (ref, val, net, spec), x in zip(pu, xs):
        r = res(sh, ref, val, x, rail, spec)
        sh.wire(r.p(2), (x, 81.28))
        sh.label(net, x, 81.28, 270)
    sh.rect(73.66, 53.34, 154.94, 106.68, "PULL-UPS TO +3V3_SENSOR")
    # pull-down block
    pdn = [("R7", "100k", "IMU_INT1"), ("R8", "100k", "IMU_INT2")]
    for i, (ref, val, net) in enumerate(pdn):
        x = 172.72 + 15.24 * i
        r = res(sh, ref, val, x, 71.12, "100 kOhm 1% 0.1 W 0603 (INT pull-down, defined level before INT is configured)")
        sh.wire((x, 71.12), (x, 68.58))
        sh.label(net, x, 68.58, 90)
        sh.gnd(*r.p(2))
    sh.rect(165.1, 53.34, 200.66, 106.68, "INT PULL-DOWNS")
    # J3 debug / logic-analyser header
    jx, jy = 254.0, 88.9
    j3 = sh.part("Connector_Generic", "Conn_01x12", "J3", "DEBUG_BUS", jx, jy, fp=FP_HDR12,
                 ref_at=(jx - 2.54, jy - 17.78), val_at=(jx - 2.54, jy - 15.24), ref_just="", val_just="",
                 fields={"Datasheet": "", "Description": "Debug / logic-analyser header, 1x12, 2.54 mm",
                         "Spec": "1x12 pin header 2.54 mm, optional (DNP for flight)"})
    J = {n: j3.p(n) for n in j3.pin_data}
    assert J["1"] == (248.92, 76.2) and J["12"] == (248.92, 104.14), (J["1"], J["12"])
    jmap = ["+3V3_SENSOR", "GND", "I2C_SCL", "I2C_SDA", "TEMP_ALERT", "IMU_SCK", "IMU_MOSI", "IMU_MISO",
            "IMU_CS_ACC", "IMU_CS_GYRO", "IMU_INT1", "IMU_INT2"]
    for n, net in enumerate(jmap, 1):
        px, py = J[str(n)]
        if net == "GND":
            sh.wire((px, py), (241.3, py))
            sh.gnd(241.3, py, rot=270)
        else:
            sh.wire((px, py), (233.68, py))
            sh.label(net, 233.68, py, 180)
    sh.text("J3 DEBUG HEADER (optional)\n1 +3V3_SENSOR (reference only)\n2 GND\n3 I2C_SCL   4 I2C_SDA\n"
            "5 TEMP_ALERT\n6 IMU_SCK   7 IMU_MOSI\n8 IMU_MISO\n9 IMU_CS_ACC  10 IMU_CS_GYRO\n11 IMU_INT1  12 IMU_INT2",
            259.08, 76.2, size=1.0)
    sh.rect(208.28, 53.34, 312.42, 121.92, "DEBUG / TEST ACCESS")
    sh.text(
        "DESIGN NOTES - COMMUNICATION_INTERFACE\n"
        "I2C BUS (BME280 0x76 + TMP117 0x48, fast mode 400 kHz): ENV_SCL/TEMP_SCL and ENV_SDA/TEMP_SDA are joined into I2C_SCL / I2C_SDA on the ROOT sheet.\n"
        "  One pull-up pair for the whole bus (R2, R3 = 2.2k). Rmin = (3.3 V - 0.4 V) / 3 mA = 967 Ohm.  Rmax = tr / (0.8473 x Cb) = 300 ns / (0.8473 x 100 pF) = 3.54 kOhm.\n"
        "  2.2k: tr = 0.8473 x 2.2k x 100 pF = 186 ns < 300 ns; sink current 3.3 V / 2.2k = 1.5 mA < 3 mA.  Bosch suggests 4.7k (fine below ~75 pF), TI 5k.\n"
        "  If the OBC also has pull-ups, the parallel value must stay >= 967 Ohm. Cb = 100 pF is an estimate (2 sensors + PCB + < 20 cm harness): measure tr.\n"
        "TEMP_ALERT: TMP117 ALERT is open drain (active low by default) -> R4 10k pull-up. 330 uA only while ALERT is asserted.\n"
        "SPI BUS (BMI088, separate from I2C): IMU_SCK / IMU_MOSI / IMU_MISO shared by accel and gyro, one CS each.\n"
        "  R5, R6 10k keep both chip selects HIGH (deselected) while the OBC is booting or unplugged, so MISO stays tri-state.\n"
        "  BMI088 CSB pins also have internal 100k pull-ups (Table 11); the 10k makes the idle level stiff against noise on the harness.\n"
        "IMU_INT1 / IMU_INT2: push-pull outputs once configured, undefined before -> R7, R8 100k pull-downs give a defined LOW. Configure them\n"
        "  active HIGH, push-pull (INT1_IO_CONF / INT3_INT4_IO_CONF). 33 uA per line while high.\n"
        "J3 is a test/debug header (logic analyser, bench MCU). Do not power the board through J3 pin 1.",
        20.32, 160.02, size=1.27)
    return sh


# =============================================================================
#  Sheet 06  OBC_INTERFACE
# =============================================================================
OBC_PINS = ["+3V3_OBC", "GND", "I2C_SCL", "I2C_SDA", "GND", "IMU_SCK", "IMU_MOSI", "IMU_MISO", "GND",
            "IMU_CS_ACC", "IMU_CS_GYRO", "IMU_INT1", "IMU_INT2", "TEMP_ALERT", "GND"]


def build_obc():
    sh = Sheet("OBC_INTERFACE", "06_OBC_INTERFACE.kicad_sch", "Multi-Sensor Board - 06 OBC_INTERFACE", page="7")
    jx, jy = 182.88, 101.6
    j2 = sh.part("Connector_Generic_MountingPin", "Conn_01x15_MountingPin", "J2", "OBC_IF", jx, jy, fp=FP_GH15,
                 ref_at=(jx, jy - 22.86), val_at=(jx, jy - 20.32), ref_just="", val_just="",
                 fields={"Datasheet": "https://www.jst-mfg.com/product/pdf/eng/eGH.pdf",
                         "Description": "OBC interface, 15-pin JST GH: 3V3, GND x4, I2C, SPI, 2x CS, 2x INT, TEMP_ALERT",
                         "Manufacturer": "JST", "MPN": "BM15B-GHS-TBT (header) / GHR-15V-S (housing)",
                         "Spec": "15-pin GH, 1.25 mm pitch, locking, 1 A / 50 V, -40..+105 C"})
    P = {n: j2.p(n) for n in j2.pin_data}
    assert P["1"] == (177.8, 83.82) and P["15"] == (177.8, 119.38), (P["1"], P["15"])
    xl, xg = 152.4, 167.64
    shapes = {"+3V3_OBC": "output"}
    for n, net in enumerate(OBC_PINS, 1):
        p = P[str(n)]
        if net == "GND":
            sh.wire(p, (xg, p[1]))
            sh.gnd(xg, p[1], rot=270)
        else:
            sh.wire(p, (xl, p[1]))
            sh.hlabel(net, xl, p[1], 180, shapes.get(net, "bidirectional"))
    sh.nc(*P["MP"])
    sh.text("J2 OBC CONNECTOR - JST GH 15-pin, 1.25 mm\n"
            "Pin 1   +3V3_OBC  (only used if JP1 closed)\n"
            "Pin 2   GND\n"
            "Pin 3   I2C_SCL\n"
            "Pin 4   I2C_SDA\n"
            "Pin 5   GND\n"
            "Pin 6   IMU_SCK\n"
            "Pin 7   IMU_MOSI  (OBC -> IMU)\n"
            "Pin 8   IMU_MISO  (IMU -> OBC)\n"
            "Pin 9   GND\n"
            "Pin 10  IMU_CS_ACC  (active low)\n"
            "Pin 11  IMU_CS_GYRO (active low)\n"
            "Pin 12  IMU_INT1  (accel)\n"
            "Pin 13  IMU_INT2  (gyro)\n"
            "Pin 14  TEMP_ALERT (open drain, active low)\n"
            "Pin 15  GND\n"
            "MP      mechanical solder tabs, no net", 195.58, 78.74, size=1.0)
    sh.rect(124.46, 66.04, 261.62, 132.08, "OBC CONNECTOR")
    sh.text(
        "DESIGN NOTES - OBC_INTERFACE\n"
        "1. J2 JST GH BM15B-GHS-TBT (vertical, SMT, 15 circuits, 1.25 mm pitch) with locking housing GHR-15V-S.\n"
        "   Positive lock survives launch vibration better than friction headers. Rated 1 A / 50 V, -40..+105 C (JST GH datasheet).\n"
        "2. Four GND pins (2, 5, 9, 15) spread along the connector give every signal group a nearby return:\n"
        "   pin 2 for I2C, pin 5 and 9 around the SPI clock/data, pin 15 for the chip selects and interrupts.\n"
        "3. Pin 1 +3V3_OBC is NOT connected to the sensor rail unless JP1 (sheet 01) is closed. Default: power comes from J1.\n"
        "4. All logic levels are 3.3 V CMOS. The OBC must not drive any line high while the board is unpowered\n"
        "   (Bosch: interface pins must stay near GND when VDDIO is off). Keep the harness short (< 20 cm) for 400 kHz I2C / 10 MHz SPI.\n"
        "5. No ESD array in v1.0 (internal harness inside the spacecraft). Check pin 1 orientation before the first power-up.",
        20.32, 139.7, size=1.27)
    return sh


# =============================================================================
#  ROOT
# =============================================================================
def build_root(subs):
    root = Sheet("root", PROJECT + ".kicad_sch",
                 "Multi-Sensor Board - 00 ROOT (architecture)", paper="A3", page="1")
    pi, env, imu, tmp, cm, ob = subs

    def stubs(x, pins, side, rename=None):
        """Short wire + local label at each sheet pin. rename maps a pin name to the root net name."""
        for name, py in pins:
            net = (rename or {}).get(name, name)
            if side == "right":
                root.wire((x, py), (x + 12.7, py))
                root.label(net, x + 12.7, py)
            else:
                root.wire((x - 12.7, py), (x, py))
                root.label(net, x - 12.7, py, 180)

    w = 55.88
    # POWER_INPUT
    x, y = 25.4, 66.04
    sheet_symbol(root, pi, x, y, w, 20.32, [("+3V3_SENSOR", "right", 71.12, "output"),
                                            ("+3V3_OBC", "right", 81.28, "input")], "2")
    stubs(x + w, [("+3V3_SENSOR", 71.12), ("+3V3_OBC", 81.28)], "right")
    root.text("J1 3.3 V in (JST XH), Q1 reverse-\npolarity P-FET, JP1 OBC power\noption, C1/C2, TP1/TP2", x, y + 24.13, size=1.27)
    # sensors
    x = 132.08
    env_pins = [("+3V3_SENSOR", 55.88), ("ENV_SCL", 60.96), ("ENV_SDA", 66.04)]
    sheet_symbol(root, env, x, 50.8, w, 20.32,
                 [("+3V3_SENSOR", "left", 55.88, "input"), ("ENV_SCL", "right", 60.96, "input"),
                  ("ENV_SDA", "right", 66.04, "bidirectional")], "3")
    stubs(x, env_pins[:1], "left")
    stubs(x + w, env_pins[1:], "right", {"ENV_SCL": "I2C_SCL", "ENV_SDA": "I2C_SDA"})
    root.text("U1 BME280 T/P/RH, I2C 0x76\nCSB=VDDIO (JP2), SDO=GND", x, 50.8 + 24.13, size=1.27)
    imu_sig = ["IMU_SCK", "IMU_MOSI", "IMU_MISO", "IMU_CS_ACC", "IMU_CS_GYRO", "IMU_INT1", "IMU_INT2"]
    iy = 96.52
    ipins = [("+3V3_SENSOR", "left", iy + 5.08, "input")] + [
        (n, "right", iy + 5.08 + 5.08 * k, "input" if "INT" not in n and n != "IMU_MISO" else "output")
        for k, n in enumerate(imu_sig)]
    sheet_symbol(root, imu, x, iy, w, 40.64, ipins, "4")
    stubs(x, [("+3V3_SENSOR", iy + 5.08)], "left")
    stubs(x + w, [(n, py) for n, s, py, t in ipins[1:]], "right")
    root.text("U2 BMI088 accel + gyro, 4-wire SPI\nPS=GND, separate CS for accel / gyro", x, iy + 44.45, size=1.27)
    ty = 160.02
    sheet_symbol(root, tmp, x, ty, w, 25.4,
                 [("+3V3_SENSOR", "left", ty + 5.08, "input"), ("TEMP_SCL", "right", ty + 5.08, "input"),
                  ("TEMP_SDA", "right", ty + 10.16, "bidirectional"), ("TEMP_ALERT", "right", ty + 15.24, "output")], "5")
    stubs(x, [("+3V3_SENSOR", ty + 5.08)], "left")
    stubs(x + w, [("TEMP_SCL", ty + 5.08), ("TEMP_SDA", ty + 10.16), ("TEMP_ALERT", ty + 15.24)], "right",
          {"TEMP_SCL": "I2C_SCL", "TEMP_SDA": "I2C_SDA"})
    root.text("U3 TMP117 +/-0.1 C, I2C 0x48\nADD0=GND, ALERT open drain", x, ty + 29.21, size=1.27)
    # COMMUNICATION_INTERFACE and OBC_INTERFACE (pins on the left)
    nets = ["+3V3_SENSOR"] + [n for n, s in COMM_NETS]
    cx, cy = 256.54, 50.8
    cpins = [(n, "left", cy + 5.08 + 5.08 * k, "input" if n == "+3V3_SENSOR" else "bidirectional")
             for k, n in enumerate(nets)]
    sheet_symbol(root, cm, cx, cy, w, 60.96, cpins, "6")
    stubs(cx, [(n, py) for n, s, py, t in cpins], "left")
    root.text("R2/R3 2.2k I2C pull-ups, R4 ALERT\npull-up, R5/R6 CS pull-ups,\nR7/R8 INT pull-downs, J3 debug header",
              cx, cy + 64.77, size=1.27)
    ox, oy = 256.54, 134.62
    onets = ["+3V3_OBC"] + [n for n, s in COMM_NETS]
    opins = [(n, "left", oy + 5.08 + 5.08 * k, "output" if n == "+3V3_OBC" else "bidirectional")
             for k, n in enumerate(onets)]
    sheet_symbol(root, ob, ox, oy, w, 60.96, opins, "7")
    stubs(ox, [(n, py) for n, s, py, t in opins], "left")
    root.text("J2 JST GH 15-pin OBC connector\n3V3 / 4x GND / I2C / SPI / CS x2 / INT x2 / ALERT", ox, oy + 64.77, size=1.27)
    root.text("CUBESAT ENVIRONMENTAL & INERTIAL SENSOR BOARD - v1.0", 15.24, 22.86, size=3.0, bold=True)
    root.text("Educational design for a small Earth-observation CubeSat. NOT flight qualified. PCB layout not started.\n"
              "Regulated 3.3 V from the PDU (J1) -> reverse-polarity P-FET -> +3V3_SENSOR -> BME280 + BMI088 + TMP117.\n"
              "BME280 and TMP117 share one I2C bus (I2C_SCL / I2C_SDA: ENV_* and TEMP_* sheet pins are joined here by net labels).\n"
              "BMI088 uses its own 4-wire SPI bus with two chip selects. All buses, interrupts and power go to the OBC via J2.",
              15.24, 30.48, size=1.5)
    root.text("NET SUMMARY\n"
              "+3V3_SENSOR  protected 3.3 V rail, all sensors\n"
              "+3V3_OBC     J2 pin 1 -> JP1 (open by default)\n"
              "I2C_SCL      U1 SCK (4), U3 SCL (1), R2, J2-3\n"
              "I2C_SDA      U1 SDI (3), U3 SDA (6), R3, J2-4\n"
              "TEMP_ALERT   U3 ALERT (3), R4 pull-up, J2-14\n"
              "IMU_SCK      U2 SCK (8), J2-6\n"
              "IMU_MOSI     U2 SDI (9), J2-7\n"
              "IMU_MISO     U2 SDO1 (15) + SDO2 (10), J2-8\n"
              "IMU_CS_ACC   U2 CSB1 (14), R5 pull-up, J2-10\n"
              "IMU_CS_GYRO  U2 CSB2 (5), R6 pull-up, J2-11\n"
              "IMU_INT1     U2 INT1 (16), R7 pull-down, J2-12\n"
              "IMU_INT2     U2 INT3 (12), R8 pull-down, J2-13\n"
              "GND          common return, J1-2, J2-2/5/9/15",
              15.24, 120.65, size=1.27)
    root.text("I2C ADDRESS MAP (7-bit)\n"
              "0x76  BME280  (SDO = GND)\n"
              "0x48  TMP117  (ADD0 = GND)\n"
              "-> no conflict, one shared bus\n\n"
              "SPI (BMI088, mode 0/3, <= 10 MHz)\n"
              "IMU_CS_ACC  -> accelerometer\n"
              "IMU_CS_GYRO -> gyroscope",
              15.24, 192.0, size=1.27)
    root.text("WHAT EACH SENSOR DOES FOR THE SPACECRAFT\n"
              "BME280  - temperature, humidity and pressure inside a pressurised / enclosed compartment, and during ground\n"
              "          integration, thermal-vacuum pump-down and launch-pad tests (300-1100 hPa: cannot measure vacuum).\n"
              "BMI088  - 3-axis acceleration (launch vibration, deployment shocks) and 3-axis angular rate (tumbling after\n"
              "          deployment, detumble progress, attitude propagation between other ADCS sensor updates).\n"
              "TMP117  - +/-0.1 C board/electronics temperature for thermal monitoring, heater control and temperature\n"
              "          compensation of the other sensors.",
              120.65, 213.36, size=1.27)
    return root


SHEET_KEYS = ("POWER_INPUT", "ENVIRONMENTAL_SENSOR", "INERTIAL_SENSOR", "TEMPERATURE_SENSOR",
              "COMMUNICATION_INTERFACE", "OBC_INTERFACE")


def write_project(out):
    pro = {
        "board": {"design_settings": {}},
        "boards": [],
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25,
                                      "via_diameter": 0.6, "via_drill": 0.3, "wire_width": 6,
                                      "bus_width": 12, "line_style": 0, "schematic_color": "rgba(0, 0, 0, 0.000)",
                                      "pcb_color": "rgba(0, 0, 0, 0.000)", "diff_pair_gap": 0.25,
                                      "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
                                      "microvia_diameter": 0.3, "microvia_drill": 0.1, "priority": 2147483647}],
                         "meta": {"version": 4}},
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[ROOT_UUID, "Root"]] + [[uid("sheetsym", k), k] for k in SHEET_KEYS],
        "text_variables": {},
    }
    with open(os.path.join(out, PROJECT + ".kicad_pro"), "w", encoding="utf-8") as fh:
        json.dump(pro, fh, indent=2)
    with open(os.path.join(out, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "CubeSat_Sensors")(type "KiCad")'
                 '(uri "${KIPRJMOD}/../01_Libraries/CubeSat_Sensors.kicad_sym")(options "")'
                 '(descr "Project library: BME280, BMI088, TMP117 (built from Bosch / TI datasheets)"))\n)\n')
    with open(os.path.join(out, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "CubeSat_Sensors")(type "KiCad")'
                 '(uri "${KIPRJMOD}/../01_Libraries/CubeSat_Sensors.pretty")(options "")'
                 '(descr "Project footprints: Bosch LGA-8 / LGA-16, TI DRV0006B WSON-6 (manufacturer land patterns)"))\n)\n')


def main(root_dir):
    K.CUSTOM_LIBS["CubeSat_Sensors"] = os.path.join(root_dir, "01_Libraries", "CubeSat_Sensors.kicad_sym")
    out = os.path.join(root_dir, "00_Project")
    subs = [build_power_input(), build_env(), build_imu(), build_temp(), build_comm(), build_obc()]
    root = build_root(subs)
    comments = {"root": ("Sheet 00 ROOT - system architecture",
                         "+3V3_SENSOR | I2C (BME280 0x76, TMP117 0x48) | SPI (BMI088) | INT | GND")}
    for sh in subs + [root]:
        cm = comments.get(sh.key, ("Hierarchical sheet " + sh.key, "Parent: ROOT (" + PROJECT + ".kicad_sch)"))
        with open(os.path.join(out, sh.filename), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(sh.render(cm))
        print("wrote", sh.filename, len(sh.parts), "symbols,", len(sh.wires), "wires")
    write_project(out)


if __name__ == "__main__":
    main(sys.argv[1])
