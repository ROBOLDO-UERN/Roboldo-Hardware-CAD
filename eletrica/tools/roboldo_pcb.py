"""Roboldo main board PCB builder, run inside Fusion (adsk.electron API) on the board of 'Power System'.

Usage from a Fusion script (the board document active):
    import sys, importlib
    sys.path.insert(0, r'<repo>/eletrica/tools')
    import roboldo_pcb as P; importlib.reload(P)
    b = adsk.electron.Board.cast(adsk.core.Application.get().activeProduct)
    P.clear(b); P.setup(b); P.place(b)          # call 1
    P.preroute(b); P.route_logic(b); P.stitch(b)  # call 2
    P.pours(b); P.silk(b)                         # call 3
    P.fill(b); P.drc_summary(b)                   # call 4 (polygons fill only in a later call)
Short script calls keep each under the tool timeout. Fusion may report an internal undo assertion
("undo.cpp ... IsRecording()") as a dialog during these calls; the edits still complete.
(autoroute() is an unused alternative kept for reference: everything is routed by hand.)

Board: 72 x 100 mm, 2 layers, 2 oz copper (JLCPCB). Board (0, 0) = front-left corner seen from above;
+y points to the back of the robot. In FullBody (robot front = -y) the board sits at x -120..-48,
y -52..48 with its bottom face at z 110, on five 6 mm M2.5 standoffs on the electronics deck:
    FullBody (x, y) = board (x - 120, y - 52)

Floor plan (front to back): power input and wire pads, servo bank B (U2, 0x41), servo bank A (U1, 0x40),
Pi header J12 at the back edge. The 6 V servo feed (V_SERVO) runs up the right edge ('riser') and into
the middle pin row of both banks; GND is poured on both layers.
"""
import os
import adsk.core
import adsk.electron as E

MM = 320000                   # internal units per mm
TOP, BOT = 1, 304               # Fusion 64-layer numbering: bottom copper is 304
L_OUTLINE, L_TRESTRICT, L_BRESTRICT, L_VRESTRICT = 20, 41, 42, 43
L_SILK, L_DOC = 21, 51
DRU = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'roboldo_jlc.dru').replace('\\', '/')

W, H = 72.0, 100.0
HOLES = [(4.0, 4.0), (68.0, 4.0), (68.0, 36.0), (4.0, 86.0), (68.0, 86.0)]   # M2.5, see FULLBODY_HOLES
HOLE_DRILL = 2.7
SCREW_KEEPOUT_TOP = 3.0       # M2.5 pan head + washer
STANDOFF_KEEPOUT_BOT = 3.6    # 7 mm printed standoff
VIA_DRILL = 0.4
SIG_W = 0.25                  # signal trace width


def u(mm):
    return int(round(mm * MM))


def pt(x, y):
    return E.EcadPoint2D.create(u(x), u(y))


def mm(v):
    return v / float(MM)


FULLBODY_HOLES = [(x - 120.0, y - 52.0) for x, y in HOLES]

# ----------------------------------------------------------------------------------------- placement --
XC = 30.0                                   # x of both PCA9685 (their 16 outputs fan out to both sides)
Y_U = {'A': 82.0, 'B': 58.5}               # y of U1 (bank A) and U2 (bank B)
R_DY, S_DY = -7.0, -12.84                  # series resistors and header middle (V+) pin, from the chip


def col_x(n):
    """x of servo channel n: 8 columns left of the chip, a 10 mm gap under it, 8 columns right."""
    return XC + (-22.86 + 2.54 * n if n < 8 else 5.08 + 2.54 * (n - 8))


def v_row(bank):
    return Y_U[bank] + S_DY                # y of the V+ (middle) pin row


