"""Roboldo main board schematic builder, run inside Fusion (adsk.electron API).

Usage from a Fusion script:
    import sys, importlib
    sys.path.insert(0, r'<repo>/eletrica/tools')
    import roboldo_sch as R; importlib.reload(R)
    b = R.Builder(sch); R.build_power(b)

Style: every used pin gets a short wire stub that ends in a net label (or a supply symbol).
Nets of the same name connect across sheets. Coordinates are in mm on a 2.54 mm grid (g()).
"""
import os
import adsk.core
import adsk.electron as E

MM = 320000                      # internal units per mm
HERE = os.path.dirname(os.path.abspath(__file__))
LIB_PATH = os.path.normpath(os.path.join(HERE, '..', 'lbr', 'Roboldo.lbr')).replace('\\', '/')


def g(n):
    """n grid steps of 0.1 inch, in mm."""
    return n * 2.54


def u(mm):
    return int(round(mm * MM))


def pt(x, y):
    return E.EcadPoint2D.create(u(x), u(y))


OUT = {0: (-1, 0), 90: (0, -1), 180: (1, 0), 270: (0, 1)}     # pin angle -> outward direction
# Labels stay readable (0 or 90 degrees); on left/down stubs the text is right-aligned so it ends at the
# stub end and sits on its own wire instead of hanging below it.
LABEL_ANGLE = {(-1, 0): 0.0, (1, 0): 0.0, (0, 1): 90.0, (0, -1): 90.0}
LABEL_RIGHT = {(-1, 0), (0, -1)}
SUPPLIES = ('GND', '+3.3V', '+5V')


