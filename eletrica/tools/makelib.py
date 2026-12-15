"""Build Roboldo.lbr: parts the stock Fusion libraries lack (INA226, wire solder pads).

Run:  python -I makelib.py <output.lbr>
Layers are copied from a stock Fusion library so the file matches Fusion's layer set.
"""
import copy, glob, os, sys
import xml.etree.ElementTree as ET

FUSION_LIBS = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Autodesk', 'webdeploy', 'production')


def stock_layers():
    path = glob.glob(os.path.join(FUSION_LIBS, '*', 'Applications', 'Electron', '**', 'Resistor.lbr'), recursive=True)[0]
    return copy.deepcopy(ET.parse(path).getroot().find('drawing/layers'))


def f(v):
    return ('%.4f' % v).rstrip('0').rstrip('.')


def sub(parent, tag, text=None, **attrs):
    e = ET.SubElement(parent, tag, {k.rstrip('_'): (f(v) if isinstance(v, float) else str(v)) for k, v in attrs.items()})
    if text is not None:
        e.text = text
    return e


def rect(parent, x1, y1, x2, y2, layer, width=0.254):
    for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        sub(parent, 'wire', x1=float(a), y1=float(b), x2=float(c), y2=float(d), width=width, layer=layer)


# ---------------------------------------------------------------- INA226 ----
# TI INA226, VSSOP-10 (DGS). Pin 1..5 bottom row left to right, 6..10 top row right to left.
INA226_PADS = {'1': 'A1', '2': 'A0', '3': 'ALERT', '4': 'SDA', '5': 'SCL',
               '6': 'VS', '7': 'GND', '8': 'VBUS', '9': 'IN-', '10': 'IN+'}


def ina226_package(pkgs):
    p = sub(pkgs, 'package', name='VSSOP-10')
    sub(p, 'description', 'VSSOP-10 (TI DGS), 0.5 mm pitch, 3 x 3 mm body. Pads 0.30 x 1.45 mm, rows 4.40 mm apart.')
    pitch, row = 0.5, 2.2
    for i in range(5):
        x = -1.0 + i * pitch
        sub(p, 'smd', name=str(i + 1), x=x, y=-row, dx=0.3, dy=1.45, layer=1)
        sub(p, 'smd', name=str(10 - i), x=x, y=row, dx=0.3, dy=1.45, layer=1)
    rect(p, -1.5, -1.5, 1.5, 1.5, 51, 0.1)                      # body on tDocu
    for x in (-1.5, 1.5):                                         # silk sides, clear of pads
        sub(p, 'wire', x1=x, y1=-1.3, x2=x, y2=1.3, width=0.15, layer=21)
    sub(p, 'circle', x=-1.9, y=-2.6, radius=0.15, width=0.3, layer=21)   # pin 1 dot
    sub(p, 'text', '>NAME', x=-1.6, y=3.2, size=0.8, layer=25)
    sub(p, 'text', '>VALUE', x=-1.6, y=-4.0, size=0.8, layer=27)


def ina226_symbol(syms):
    s = sub(syms, 'symbol', name='INA226')
    rect(s, -10.16, -10.16, 10.16, 12.7, 94)
    left = [('IN+', 10.16, 'in'), ('IN-', 7.62, 'in'), ('VBUS', 2.54, 'in'), ('GND', -7.62, 'pwr')]
    right = [('VS', 10.16, 'pwr'), ('SDA', 5.08, 'io'), ('SCL', 2.54, 'in'), ('ALERT', -2.54, 'oc'),
             ('A0', -5.08, 'in'), ('A1', -7.62, 'in')]
    for name, y, d in left:
        sub(s, 'pin', name=name, x=-15.24, y=y, length='middle', direction=d)
    for name, y, d in right:
        sub(s, 'pin', name=name, x=15.24, y=y, length='middle', direction=d, rot='R180')
    sub(s, 'text', '>NAME', x=-10.16, y=13.97, size=1.778, layer=95)
    sub(s, 'text', '>VALUE', x=-10.16, y=-12.7, size=1.778, layer=96)