PLACE = {
    'U1': (XC, Y_U['A'], 0), 'U2': (XC, Y_U['B'], 0),
    # Pi header, amplifier socket, decoupling at the back
    'J12': (36.0, 94.0, 180), 'J14': (17.0, 87.6, 0),
    'C5': (27.6, 88.7, 0), 'C6': (34.0, 87.6, 0),
    'R7': (3.2, 93.6, 90), 'D5': (3.2, 96.6, 270),
    # bank B decoupling, OE pull-up (between U2 and bank A)
    'C9': (33.3, 64.3, 0), 'C10': (37.0, 64.2, 0),
    # OE pull-up and 3V3 bulk next to the Pi header (in front of its shroud, which covers y 89.55..98.45)
    'R6': (47.43, 87.6, 90), 'C7': (44.0, 87.66, 90),
    # right edge: bulk caps on the riser, servo-rail LED, Nextion
    'C8': (64.6, 55.0, 0), 'C11': (64.6, 24.0, 0),
    'R4': (66.9, 44.0, 0), 'D3': (67.7, 41.6, 90),
    'J13': (68.8, 73.0, 0),
    # wire pads along the front edge (14 AWG)
    'J9': (7.5, 11.0, 0), 'J10': (14.0, 11.0, 0), 'J7': (20.5, 11.0, 0), 'J8': (27.0, 11.0, 0),
    'J3': (33.5, 11.0, 0), 'J4': (40.0, 11.0, 0), 'J1': (46.5, 11.0, 0), 'J2': (53.0, 11.0, 0),
    'J5': (59.5, 11.0, 0), 'J6': (67.5, 11.0, 0),
    # +5V corner: Pi power out, bulk, LED
    'J11': (9.5, 22.0, 90), 'C2': (5.0, 32.5, 0), 'C4': (15.8, 23.5, 90),
    'R5': (2.3, 22.5, 90), 'D4': (2.3, 26.0, 270),
    # battery: bulk, LED, shunt, TVS, INA226
    'C1': (27.0, 19.5, 0), 'R3': (21.5, 26.5, 0), 'D2': (24.3, 26.5, 180),
    'R1': (42.0, 20.0, 180), 'D1': (50.5, 19.0, 0),
    'U3': (42.0, 28.0, 180), 'C3': (39.0, 27.3, 90), 'R2': (44.6, 35.2, 90),
}
for _bank in 'AB':
    for _n in range(16):
        PLACE['R%s%d' % (_bank, _n)] = (col_x(_n), Y_U[_bank] + R_DY, 270)
        PLACE['S%s%d' % (_bank, _n)] = (col_x(_n), Y_U[_bank] + S_DY, 270)

# copper areas (x0, y0, x1, y1)
RISER = (56.0, 7.5, 63.5, 70.56)            # V_SERVO, top only; the bottom under it is free for crossings
POUR_5V = [(0.6, 7.6), (17.0, 7.6), (17.0, 27.6), (9.2, 27.6), (9.2, 37.5), (0.6, 37.5)]
POUR_VBAT = [(17.6, 6.0), (39.0, 6.0), (39.0, 24.0), (17.6, 24.0)]
POUR_VBAT_IN = [(44.9, 6.0), (49.9, 6.0), (49.9, 24.0), (44.9, 24.0)]
BUS_GAP = (26.0, 34.0)                      # gap in the bottom V+ strips under each chip, for the I2C bus


def strip(bank, layer):
    y = v_row(bank)
    if layer == TOP:
        return [(5.6, y - 1.4, 56.5, y + 1.4)]
    return [(5.6, y - 1.4, BUS_GAP[0], y + 1.4), (BUS_GAP[1], y - 1.4, 53.9, y + 1.4)]


# ------------------------------------------------------------------------------------------ helpers --
def rect(x0, y0, x1, y1):
    return [pt(x0, y0), pt(x1, y0), pt(x1, y1), pt(x0, y1)]


def poly(vs):
    return [pt(x, y) for x, y in vs]


def sig(b, name):
    s = b.signals.itemByName(name)
    if s is None:
        raise RuntimeError('no signal %s' % name)
    return s


def cref(b, name):
    c = b.contactRefByName(name)
    if c is None:
        raise RuntimeError('no contact %s' % name)
    return c


def cxy(b, name):
    c = cref(b, name).center
    return mm(c.x), mm(c.y)


def route(b, net, pts, width=SIG_W, layer=TOP):
    """One route on one layer through the points (mm); a point may be a contact name like 'U1.6'."""
    p = [cxy(b, q) if isinstance(q, str) else q for q in pts]
    try:
        return sig(b, net).routing.routePath([pt(x, y) for x, y in p], layer, u(width))
    except Exception as e:
        raise RuntimeError('route %s %s: %s' % (net, p, e))


def route_v(b, net, steps, width=SIG_W, start_layer=TOP):
    """Route with layer changes: steps = [start, point, ..., ('via', layer), point, ...]."""
    p0 = cxy(b, steps[0]) if isinstance(steps[0], str) else steps[0]
    s = sig(b, net)
    ri = s.routing.createInput(pt(*p0), start_layer, u(width))
    for st in steps[1:]:
        if isinstance(st, tuple) and st and st[0] == 'via':
            ri.changeLayer(st[1], u(VIA_DRILL))
        else:
            q = cxy(b, st) if isinstance(st, str) else st
            ri.lineTo(pt(*q))
    try:
        return s.routing.route(ri)
    except Exception as e:
        raise RuntimeError('route_v %s %s: %s' % (net, steps, e))