class Builder:
    def __init__(self, sch):
        self.sch = sch
        self.lm = E.LibraryManager.get()
        self._refs = {}
        self.stats = {'parts': 0, 'stubs': 0, 'wires': 0, 'texts': 0}

    # ------------------------------------------------------------ library --
    def ref(self, lib, comp, device='', tech=None):
        key = (lib, comp, device, tech)
        if key not in self._refs:
            sql = ("SELECT ref FROM components_v1 WHERE library='%s' AND component='%s' AND device='%s'"
                   " AND library_type='managed'" % (lib, comp, device))
            if tech is not None:
                sql += " AND technology='%s'" % tech
            r = self.lm.executeQuery(sql + ' LIMIT 1', 1)
            if r.rowCount == 0:
                raise RuntimeError('No library part %s/%s device %r tech %r' % key)
            self._refs[key] = r.stringValue(0, 0)
        return self._refs[key]

    # ---------------------------------------------------------- placement --
    def place(self, sheet, lib, comp, device, name, x, y, angle=0, value=None, tech=None):
        inp = sheet.instances.createInput(self.ref(lib, comp, device, tech), pt(x, y))
        if name:
            inp.name = name
        inp.angle = float(angle)
        if value is not None:
            inp.value = value
        try:
            ins = sheet.instances.add(inp)
        except Exception as e:
            raise RuntimeError('placing %s (%s/%s %s): %s' % (name, lib, comp, device, e))
        self.stats['parts'] += 1
        return ins

    def place_custom(self, sheet, device, name, x, y, angle=0, value=None):
        """Parts from Roboldo.lbr, placed with USE/ADD (the file is not in Fusion's library index)."""
        ci = self.sch.createCommandInput()
        ci.rollbackOnError = True
        ci.stopOnError = True
        ci.add("EDIT .s%d;" % sheet.number)      # ADD places on the sheet shown in the editor
        ci.add("USE '%s';" % LIB_PATH)
        ci.add("ADD %s@Roboldo '%s' R%d (%.4f %.4f);" % (device, name, angle, x / 25.4, y / 25.4))
        r = self.sch.executeCommands(ci)
        if not r.success:
            msgs = []
            for i in range(r.commandResults.count):
                cr = r.commandResults.item(i)
                msgs += [cr.messages.item(j).text for j in range(cr.messages.count)]
            raise RuntimeError('ADD %s %s failed: %s' % (device, name, msgs))
        ins = sheet.instances.itemByName(name)
        if ins is None:
            raise RuntimeError('%s was added, but not on sheet %s (is another sheet open in the editor?)'
                               % (name, sheet.number))
        if value is not None:
            ins.part.value = value
        self.stats['parts'] += 1
        return ins

    # -------------------------------------------------------------- nets ---
    def outward(self, ins, ip):
        # Pin.angle of a placed instance already includes the instance's rotation.
        a = int(round(ip.pin.angle)) % 360
        return OUT[a]

    def pin_xy(self, ins, pin):
        ip = ins.pins.itemByName(pin)
        if ip is None:
            raise RuntimeError('%s has no pin %r (pins: %s)' % (
                ins.name, pin, [ins.pins.item(i).name for i in range(ins.pins.count)]))
        p = ip.position
        return ip, p.x / MM, p.y / MM

    def _label(self, sheet, res, x, y, angle, right=False):
        wid = res.wires.item(res.wires.count - 1).id
        segs = res.net.segments
        for i in range(segs.count):
            seg = segs.item(i)
            for k in range(seg.wires.count):
                if seg.wires.item(k).id == wid:
                    lab = seg.labels.addByPosition(pt(x, y), angle)
                    if right:
                        lab.text.align = E.TextAlignments.BottomRightTextAlignment
                    return lab
        raise RuntimeError('label: segment of net %s not found' % res.net.name)

    def stub(self, sheet, ins, pin, net, length=5.08, label=True, supply=False):
        """Wire from a pin outward, ending in a label, or in a supply symbol when supply=True."""
        ip, x, y = self.pin_xy(ins, pin)
        dx, dy = self.outward(ins, ip)
        ex, ey = x + dx * length, y + dy * length
        if supply:
            if net not in SUPPLIES:
                raise RuntimeError('no supply symbol for %s' % net)
            oy = ey - 2.54 if net == 'GND' else ey
            self.place(sheet, 'Power_Symbols', net, '', None, ex, oy)
        try:
            res = sheet.nets.addByPath([pt(x, y), pt(ex, ey)], net)
        except Exception as e:
            raise RuntimeError('stub %s.%s -> %s: %s' % (ins.name, pin, net, e))
        if label and not supply:
            self._label(sheet, res, ex, ey, LABEL_ANGLE[(dx, dy)], (dx, dy) in LABEL_RIGHT)
        self.stats['stubs'] += 1
        return ex, ey

    def wire(self, sheet, a, pin_a, b, pin_b, net=''):
        """Direct net wire between two pins (orthogonal corner when needed)."""
        _, x1, y1 = self.pin_xy(a, pin_a)
        _, x2, y2 = self.pin_xy(b, pin_b)
        try:
            res = sheet.nets.addByPath([pt(x1, y1), pt(x2, y2)], net)
        except Exception as e:
            raise RuntimeError('wire %s.%s - %s.%s: %s' % (a.name, pin_a, b.name, pin_b, e))
        self.stats['wires'] += 1
        return res

    def no_connect(self, sheet, ins, pins):
        sheet.unconnectMarks.addByPins([ins.pins.itemByName(p) for p in pins])

    # -------------------------------------------------------------- text ---
    def text(self, sheet, lines, x, y, size=1.778, pitch=None, layer=97):
        """Lines of text, the first at (x, y), the next ones below it."""
        if isinstance(lines, str):
            lines = [lines]
        pitch = pitch or size * 1.7
        for i, s in enumerate(lines):
            sheet.texts.addByPosition(s, pt(x, y - i * pitch), u(size), layer)
            self.stats['texts'] += 1

    def frame(self, sheet, name, title):
        self.place(sheet, 'Frames', 'A3L-LOC', '', name, 0, 0)
        self.text(sheet, title, g(4), g(97), size=3.81, layer=94)

    # ---------------------------------------------------------- helpers ----
    def two_pin_vertical(self, sheet, lib, comp, device, name, x, y, top_net, bottom_net, value=None,
                         top_pin='1', bottom_pin='2', top_supply=False, bottom_supply=False, tech=None):
        """A 2-pin part standing upright (angle 270: pin 1 / + / A on top)."""
        ins = self.place(sheet, lib, comp, device, name, x, y, 270, value, tech)
        if top_net:
            self.stub(sheet, ins, top_pin, top_net, supply=top_supply)
        if bottom_net:
            self.stub(sheet, ins, bottom_pin, bottom_net, supply=bottom_supply)
        return ins

    def led_chain(self, sheet, rname, rval, dname, color, x, y_top, net, label):
        """net -> R -> LED -> GND, standing upright at x; R centre at y_top."""
        r = self.place(sheet, 'Resistor', 'R', 'CHIP-0603(1608-METRIC)', rname, x, y_top, 270, rval)
        self.stub(sheet, r, '1', net)
        d = self.place(sheet, 'LED', 'CHIP-FLAT-' + color, '_0603-0.55MM', dname, x, y_top - g(6), 270)
        self.wire(sheet, r, '2', d, 'A')
        self.stub(sheet, d, 'C', 'GND', supply=True)
        self.text(sheet, label, x - g(1), y_top - g(13), size=1.778)
        return r, d