def ina226_deviceset(dss):
    ds = sub(dss, 'deviceset', name='INA226', prefix='U')
    sub(ds, 'description', 'INA226 36 V, 16-bit I2C current/power monitor with alert (TI). '
        'I2C address set by A1/A0: GND/GND 0x40 ... VS/VS 0x45.')
    g = sub(ds, 'gates')
    sub(g, 'gate', name='G$1', symbol='INA226', x=0.0, y=0.0)
    dv = sub(sub(ds, 'devices'), 'device', name='', package='VSSOP-10')
    cn = sub(dv, 'connects')
    for pad, pin in sorted(INA226_PADS.items(), key=lambda kv: int(kv[0])):
        sub(cn, 'connect', gate='G$1', pin=pin, pad=pad)
    t = sub(sub(dv, 'technologies'), 'technology', name='')
    sub(t, 'attribute', name='MPN', value='INA226AIDGSR')
    sub(t, 'attribute', name='MANUFACTURER', value='Texas Instruments')


# --------------------------------------------------------------- WIREPAD ----
# Plated hole for soldering a power wire straight into the board (drone PDB style).
WIREPADS = [('2.0MM', 2.0, 4.2, '14-16 AWG silicone wire (battery, buck converters, servo rail)'),
            ('1.4MM', 1.4, 3.0, '18-20 AWG wire')]


def wirepad_packages(pkgs):
    for name, drill, dia, use in WIREPADS:
        p = sub(pkgs, 'package', name='WIREPAD-' + name)
        sub(p, 'description', 'Wire solder pad, drill %s mm, pad %s mm: %s.' % (f(drill), f(dia), use))
        sub(p, 'pad', name='P', x=0.0, y=0.0, drill=drill, diameter=dia)
        sub(p, 'circle', x=0.0, y=0.0, radius=dia / 2 + 0.4, width=0.2, layer=21)
        sub(p, 'text', '>NAME', x=-dia / 2, y=dia / 2 + 0.8, size=1.0, layer=25)


def wirepad_symbol(syms):
    s = sub(syms, 'symbol', name='WIREPAD')
    sub(s, 'circle', x=1.27, y=0.0, radius=1.27, width=0.254, layer=94)
    sub(s, 'pin', name='P', x=-2.54, y=0.0, length='short', direction='pas', visible='off')
    sub(s, 'text', '>NAME', x=3.302, y=0.508, size=1.778, layer=95)
    sub(s, 'text', '>VALUE', x=3.302, y=-2.286, size=1.778, layer=96)


def wirepad_deviceset(dss):
    ds = sub(dss, 'deviceset', name='WIREPAD', prefix='J', uservalue='yes')
    sub(ds, 'description', 'Wire solder pad: a plated hole that a power wire is soldered into.')
    sub(sub(ds, 'gates'), 'gate', name='G$1', symbol='WIREPAD', x=0.0, y=0.0)
    devs = sub(ds, 'devices')
    for name, *_ in WIREPADS:
        dv = sub(devs, 'device', name='-' + name, package='WIREPAD-' + name)
        sub(sub(dv, 'connects'), 'connect', gate='G$1', pin='P', pad='P')
        sub(sub(dv, 'technologies'), 'technology', name='')


def build(out):
    E = ET.Element('eagle', version='9.7.0')
    dr = sub(E, 'drawing')
    st = sub(dr, 'settings')
    sub(st, 'setting', alwaysvectorfont='no')
    sub(st, 'setting', verticaltext='up')
    sub(dr, 'grid', distance='0.1', unitdist='inch', unit='inch', style='lines', multiple='1',
        display='no', altdistance='0.01', altunitdist='inch', altunit='inch')
    dr.append(stock_layers())
    L = sub(dr, 'library')
    sub(L, 'description', 'Roboldo robot: parts missing from the stock Fusion libraries.')
    pk, sy, dss = sub(L, 'packages'), sub(L, 'symbols'), sub(L, 'devicesets')
    ina226_package(pk); wirepad_packages(pk)
    ina226_symbol(sy); wirepad_symbol(sy)
    ina226_deviceset(dss); wirepad_deviceset(dss)
    ET.indent(E)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'wb') as fh:
        fh.write(b'<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE eagle SYSTEM "eagle.dtd">\n')
        fh.write(ET.tostring(E, encoding='utf-8'))
    print('wrote', out)


if __name__ == '__main__':
    build(sys.argv[1])