def via(b, net, x, y):
    return sig(b, net).vias.addByCenterDrill(pt(x, y), u(VIA_DRILL))


# Fusion (Dec 2026) reports an internal undo assertion ("undo.cpp ... IsRecording()") for many API edits:
# as a dialog during scripts, as a message inside command batches. The edits complete; the message is noise.
UNDO_ASSERT = 'IsRecording()'


def commands(b, cmds, rollback=True):
    ci = b.createCommandInput()
    ci.stopOnError = rollback
    ci.rollbackOnError = rollback
    for c in cmds:
        ci.add(c)
    r = b.executeCommands(ci)
    msgs = [r.messages.item(i).text for i in range(r.messages.count)]
    real = [m for m in msgs if UNDO_ASSERT not in m]
    if not r.success and (real or r.rolledBack or r.startedCommandCount < len(cmds)):
        raise RuntimeError('commands failed: %s %s (rolled back: %s)' % (cmds, real or msgs[:2], r.rolledBack))
    return real


# -------------------------------------------------------------------------------------------- steps --
def clear(b):
    """Remove everything this builder makes: routes, vias, pours, texts, holes, restrict shapes, outline."""
    n = 0
    routed = []
    for i in range(b.signals.count):
        s = b.signals.item(i)
        for j in range(s.polyPours.count - 1, -1, -1):
            s.polyPours.item(j).deleteMe()
            n += 1
        if s.wires.count or s.vias.count:
            routed.append(s.name)
    # the API may not delete signal wires of a board linked to its schematic; RIPUP may
    if routed:
        commands(b, ['RIPUP %s;' % ' '.join("'%s'" % nm for nm in routed)])
        n += len(routed)
    for i in range(b.signals.count):
        s = b.signals.item(i)
        for j in range(s.vias.count - 1, -1, -1):
            s.vias.item(j).deleteMe()
            n += 1
    for coll in (b.texts, b.holes):
        for j in range(coll.count - 1, -1, -1):
            coll.item(j).deleteMe()
            n += 1
    for coll in (b.circles, b.rectangles, b.wires, b.polyShapes):
        for j in range(coll.count - 1, -1, -1):
            o = coll.item(j)
            if o.layer in (L_OUTLINE, L_TRESTRICT, L_BRESTRICT, L_VRESTRICT, L_SILK, L_DOC):
                o.deleteMe()
                n += 1
    return n


def write_dru(path=DRU):
    """JLCPCB 2-layer rules: 0.2 mm clearance and trace (fine for 2 oz), 0.3 mm min drill, 0.5 mm to edge."""
    rules = {
        'mdWireWire': '0.2mm', 'mdWirePad': '0.2mm', 'mdWireVia': '0.2mm', 'mdPadPad': '0.2mm',
        'mdPadVia': '0.2mm', 'mdViaVia': '0.2mm', 'mdSmdPad': '0.2mm', 'mdSmdVia': '0.2mm',
        'mdSmdSmd': '0.18mm', 'mdViaViaSameLayer': '0.2mm', 'mdCopperDimension': '0.5mm',
        'mdDrill': '0.25mm', 'msWidth': '0.2mm', 'msDrill': '0.3mm',
        'rlMinPadTop': '0.25mm', 'rlMinPadBottom': '0.25mm', 'rlMinPadInner': '0.25mm',
        'rlMinViaOuter': '0.2mm', 'rlMinViaInner': '0.2mm', 'slThermalIsolate': '0.25mm',
    }
    src = path.replace('roboldo_jlc.dru', 'default_rules.dru')
    with open(src, encoding='utf-8') as f:
        lines = f.read().splitlines()
    out = []
    for ln in lines:
        k = ln.split('=')[0].strip()
        if k in rules:
            ln = '%s = %s' % (k, rules.pop(k))
        elif k.startswith('description'):
            ln = '%s = <b>Roboldo JLCPCB 2-layer</b> 0.2 mm clearance/trace, 0.3 mm drill, 2 oz copper' % k
        out.append(ln)
    out += ['%s = %s' % kv for kv in rules.items()]
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    return path


# Net class widths are DRC minimums, so they stay at the signal width: the short stubs at the 0.5/0.65 mm
# pitch chips need it. The power paths themselves are pours and 0.8 mm traces.
CLASSES = [  # name, width, drill, clearance (mm, 0 = design rules), nets
    ('Power', 0.25, 0.4, 0.0, ['GND', 'V_SERVO', 'VBAT', 'VBAT_IN', '+5V']),
]