# ===================================================================== sheets
R0603 = ('Resistor', 'R', 'CHIP-0603(1608-METRIC)')
C0603 = ('Capacitor', 'C', 'CHIP-0603(1608-METRIC)')
C0805 = ('Capacitor', 'C', 'CHIP-0805(2012-METRIC)')


def clear_sheet(b, sheet):
    """Remove everything this builder puts on a sheet, so it can be rebuilt."""
    for i in range(sheet.unconnectMarks.count - 1, -1, -1):
        sheet.unconnectMarks.item(i).deleteMe()
    names = [sheet.instances.item(i).part.name for i in range(sheet.instances.count)]
    for n in names:
        p = b.sch.parts.itemByName(n) if hasattr(b.sch.parts, 'itemByName') else None
        if p is None:
            for q in b.sch.parts:
                if q.name == n:
                    p = q
                    break
        if p is not None and p.isValid:
            p.deleteMe()
    for i in range(sheet.nets.count - 1, -1, -1):
        net = sheet.nets.item(i)
        for k in range(net.segments.count - 1, -1, -1):
            net.segments.item(k).deleteMe()
    for i in range(sheet.texts.count - 1, -1, -1):
        sheet.texts.item(i).deleteMe()


def build_power(b, sheet):
    b.frame(sheet, 'FRAME1', 'ROBOLDO MAIN BOARD  -  1/4  POWER')

    # Battery input ---------------------------------------------------------
    b.text(sheet, ['BATTERY IN: 3S LiPo 11.1 V (Gens Ace 2200 mAh)',
                   'XT60 -> 20 A blade fuse -> main switch -> J1/J2 (off-board harness)',
                   '14 AWG silicone wire soldered into J1/J2'], g(4), g(92))
    j1 = b.place_custom(sheet, 'WIREPAD-2.0MM', 'J1', g(10), g(85), 180, 'BAT+')
    b.stub(sheet, j1, 'P', 'VBAT_IN')
    j2 = b.place_custom(sheet, 'WIREPAD-2.0MM', 'J2', g(10), g(79), 180, 'BAT-')
    b.stub(sheet, j2, 'P', 'GND', supply=True)

    b.two_pin_vertical(sheet, 'Circuit-Protection', 'SMBJ*', '', 'D1', g(22), g(79), 'VBAT_IN', 'GND',
                       tech='15A', bottom_supply=True)
    b.text(sheet, ['D1 SMBJ15A: pad 1 (band)', 'to VBAT_IN. Reverse', 'battery -> D1 conducts', '-> fuse blows'],
           g(14), g(68), size=1.27)
    b.two_pin_vertical(sheet, 'Capacitor', 'C-POL', 'RADIAL-6.3MM-DIA', 'C1', g(28), g(79), 'VBAT', 'GND',
                       value='100uF 25V', top_pin='+', bottom_pin='-', bottom_supply=True)

    # Shunt + INA226 ----------------------------------------------------------
    r1 = b.place(sheet, 'Resistor', 'R', 'CHIP-2512(6332-METRIC)', 'R1', g(40), g(85), 0, '2mR 1% 2W')
    b.stub(sheet, r1, '1', 'VBAT_IN')
    b.stub(sheet, r1, '2', 'VBAT')
    u3 = b.place_custom(sheet, 'INA226', 'U3', g(40), g(66), 0)
    for pin, net in [('IN+', 'VBAT_IN'), ('IN-', 'VBAT'), ('VBUS', 'VBAT'), ('GND', 'GND'),
                     ('VS', '+3.3V'), ('SDA', 'I2C_SDA'), ('SCL', 'I2C_SCL'), ('ALERT', 'BATT_ALERT'),
                     ('A0', '+3.3V'), ('A1', '+3.3V')]:
        b.stub(sheet, u3, pin, net)
    b.two_pin_vertical(sheet, *C0603, 'C3', g(56), g(68), '+3.3V', 'GND', value='100nF',
                       top_supply=True, bottom_supply=True)
    b.two_pin_vertical(sheet, *R0603, 'R2', g(62), g(66), '+3.3V', 'BATT_ALERT', value='10k')
    b.text(sheet, ['U3 INA226: battery voltage and current, I2C address 0x45 (A0 = A1 = VS)',
                   'R1 2 mOhm shunt: CAL = 2560 for Current_LSB = 1 mA (range +/-40 A)',
                   'Route IN+ / IN- as a Kelvin pair from the inner edges of R1\'s pads',
                   'ALERT (open drain, R2 pull-up) -> Pi GPIO27: low-battery interrupt'],
           g(24), g(55))

    # Buck converters (off-board modules) -------------------------------------
    for i, (tag, vout, rail, use) in enumerate([
            ('1', '6.0 V', 'V_SERVO', 'servo rail: 32 servo headers'),
            ('2', '5.1 V', '+5V', 'Pi 5, Nextion display, speaker amp')]):
        y = g(87) - i * g(15)
        n0 = 3 + 4 * i
        b.text(sheet, ['BUCK %s: 300 W DC-DC module (off-board), set to %s' % (tag, vout),
                       'BEFORE connecting it. Output: %s' % use], g(76), y + g(5))
        jin = b.place_custom(sheet, 'WIREPAD-2.0MM', 'J%d' % n0, g(82), y, 0, 'B%s IN+' % tag)
        b.stub(sheet, jin, 'P', 'VBAT')
        jg = b.place_custom(sheet, 'WIREPAD-2.0MM', 'J%d' % (n0 + 1), g(82), y - g(3), 0, 'B%s IN-' % tag)
        b.stub(sheet, jg, 'P', 'GND')
        jo = b.place_custom(sheet, 'WIREPAD-2.0MM', 'J%d' % (n0 + 2), g(98), y, 180, 'B%s OUT+' % tag)
        b.stub(sheet, jo, 'P', rail)
        jog = b.place_custom(sheet, 'WIREPAD-2.0MM', 'J%d' % (n0 + 3), g(98), y - g(3), 180, 'B%s OUT-' % tag)
        b.stub(sheet, jog, 'P', 'GND')

    # Rail indicators, +5V bulk, Pi power out ---------------------------------
    for i, (rn, rv, dn, col, net, lab) in enumerate([
            ('R3', '4.7k', 'D2', 'R', 'VBAT', 'VBAT (red)'),
            ('R4', '2.2k', 'D3', 'Y', 'V_SERVO', '6V servo (yellow)'),
            ('R5', '1.5k', 'D4', 'G', '+5V', '5V (green)')]):
        b.led_chain(sheet, rn, rv, dn, col, g(112 + 10 * i), g(86), net, lab)
    b.two_pin_vertical(sheet, 'Capacitor', 'C-POL', 'RADIAL-6.3MM-DIA', 'C2', g(112), g(58), '+5V', 'GND',
                       value='220uF 10V', top_pin='+', bottom_pin='-', top_supply=True, bottom_supply=True)
    b.two_pin_vertical(sheet, *C0805, 'C4', g(118), g(58), '+5V', 'GND', value='10uF 16V',
                       top_supply=True, bottom_supply=True)
    j11 = b.place(sheet, 'Connector', 'B2P-VH', '', 'J11', g(134), g(58))
    b.stub(sheet, j11, '1', '+5V')
    b.stub(sheet, j11, '2', 'GND')
    b.text(sheet, ['J11 PI 5 POWER (JST-VH, 10 A): to the Pi 5 USB-C', 'through a USB-C power lead, 18 AWG',
                   'Pi config.txt: usb_max_current_enable=1'], g(124), g(66))

    b.text(sheet, ['POWER TREE',
                   'Battery -> J1/J2 -> R1 shunt (U3 measures) -> VBAT',
                   'VBAT -> BUCK 1 (6.0 V) -> V_SERVO: servo headers on sheets 3 and 4',
                   'VBAT -> BUCK 2 (5.1 V) -> +5V: Pi 5 (J11), Nextion (J13), speaker amp (J14)',
                   '+3.3V logic comes from the Pi (J12 pins 1 and 17): PCA9685 x2, INA226',
                   'One common ground: battery, both bucks, Pi and servos'], g(4), g(38))


