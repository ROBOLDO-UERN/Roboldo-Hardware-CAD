"""Roboldo FullBody edits for the 72 x 100 mm main board (run inside Fusion through the MCP script tool).

FullBody coordinates = board coordinates + (-120, -52) mm; the board sits at z 110 on 6 mm standoffs
over the electronics deck (z 100..104). Fusion's API works in cm, so every mm value goes through cm().

Usage, with FullBody's own tab the active document (B.fullbody_tab(app) finds it; a FullBody that an open
assembly such as Main loads is a second, non-top-level document of the same name, and Fusion will not save
edits made there on their own):
    import roboldo_body as B
    B.standoffs(des); B.holes(des); B.nut_traps(des)   # PCA9685 module geometry -> the 5 board holes
    B.zip_slots(des)                                    # 3 x 6 mm slots, two straps per 300 W buck
    B.refs(des)                                         # REF bodies: board + both bucks
    B.check(des)                                        # health, interference and spot checks
Each step edits its sketch, points its extrude at the sketch's new profiles and puts the timeline
marker back where it was: it sits in front of an older, rolled-back Extrude26 that must stay rolled back.
"""
import math
import adsk.core
import adsk.fusion
import roboldo_pcb as P

OX, OY = -120.0, -52.0                                   # board origin in FullBody
BOARD_HOLES = [(x + OX, y + OY) for x, y in P.HOLES]     # (-116,-48) (-52,-48) (-52,-16) (-116,34) (-52,34)
PI_SIDE_X = -45.0                # module / board geometry lies left of this x; the Pi's geometry right of it
STANDOFF_R, HOLE_R, HEX_AF = 3.2, 1.4, 5.4               # same sizes as the PCA9685 standoffs they replace

# Zip-tie slots: 3 mm (x) by 6 mm (y), 1 mm off each end of a 60 mm buck; two straps per buck.
SLOT_X = [(54.0, 57.0), (119.0, 122.0), (-57.0, -54.0), (-122.0, -119.0)]
SLOT_Y = [(-32.0, -26.0), (1.0, 7.0)]

BASE = 'V2_Reference_parts_do_not_print'
OLD_REFS = ['REF_PCA9685_16ch', 'REF_UBEC_6V_10A_placeholder', 'REF_Buck_5V_5A_Pi_placeholder']
NEW_REFS = [  # name, (x, y, z) min, (x, y, z) max in mm
    ('REF_Main_PCB_72x100', (OX, OY, 110.0), (OX + P.W, OY + P.H, 111.6)),
    ('REF_Buck_300W_6V0_servos', (58.0, -40.0, 70.0), (118.0, 13.0, 100.0)),
    ('REF_Buck_300W_5V1_Pi', (-118.0, -40.0, 70.0), (-58.0, 13.0, 100.0)),
]
RENAME = {'PCA': 'PCB'}          # Sk_V2_Pi5_PCA_* / V2_Pi5_PCA_* -> *_PCB_* once edited


def cm(v):
    return v / 10.0


def p3(sk, x, y):
    """Sketch point for the world point (x, y, 0) given in mm."""
    return sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), cm(y), 0))


def world_x(sk, sp):
    return sk.sketchToModelSpace(sp.geometry).x * 10.0


def pair(des, key):
    """(sketch, extrude) of one Pi5/board step, by its new or its old name."""
    root = des.rootComponent
    for tag in ('PCB', 'PCA'):
        sk = root.sketches.itemByName('Sk_V2_Pi5_%s_%s' % (tag, key))
        if sk:
            return sk, root.features.extrudeFeatures.itemByName('V2_Pi5_%s_%s' % (tag, key))
    raise KeyError(key)


def fullbody_tab(app):
    """FullBody's own (top-level) document. A FullBody loaded by an open assembly is a second document of
    the same name; its documentReferences raises ("non-top-level document")."""
    hits = []
    for d in app.documents:
        if d.name == 'FullBody' and d.objectType.endswith('FusionDocument'):
            try:
                d.documentReferences
            except RuntimeError:
                continue
            hits.append(d)
    assert len(hits) == 1, 'FullBody tabs open: %d' % len(hits)
    return hits[0]