def setup(b):
    # outline (keeps the width of the default outline)
    width = 0
    for j in range(b.wires.count - 1, -1, -1):
        if b.wires.item(j).layer == L_OUTLINE:
            width = b.wires.item(j).width
            b.wires.item(j).deleteMe()
    b.wires.addByPath(poly([(0, 0), (W, 0), (W, H), (0, H), (0, 0)]), width or u(0.1), L_OUTLINE)
    # mounting holes with copper keep-outs for the screw head (top) and the standoff (bottom)
    for x, y in HOLES:
        b.holes.addByCenterDrill(pt(x, y), u(HOLE_DRILL))
        b.circles.addByCenterRadius(pt(x, y), u(SCREW_KEEPOUT_TOP), L_TRESTRICT, 0)    # top copper
        # No bottom or via keep-out: the printed standoff is plastic and the bottom copper is masked.
        # (The API cannot draw on RestrictBottom, and a route through a via keep-out circle made Fusion
        # report an internal undo assertion.)
    # net classes
    for name, w, d, c, nets in CLASSES:
        cl = b.classes.itemByName(name) or b.classes.add(name, u(w), u(d), u(c))
        cl.width, cl.drill, cl.clearance = u(w), u(d), u(c)
        for n in nets:
            sig(b, n).netClass = cl
    dflt = b.classes.itemByNumber(0)
    dflt.width, dflt.drill, dflt.clearance = u(SIG_W), u(VIA_DRILL), 0
    sig(b, '+3.3V').netClass = dflt
    old = b.classes.itemByName('Logic3V3')
    if old:
        old.deleteMe()
    commands(b, ['GRID MM 0.05 ON;', "DRC LOAD '%s';" % write_dru()])


def place(b):
    missing = []
    for i in range(b.elements.count):
        e = b.elements.item(i)
        if e.name not in PLACE:
            missing.append(e.name)
            continue
        x, y, a = PLACE[e.name]
        e.x, e.y, e.angle = u(x), u(y), float(a)
    if missing:
        raise RuntimeError('no position for %s' % missing)


# --------------------------------------------------------------------------------------- pre-routes --
def fanout(b, bank):
    """PCA9685 LEDn -> 220R -> header signal pin, all on top, no vias."""
    chip = 'U1' if bank == 'A' else 'U2'
    for n in range(16):
        pin = '%s.%d' % (chip, 6 + n if n < 8 else 15 + n - 8)
        px, py = cxy(b, pin)
        x = col_x(n)
        r1, r2 = cxy(b, 'R%s%d.1' % (bank, n)), cxy(b, 'R%s%d.2' % (bank, n))
        route(b, 'PWM_%s%d' % (bank, n), [(px, py), (x, py), r1])
        route(b, 'SRV_%s%d' % (bank, n), [r2, 'S%s%d.1' % (bank, n)])


def chip_gnd(b, chip):
    """GND spine under a PCA9685: A pins (left), VSS, A5 and EXTCLK (right), and one via to the bottom pour.
    EAGLE connects wires only end to end (or to a via/pad centre), so the spine has a vertex at every stub."""
    _, yc = PLACE[chip][:2]
    xs = XC - 1.65                                  # spine x, 0.29 mm from the left pads' inner ends
    left = [n for n in (1, 2, 3, 4, 5) if not (chip == 'U2' and n == 1)] + [14]
    vy = yc - 1.8
    ys = sorted(set([cxy(b, '%s.%d' % (chip, n))[1] for n in left] + [vy]))
    route(b, 'GND', [(xs, y) for y in ys], 0.3)
    for n in left + [24, 25]:
        x, y = cxy(b, '%s.%d' % (chip, n))
        route(b, 'GND', [(x, y), (xs, y)], 0.3)
    via(b, 'GND', XC - 0.4, vy)
    route(b, 'GND', [(xs, vy), (XC - 0.4, vy)], 0.3)