PI_HEADER = {  # J12 pad -> (Pi 5 header pin, function, net or None)
}
for k in range(1, 21):
    PI_HEADER[k] = 2 * k - 1
    PI_HEADER[20 + k] = 2 * k
PI_NETS = {1: '+3.3V', 3: 'I2C_SDA', 5: 'I2C_SCL', 6: 'GND', 8: 'NEX_RX', 9: 'GND', 10: 'NEX_TX',
           11: 'SERVO_OE', 12: 'I2S_BCLK', 13: 'BATT_ALERT', 14: 'GND', 15: 'AMP_SD', 16: 'STATUS_LED',
           17: '+3.3V', 20: 'GND', 25: 'GND', 30: 'GND', 34: 'GND', 35: 'I2S_LRCLK', 39: 'GND',
           40: 'I2S_DIN'}
PI_FUNC = {1: '3V3', 2: '5V (not used)', 3: 'GPIO2 SDA1', 4: '5V (not used)', 5: 'GPIO3 SCL1', 6: 'GND',
           8: 'GPIO14 TXD0', 9: 'GND', 10: 'GPIO15 RXD0', 11: 'GPIO17', 12: 'GPIO18 PCM_CLK',
           13: 'GPIO27', 14: 'GND', 15: 'GPIO22', 16: 'GPIO23', 17: '3V3', 20: 'GND', 25: 'GND',
           30: 'GND', 34: 'GND', 35: 'GPIO19 PCM_FS', 39: 'GND', 40: 'GPIO21 PCM_DOUT'}