def edit(des, sk, feat, rebuild, old=None, bodies=None):
    """Roll back to the extrude, rebuild its sketch, give it the new profiles, restore the marker.

    old(sk), if given, lists curves deleted only after the extrude has its new profiles. It is needed
    when no curve of the extrude's current profile survives: the extrude then refuses new profiles
    ("InternalValidationError : curProfile"). A script that raises is undone as a whole by the MCP tool.
    New profiles reset the extrude's participant bodies to every body it touches, so the old list (or
    bodies(des), if given) is put back before the marker returns and the timeline recomputes.
    """
    tl = des.timeline
    keep = tl.markerPosition
    feat.timelineObject.rollTo(True)
    parts = bodies(des) if bodies else list(feat.participantBodies or [])
    stale = old(sk) if old else []
    tokens = {c.entityToken for c in stale}
    rebuild(sk)
    profs = adsk.core.ObjectCollection.create()
    for i in range(sk.profiles.count):
        pr = sk.profiles.item(i)
        if not any(pc.sketchEntity.entityToken in tokens for lp in pr.profileLoops for pc in lp.profileCurves):
            profs.add(pr)
    feat.profile = profs
    for c in stale:
        c.deleteMe()
    if parts:
        feat.participantBodies = parts
    tl.markerPosition = keep
    for o in (sk, feat):
        for old, new in RENAME.items():
            o.name = o.name.replace('_%s_' % old, '_%s_' % new)
    return profs.count


def _circles(r):
    def rebuild(sk):
        cs = sk.sketchCurves.sketchCircles
        for c in [cs.item(i) for i in range(cs.count)]:
            if world_x(sk, c.centerSketchPoint) < PI_SIDE_X:
                c.deleteMe()
        for x, y in BOARD_HOLES:
            cs.addByCenterRadius(p3(sk, x, y), cm(r))
    return rebuild


def hexagon(sk, x, y, af):
    """Hexagon with flats top and bottom (corners on +-x), like the existing nut traps."""
    rr = af / 2.0 / math.cos(math.radians(30))
    pts = [p3(sk, x + rr * math.cos(math.radians(60 * k)), y + rr * math.sin(math.radians(60 * k))) for k in range(6)]
    lines = sk.sketchCurves.sketchLines
    first = prev = lines.addByTwoPoints(pts[0], pts[1])
    for k in range(2, 6):
        prev = lines.addByTwoPoints(prev.endSketchPoint, pts[k])
    lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)


def _hexes(sk):
    ls = sk.sketchCurves.sketchLines
    for l in [ls.item(i) for i in range(ls.count)]:
        if max(world_x(sk, l.startSketchPoint), world_x(sk, l.endSketchPoint)) < PI_SIDE_X:
            l.deleteMe()
    for x, y in BOARD_HOLES:
        hexagon(sk, x, y, HEX_AF)


def _all_lines(sk):
    ls = sk.sketchCurves.sketchLines
    return [ls.item(i) for i in range(ls.count)]


def _slots(sk):
    ls = sk.sketchCurves.sketchLines
    for x1, x2 in SLOT_X:
        for y1, y2 in SLOT_Y:
            ls.addTwoPointRectangle(p3(sk, x1, y1), p3(sk, x2, y2))


def _front(des):
    return [des.rootComponent.bRepBodies.itemByName('Body_v2_FRONT_body')]


def standoffs(des):
    """The join keeps only the printed body as participant. With its default participants it also held
    REF_RaspberryPi5_ActiveCooler (which touches the standoffs at z 110) and, once recomputed, merged
    that REF into Body_v2_FRONT_body."""
    sk, f = pair(des, 'standoffs')
    return edit(des, sk, f, _circles(STANDOFF_R), bodies=_front)


def holes(des):
    sk, f = pair(des, 'holes')
    return edit(des, sk, f, _circles(HOLE_R))


def nut_traps(des):
    sk, f = pair(des, 'nut_traps')
    return edit(des, sk, f, _hexes)


def zip_slots(des):
    root = des.rootComponent
    sk = root.sketches.itemByName('Sk_V2_Power_ziptie_slots')
    f = root.features.extrudeFeatures.itemByName('V2_Power_ziptie_slots')
    return edit(des, sk, f, _slots, old=_all_lines)   # old and new slots don't overlap


def box(lo, hi):
    c = adsk.core.Point3D.create(*[cm((a + b) / 2.0) for a, b in zip(lo, hi)])
    obb = adsk.core.OrientedBoundingBox3D.create(
        c, adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
        cm(hi[0] - lo[0]), cm(hi[1] - lo[1]), cm(hi[2] - lo[2]))
    return adsk.fusion.TemporaryBRepManager.get().createBox(obb)