def preroute(b):
    for bank in 'AB':
        fanout(b, bank)
    for chip in ('U1', 'U2'):
        chip_gnd(b, chip)

    # 3V3 at the chips: VDD -> 100 nF; U2 A0 (address 0x41) -> VDD over the top of the chip
    route(b, '+3.3V', ['U1.28', (32.872, 86.9), (33.225, 86.9), 'C6.1'])
    y3 = Y_U['B'] + 4.9
    route(b, '+3.3V', ['U2.1', (26.2, Y_U['B'] + 4.225), (26.2, y3), (27.4, y3), (32.525, y3), 'C9.1'])
    route(b, '+3.3V', [(32.525, y3), (32.872, y3), (36.125, y3), 'C10.1'])
    route(b, '+3.3V', ['U2.28', (32.872, y3)])
    # decoupling grounds: into the bank A GND pins, or a via
    route(b, 'GND', ['C9.2', 'SA8.3'])
    route(b, 'GND', ['C10.2', 'SA9.3'])
    route(b, 'GND', ['C6.2', (35.6, 86.6)])
    via(b, 'GND', 35.6, 86.6)
    route(b, 'GND', ['C5.2', (29.7, 88.7)])
    via(b, 'GND', 29.7, 88.7)

    # INA226: Kelvin pair from the inner edges of the shunt pads, VBUS on the IN- side, GND via under it
    r1a, r1b = cxy(b, 'R1.1'), cxy(b, 'R1.2')       # VBAT_IN (east), VBAT (west)
    route(b, 'VBAT_IN', ['R1.1', (r1a[0] - 0.35, r1a[1] + 1.2), (r1a[0] - 0.35, 23.4), (43.0, 24.6), 'U3.10'])
    route(b, 'VBAT', ['R1.2', (r1b[0] + 0.35, r1b[1] + 1.2), (r1b[0] + 0.35, 23.4), (42.5, 24.9), 'U3.9'])
    route(b, 'VBAT', ['U3.8', (42.0, 24.9), (42.5, 24.9)])
    route(b, 'GND', ['U3.7', (41.5, 28.0)])
    via(b, 'GND', 41.5, 28.0)
    route(b, 'GND', ['C3.2', (41.5, 28.0)])
    route(b, '+3.3V', ['U3.6', (41.0, 26.525), 'C3.1'])
    route(b, '+3.3V', ['U3.1', 'U3.2'])

    # LED chains
    route(b, 'VBAT', ['R3.1', (20.685, 23.4)], 0.4)
    route(b, 'N$1', ['R3.2', 'D2.A'])
    route(b, 'GND', ['D2.C', (25.05, 28.3)])
    via(b, 'GND', 25.05, 28.3)
    route(b, 'V_SERVO', [(63.0, 44.0), 'R4.1'], 0.4)
    route(b, 'N$2', ['R4.2', 'D3.A'])
    route(b, 'GND', ['D3.C', (69.4, 40.85)])
    via(b, 'GND', 69.4, 40.85)
    route(b, 'N$3', ['R5.2', 'D4.A'])
    route(b, 'GND', ['D4.C', (2.3, 28.4)])
    via(b, 'GND', 2.3, 28.4)
    route(b, 'N$4', ['R7.2', 'D5.A'])
    route(b, 'GND', ['D5.C', (4.8, 97.35)])
    via(b, 'GND', 4.8, 97.35)
    route(b, 'GND', ['C4.2', (15.8, 26.0)])
    via(b, 'GND', 15.8, 26.0)
    route(b, 'GND', ['D1.2', (54.6, 19.0)], 0.6)
    via(b, 'GND', 54.6, 19.0)
    route(b, 'GND', ['C7.2', (45.4, 88.7)])
    via(b, 'GND', 45.4, 88.7)

    # STATUS_LED and the Nextion UART leave J12 behind its back row
    route(b, 'STATUS_LED', ['J12.28', (42.35, 98.6), (1.5, 98.6), (1.5, 92.785), 'R7.1'])
    route(b, 'NEX_TX', ['J12.25', (49.97, 97.4), (63.6, 97.4), (63.6, 74.25), 'J13.2'])
    route(b, 'NEX_RX', ['J12.24', (52.51, 96.8), (62.8, 96.8), (62.8, 71.75), 'J13.3'])

    # +5V to the amplifier (left edge, bottom) and to the Nextion (front and right edges, bottom).
    # Nothing runs on the bottom under the V_SERVO riser: that copper is the servo current's GND return to J6.
    via(b, '+5V', 2.2, 36.0)
    route(b, '+5V', [(2.2, 36.0), (2.2, 80.0), (24.62, 80.0), 'J14.7'], 0.8, BOT)
    route(b, '+5V', ['J14.7', (26.725, 87.6), 'C5.1'], 0.8)
    via(b, '+5V', 11.0, 8.4)
    route(b, '+5V', [(11.0, 8.4), (11.0, 1.2), (70.8, 1.2), (70.8, 76.75), 'J13.1'], 0.8, BOT)



# ------------------------------------------------------------------------------------- logic routes --
# The Pi bus (3V3, ALERT, OE, SCL, SDA) runs on the bottom: from the J12 pins south, west to x 36.6..40.6
# beside U1 (vias up to its pins), into the gap between servo columns 7 and 8 (x 27.4..31.4), east beside
# U2 for its vias, back into the gap under bank B, and east to the INA226. The order of the five lines
# never changes, so they never cross; the vias sit on the lines and short top stubs reach the chip pins.
BUS_X = {'+3.3V': 36.6, 'BATT_ALERT': 37.6, 'SERVO_OE': 38.6, 'I2C_SCL': 39.6, 'I2C_SDA': 40.6}