def build_pi(b, sheet):
    b.frame(sheet, 'FRAME2', 'ROBOLDO MAIN BOARD  -  2/4  PI 5 INTERFACE AND PERIPHERALS')
    j12 = b.place(sheet, 'Connector', 'PINHD-2X20', '', 'J12', g(40), g(65))
    unused = []
    for pad in range(1, 41):
        net = PI_NETS.get(PI_HEADER[pad])
        if net:
            b.stub(sheet, j12, str(pad), net, length=g(3))
        else:
            unused.append(str(pad))
    b.no_connect(sheet, j12, unused)
    b.text(sheet, ['J12: 40-way IDC ribbon to the Pi 5 GPIO header (pin 1 to pin 1).',
                   'Left column = Pi odd pins 1-39, right column = Pi even pins 2-40.',
                   'Pi 5 V pins (2, 4) are not connected: the Pi is powered from J11.'], g(20), g(92))
    pins = sorted(PI_NETS)
    b.text(sheet, 'PI 5 HEADER PINS USED (J12 pad = Pi pin: odd pins 1-20, even pins 21-40)', g(4), g(52),
           size=1.778)
    for col, (title, vals) in enumerate([
            ('Pi pin', [str(p) for p in pins]),
            ('Pi function', [PI_FUNC.get(p, '') for p in pins]),
            ('Net on this board', [PI_NETS[p] for p in pins])]):
        x = g(4) + [0, g(5), g(17)][col]
        b.text(sheet, [title] + vals, x, g(49), size=1.524, pitch=2.6)

    b.two_pin_vertical(sheet, *R0603, 'R6', g(64), g(86), '+3.3V', 'SERVO_OE', value='10k')
    b.text(sheet, ['R6 keeps both PCA9685 outputs OFF (OE high)', 'until the Pi drives GPIO17 low'],
           g(56), g(74), size=1.27)
    b.led_chain(sheet, 'R7', '1k', 'D5', 'B', g(76), g(86), 'STATUS_LED', 'status (blue)')

    j13 = b.place(sheet, 'Connector', 'B4B-XH-A', '', 'J13', g(110), g(86))
    for pin, net in [('1', '+5V'), ('2', 'NEX_TX'), ('3', 'NEX_RX'), ('4', 'GND')]:
        b.stub(sheet, j13, pin, net)
    b.text(sheet, ['J13 NEXTION NX4827T043 (head display), JST-XH 4-pin',
                   '1 +5V   2 TX (display -> Pi RXD0)   3 RX (Pi TXD0 -> display)   4 GND',
                   'UART0 on GPIO14/15. Check the colour order of your Nextion lead.'], g(100), g(95))

    j14 = b.place(sheet, 'Connector', 'PINHD-1X7', '', 'J14', g(110), g(64))
    for pin, net in [('1', 'I2S_LRCLK'), ('2', 'I2S_BCLK'), ('3', 'I2S_DIN'), ('5', 'AMP_SD'),
                     ('6', 'GND'), ('7', '+5V')]:
        b.stub(sheet, j14, pin, net)
    b.no_connect(sheet, j14, ['4'])
    b.two_pin_vertical(sheet, *C0805, 'C5', g(92), g(54), '+5V', 'GND', value='10uF 16V')
    b.text(sheet, ['J14 socket for a MAX98357A I2S amplifier module (Adafruit 3006 pin order)',
                   '1 LRC  2 BCLK  3 DIN  4 GAIN (open = 9 dB)  5 SD  6 GND  7 VIN',
                   'Speaker 4-8 Ohm, 3 W, on the module\'s screw terminal',
                   'Pi config.txt: dtoverlay=max98357a,sdmode-pin=22'], g(100), g(76))

    b.text(sheet, ['PLUGS STRAIGHT INTO THE PI 5 (not on this board):',
                   '- RPLiDAR C1: through its USB adapter board -> Pi USB 2.0 port',
                   '- USB microphone -> Pi USB port',
                   '- Camera module -> Pi CAM/DISP connector (22-pin FFC)',
                   '- Samsung tablet SM-X135G: not wired (own battery)'], g(100), g(40))