def _names(bf):
    return {bf.bodies.item(i).name for i in range(bf.bodies.count)}


def _edit_base(des, change, want):
    """Run change(root, bf) inside the REF base feature's edit and require its bodies to equal `want`.

    Raising makes the MCP tool undo the whole script, so a wrong delete never sticks. Body names inside
    the edit can differ from the names at the end of the timeline: rename inside the edit.
    """
    root = des.rootComponent
    bf = root.features.baseFeatures.itemByName(BASE)
    keep = des.timeline.markerPosition
    bf.startEdit()
    try:
        change(root, bf)
    finally:
        bf.finishEdit()
    des.timeline.markerPosition = keep
    got = _names(bf)
    extra, missing = got - want, want - got
    if len(extra) == 1 and len(missing) == 1:
        # A body added inside the edit may keep its default name (seen when reusing a deleted body's
        # name): name it now, outside the edit.
        [b for b in (bf.bodies.item(i) for i in range(bf.bodies.count)) if b.name in extra][0].name = missing.pop()
        got = _names(bf)
    if got != want:
        raise RuntimeError('REF bodies: missing %s, extra %s' % (sorted(want - got), sorted(got - want)))
    return sorted(got)


def refs(des):
    """Swap the PCA9685 module and the old buck placeholders for the board and the two 300 W bucks."""
    bf = des.rootComponent.features.baseFeatures.itemByName(BASE)
    new_names = {n for n, _, _ in NEW_REFS}
    before = _names(bf)

    def change(root, bf):
        for n in sorted((set(OLD_REFS) | new_names) & before):
            hits = [bf.bodies.item(i) for i in range(bf.bodies.count) if bf.bodies.item(i).name == n]
            assert len(hits) == 1, (n, len(hits))
            hits[0].deleteMe()
        for name, lo, hi in NEW_REFS:
            root.bRepBodies.add(box(lo, hi), bf).name = name
    return _edit_base(des, change, (before - set(OLD_REFS)) | new_names)


def restore(des, body, name):
    """Add a copy of `body` (from any open document, same coordinates) to the REF base feature as `name`."""
    bf = des.rootComponent.features.baseFeatures.itemByName(BASE)
    before = _names(bf)
    assert name not in before, name

    def change(root, bf):
        root.bRepBodies.add(adsk.fusion.TemporaryBRepManager.get().copy(body), bf).name = name
    return _edit_base(des, change, before | {name})


def check(des):
    """Feature health, REF interference with the printed body, and point checks of the new geometry."""
    root = des.rootComponent
    tl = des.timeline
    out = {'marker': tl.markerPosition, 'count': tl.count, 'unhealthy': []}
    for i in range(tl.markerPosition):
        it = tl.item(i)
        if it.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            out['unhealthy'].append((i, it.name, it.errorOrWarningMessage))
    body = root.bRepBodies.itemByName('Body_v2_FRONT_body')
    tb = adsk.fusion.TemporaryBRepManager.get()
    clash = {}
    for name, _, _ in NEW_REFS:
        a = tb.copy(body)
        tb.booleanOperation(a, tb.copy(root.bRepBodies.itemByName(name)), adsk.fusion.BooleanTypes.IntersectionBooleanType)
        clash[name] = round(a.volume * 1000.0, 3)     # cm^3 -> mm^3
    out['ref_overlap_mm3'] = clash
    inside = adsk.fusion.PointContainment.PointInsidePointContainment

    def solid(x, y, z):
        return body.pointContainment(adsk.core.Point3D.create(cm(x), cm(y), cm(z))) == inside
    out['standoff_wall'] = [solid(x + 2.3, y, 107) for x, y in BOARD_HOLES]          # all True
    out['screw_hole'] = [solid(x, y, 107) or solid(x, y, 102) for x, y in BOARD_HOLES]  # all False
    out['nut_trap'] = [solid(x + 2.0, y, 101) for x, y in BOARD_HOLES]               # all False
    out['old_pca_standoff'] = [solid(x, y, 107) for x, y in ((-108.9, -46.9), (-52.9, -27.9))]  # all False
    out['slot_open'] = [solid((x1 + x2) / 2, (y1 + y2) / 2, 102) for x1, x2 in SLOT_X for y1, y2 in SLOT_Y]  # False
    out['old_slot_filled'] = [solid(x, y, 102) for x, y in ((97, -33.5), (-68, 3.5))]  # True
    return out