def route_logic(b):
    # 3V3: Pi pins 1 and 17 joined between the header rows; bottom trunk; vias to C6/C7/R6, U2 and U3
    route(b, '+3.3V', ['J12.1', (58.86, 94.0), (41.08, 94.0), 'J12.9'])
    for x, y in [(36.6, 88.4), (27.4, 64.2), (45.0, 33.0), (37.9, 27.2)]:
        via(b, '+3.3V', x, y)
    route(b, '+3.3V', ['J12.9', (39.81, 91.4), (36.6, 91.4), (36.6, 88.4), (36.6, 79.0), (27.4, 79.0),
                       (27.4, 64.2), (27.4, 33.0), (37.9, 33.0), (45.0, 33.0)], 0.4, BOT)
    route(b, '+3.3V', [(27.4, 63.4), (27.4, 64.2)], 0.4)
    route(b, '+3.3V', [(37.9, 33.0), (37.9, 27.2)], 0.4, BOT)
    route(b, '+3.3V', [(36.6, 88.4), (36.0, 89.0), (33.225, 89.0), 'C6.1'], 0.4)
    route(b, '+3.3V', [(36.6, 88.4), (37.6, 87.4), (37.6, 86.785), 'C7.1', 'R6.1'], 0.4)
    route(b, '+3.3V', [(37.9, 27.2), (38.575, 26.525), 'C3.1'], 0.3)
    route(b, '+3.3V', [(45.0, 33.0), (43.0, 31.0), 'U3.1'], 0.3)
    route(b, '+3.3V', [(45.0, 33.0), (44.6, 33.4), 'R2.1'], 0.3)

    # INA226 ALERT -> Pi GPIO27, 10k pull-up R2
    via(b, 'BATT_ALERT', 43.0, 34.0)
    route(b, 'BATT_ALERT', ['J12.7', (44.89, 90.8), (37.6, 90.8), (37.6, 78.2), (28.4, 78.2), (28.4, 34.0),
                            (43.0, 34.0)], SIG_W, BOT)
    route(b, 'BATT_ALERT', [(43.0, 34.0), (42.0, 33.0), 'U3.3'])
    route(b, 'BATT_ALERT', [(43.0, 34.0), (43.0, 36.015), 'R2.2'])

    # servo output enable -> both PCA9685, pull-up R6 at the header
    for y in (83.575, 60.075):
        via(b, 'SERVO_OE', 38.6, y)
    route(b, 'SERVO_OE', ['J12.6', (47.43, 89.8), (38.6, 89.8), (38.6, 83.575), (38.6, 77.4), (29.4, 77.4),
                          (29.4, 63.6), (38.6, 63.6), (38.6, 60.075)], SIG_W, BOT)
    route(b, 'SERVO_OE', ['U1.23', (38.0, 82.975), (38.6, 83.575)])
    route(b, 'SERVO_OE', ['U2.23', (38.0, 59.475), (38.6, 60.075)])
    route(b, 'SERVO_OE', ['R6.2', 'J12.6'])

    # I2C
    for y in (84.5, 61.0, 35.0):
        via(b, 'I2C_SCL', 39.6, y)
    route(b, 'I2C_SCL', ['J12.3', (55.05, 87.6), (39.6, 87.6), (39.6, 84.5), (39.6, 76.6), (30.4, 76.6),
                         (30.4, 64.4), (39.6, 64.4), (39.6, 61.0), (39.6, 53.6), (29.4, 53.6), (29.4, 35.0),
                         (39.6, 35.0)], SIG_W, BOT)
    route(b, 'I2C_SCL', ['U1.26', (39.175, 84.925), (39.6, 84.5)])
    route(b, 'I2C_SCL', ['U2.26', (39.175, 61.425), (39.6, 61.0)])
    route(b, 'I2C_SCL', [(39.6, 35.0), (39.6, 32.0), (41.0, 32.0), 'U3.5'])
    for x, y in [(40.6, 85.575), (40.6, 62.075), (41.5, 36.0)]:
        via(b, 'I2C_SDA', x, y)
    route(b, 'I2C_SDA', ['J12.2', (57.59, 86.6), (40.6, 86.6), (40.6, 85.575), (40.6, 75.8), (31.4, 75.8),
                         (31.4, 65.2), (40.6, 65.2), (40.6, 62.075), (40.6, 52.8), (30.4, 52.8), (30.4, 36.0),
                         (41.5, 36.0)], SIG_W, BOT)
    route(b, 'I2C_SDA', ['U1.27', (40.6, 85.575)])
    route(b, 'I2C_SDA', ['U2.27', (40.6, 62.075)])
    route(b, 'I2C_SDA', [(41.5, 36.0), 'U3.4'])

    # amplifier: AMP_SD and LRCLK on top, BCLK behind the header and DIN between its rows on the bottom
    route(b, 'AMP_SD', ['J12.8', (42.35, 90.6), (19.54, 90.6), 'J14.5'])
    route(b, 'I2S_LRCLK', ['J12.18', 'J14.1'])
    route(b, 'I2S_BCLK', ['J12.26', (47.43, 97.0), (9.8, 97.0), (9.8, 89.5), 'J14.2'], SIG_W, BOT)
    route(b, 'I2S_DIN', ['J12.40', (13.14, 94.0), (13.14, 91.0), (14.46, 89.68), 'J14.3'], SIG_W, BOT)