CHANNELS = {
    'A': ['Neck pan (MG995)', 'Head tilt (MG995)', 'Ear left (SG90)', 'Ear right (SG90)',
          'L shoulder pitch (MG995)', 'L shoulder roll (MG995)', 'L elbow (MG995)', 'L claw (MG90S)',
          'R shoulder pitch (MG995)', 'R shoulder roll (MG995)', 'R elbow (MG995)', 'R claw (MG90S)',
          'spare', 'spare', 'spare', 'spare'],
    'B': ['L leg twist (MG995)', 'L wheel (MG995 360)', 'R leg twist (MG995)', 'R wheel (MG995 360)']
         + ['spare'] * 12,
}


def build_servo(b, sheet, bank):
    a = bank == 'A'
    num = 3 if a else 4
    addr = '0x40' if a else '0x41'
    uname = 'U1' if a else 'U2'
    cbase = 6 if a else 9
    b.frame(sheet, 'FRAME%d' % num, 'ROBOLDO MAIN BOARD  -  %d/4  SERVO DRIVER %s  (PCA9685, I2C %s)'
            % (num, bank, addr))
    ic = b.place(sheet, 'IC_Power-Management', 'PCA9685PW', '_28-TSSOP', uname, g(25), g(65))
    left = [('VDD', '+3.3V'), ('SDA', 'I2C_SDA'), ('SCL', 'I2C_SCL'), ('!OE', 'SERVO_OE'),
            ('EXTCLK', 'GND'), ('VSS', 'GND')]
    left += [('A%d' % i, '+3.3V' if (not a and i == 0) else 'GND') for i in range(6)]
    for pin, net in left:
        b.stub(sheet, ic, pin, net)
    for n in range(16):
        b.stub(sheet, ic, 'LED%d' % n, 'PWM_%s%d' % (bank, n))
    b.two_pin_vertical(sheet, *C0603, 'C%d' % cbase, g(8), g(84), '+3.3V', 'GND', value='100nF',
                       top_supply=True, bottom_supply=True)
    b.two_pin_vertical(sheet, *C0805, 'C%d' % (cbase + 1), g(14), g(84), '+3.3V', 'GND', value='10uF 16V',
                       top_supply=True, bottom_supply=True)
    b.two_pin_vertical(sheet, 'Capacitor', 'C-POL', 'RADIAL-11MM-DIA', 'C%d' % (cbase + 2), g(14), g(44),
                       'V_SERVO', 'GND', value='1000uF 16V', top_pin='+', bottom_pin='-')

    for n in range(16):
        y = g(90 - 4 * n)
        r = b.place(sheet, *R0603, 'R%s%d' % (bank, n), g(50), y, 0, '220R')
        b.stub(sheet, r, '1', 'PWM_%s%d' % (bank, n))
        b.stub(sheet, r, '2', 'SRV_%s%d' % (bank, n))
        col, row = divmod(n, 8)
        hx, hy = g(80 + 42 * col), g(88 - 6 * row)
        h = b.place(sheet, 'Connector', 'PINHD-1X3', '', 'S%s%d' % (bank, n), hx, hy)
        b.stub(sheet, h, '1', 'SRV_%s%d' % (bank, n))
        b.stub(sheet, h, '2', 'V_SERVO')
        b.stub(sheet, h, '3', 'GND')
        b.text(sheet, 'CH%d  %s' % (n, CHANNELS[bank][n]), hx + g(4), hy - 0.9)

    b.text(sheet, ['%s PCA9685PW: 16-channel 12-bit PWM, I2C address %s (%s)'
                   % (uname, addr, 'A0-A5 = GND' if a else 'A0 = 3V3, A1-A5 = GND'),
                   '!OE is pulled high by R6 (sheet 2): outputs stay off until the Pi drives GPIO17 low',
                   'Servo PWM 50 Hz, 0.5-2.5 ms pulses. 220 Ohm series resistors protect the outputs',
                   'Servo plug: 1 = signal (orange), 2 = V_SERVO 6.0 V (red), 3 = GND (brown)'],
           g(4), g(20))