# -------------------------------------------------------------------------------------------- pours --
def rect_pts(r):
    x0, y0, x1, y1 = r
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def pour(b, net, verts, layer, rank, width=0.3, thermal=0.6):
    pp = sig(b, net).polyPours
    pi = pp.createInput(poly(verts), layer)
    pi.width = u(width)
    pi.rank = rank
    pi.isolate = 0
    pi.orphans = False
    pi.thermalWidth = u(thermal)
    pi.connectionStyle = E.PolyPourConnectionStyles.ThermalPolyPourConnectionStyle
    return pp.add(pi)


def pours(b):
    """Power areas first (rank 1), then GND over both layers (rank 6) fills what is left."""
    pour(b, 'V_SERVO', rect_pts(RISER), TOP, 1)
    for bank in 'AB':
        for r in strip(bank, TOP):
            pour(b, 'V_SERVO', rect_pts(r), TOP, 1)
        for r in strip(bank, BOT):
            pour(b, 'V_SERVO', rect_pts(r), BOT, 1)
    pour(b, 'VBAT', POUR_VBAT, TOP, 1)
    pour(b, 'VBAT_IN', POUR_VBAT_IN, TOP, 1)
    pour(b, '+5V', POUR_5V, TOP, 1)
    board = [(0, 0), (W, 0), (W, H), (0, H)]
    pour(b, 'GND', board, TOP, 6)
    pour(b, 'GND', board, BOT, 6)


def fill(b):
    """Pour the polygons. Run it from a separate script call: in the call that added them it fills nothing."""
    return commands(b, ['RATSNEST;'], rollback=False)


def drc_summary(b):
    """DRC by kind. The 28 'Component Exclude Clearance' hits are the servo headers sitting side by side."""
    errs, kinds = b.runDrc(), {}
    for i in range(errs.count):
        e = errs.item(i)
        kinds.setdefault(e.description, []).append((round(mm(e.x), 2), round(mm(e.y), 2)))
    return kinds


# ------------------------------------------------------------------------------------ stitch + silk --
# GND vias where the top GND is cut off from the THT ground pins: east of the riser, the front power zone,
# the left edge and behind J12. (The 32 servo GND pins and the wire pads stitch everything else.)
STITCH = [(66.5, 16.0), (66.5, 31.5), (66.0, 47.5), (66.5, 63.0), (42.0, 7.5), (51.8, 6.5),
          (4.4, 40.0), (4.4, 56.0), (65.5, 92.0)]


def stitch(b):
    for x, y in STITCH:
        via(b, 'GND', x, y)


ALIGN = {'c': 'CenterTextAlignment', 'l': 'CenterLeftTextAlignment', 'r': 'CenterRightTextAlignment'}


def text(b, value, x, y, size=1.0, angle=0, align='c', layer=L_SILK):
    """Silkscreen text: vector font, 15 % stroke (0.15 mm at 1 mm, JLCPCB's minimum line)."""
    ti = b.texts.createInput(value, pt(x, y), u(size), layer)
    ti.angle = float(angle)
    t = b.texts.add(ti)
    t.font = E.Fonts.VectorFont
    t.ratio = 15
    t.align = getattr(E.TextAlignments, ALIGN[align])
    return t


WIRE_PADS = [  # group label, x centre, voltage note, (+ pad x, - pad x)
    ('B2 OUT', 10.75, '5.1V', (7.5, 14.0)), ('B2 IN', 23.75, '', (20.5, 27.0)),
    ('B1 IN', 36.75, '', (33.5, 40.0)), ('BATTERY', 49.75, '3S', (46.5, 53.0)),
    ('B1 OUT', 62.5, '6.0V', (59.5, 67.5)),
]


def silk(b):
    for bank, label in (('A', 'A 0x40'), ('B', 'B 0x41')):
        v = v_row(bank)
        text(b, label, 3.0, Y_U[bank] - 3.0, 1.0, 90)
        for x in (4.6, 55.2):                                   # pin rows: signal, servo +, GND
            for dy, ch in ((2.54, 'S'), (0.0, '+'), (-2.54, '-')):
                text(b, ch, x, v + dy, 1.0)
        yn = Y_U[bank] + R_DY + 1.93          # above the resistor: its pad ends 1.215 up, the lowest fan-out runs 2.775 up
        for n in range(16):
            text(b, str(n), col_x(n), yn, 0.8)
    for label, xc, volts, (xp, xm) in WIRE_PADS:
        text(b, '+', xp, 7.6, 1.2)
        text(b, '-', xm, 7.6, 1.2)
        text(b, label, xc, 5.6, 1.0)
        if volts:
            text(b, volts, xc, 3.9, 0.9)
    # connectors
    text(b, '1', 61.7, 91.0, 1.0)                               # Pi header pin 1
    text(b, 'LRC', 9.38, 85.5, 0.8)
    text(b, 'I2S AMP', 17.0, 85.5, 0.8)
    text(b, 'VIN', 24.62, 85.5, 0.8)
    text(b, 'NEXTION', 68.8, 80.6, 1.0)
    for y, lab in ((76.75, '5V'), (74.25, 'TX'), (71.75, 'RX'), (69.25, 'GND')):
        text(b, lab, 65.4, y, 0.8, align='r')
    text(b, '+', 7.52, 16.9, 1.2)
    text(b, '-', 11.48, 16.9, 1.2)
    text(b, 'PI 5V', 9.5, 15.5, 0.9)
    # status LEDs
    text(b, 'BAT', 19.8, 26.5, 0.8, align='r')
    text(b, '6V', 70.2, 41.6, 0.8)
    text(b, '5V', 4.3, 26.0, 0.8)
    text(b, 'STS', 5.3, 96.6, 0.8)
    # title
    text(b, 'ROBOLDO MAIN', 17.0, 34.2, 1.3)
    text(b, 'v1  2026-12', 17.0, 32.2, 0.9)

# ---------------------------------------------------------------------------------------- autorouter --
AUTO_NETS = ['I2C_SDA', 'I2C_SCL', '+3.3V', 'SERVO_OE', 'BATT_ALERT', 'AMP_SD',
             'I2S_LRCLK', 'I2S_BCLK', 'I2S_DIN']
CTL = DRU.replace('roboldo_jlc.dru', 'roboldo.ctl')


def keepouts():
    """Temporary restrict areas for the autorouter: the pour areas, and the bottom copper that carries power
    return currents (front power zone, under the riser) stays a solid GND plane."""
    top = [RISER, (17.6, 6.0, 39.0, 24.0), (44.9, 6.0, 49.9, 24.0), (0.6, 7.6, 17.0, 27.6), (0.6, 27.6, 9.2, 37.5)]
    bot = [(55.6, 1.6, 64.0, 71.0), (0.5, 1.8, 71.5, 26.5)]
    for bank in 'AB':
        top += strip(bank, TOP)
        bot += strip(bank, BOT)
    return top, bot


def write_ctl(path=CTL):
    """Autorouter settings: 0.1 mm grid (TSSOP/VSSOP pins), medium effort."""
    set_ = {'RoutingGrid': '0.1mm', 'AutoGrid': '0', 'Efforts': '1'}
    src = path.replace('roboldo.ctl', 'default_autorouter.ctl')
    with open(src, encoding='utf-8') as f:
        lines = f.read().splitlines()
    out = []
    for ln in lines:
        k = ln.split('=')[0].strip()
        if '=' in ln and k in set_:
            ln = '  %-15s = %s' % (k, set_[k])
        out.append(ln)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    return path


def rect_cmd(r):
    return 'RECT (%.3f %.3f) (%.3f %.3f);' % r


def autoroute(b, nets=AUTO_NETS):
    top, bot = keepouts()
    cmds = ['GRID MM 0.05 ON;', 'LAYER 41;'] + [rect_cmd(r) for r in top]
    cmds += ['LAYER 42;'] + [rect_cmd(r) for r in bot] + ['LAYER 1;']
    commands(b, cmds)
    try:
        commands(b, ["AUTO LOAD '%s';" % write_ctl()])
        msgs = commands(b, ['AUTO %s;' % ' '.join("'%s'" % n for n in nets)])
    finally:
        for j in range(b.rectangles.count - 1, -1, -1):
            if b.rectangles.item(j).layer in (L_TRESTRICT, L_BRESTRICT):
                b.rectangles.item(j).deleteMe()
    return msgs
