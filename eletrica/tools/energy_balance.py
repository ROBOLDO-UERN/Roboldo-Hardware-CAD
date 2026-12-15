"""Roboldo energy balance (criterion 3 of ROBOLDO-UERN/Roboldo-Hardware-CAD#1).

Run:  python eletrica/tools/energy_balance.py
Prints the Markdown tables (Portuguese) used in docs/hardware/balanco-energetico.md. Every current is an input below: change it and run again.
Currents are in amperes at the rail voltage. 'src' says where the number comes from:
  DS  = manufacturer data       EST = estimate, to be measured on the real robot
"""

V_SERVO, V_LOGIC = 6.0, 5.1
BATT_MAH, BATT_V_NOM, BATT_V_LOW, BATT_USABLE = 2200, 11.1, 9.9, 0.80   # 3S; stop at 3.3 V/cell
ETA = 0.90                     # buck efficiency (EST: typical for 300 W modules at these loads)
BUCK_A_MAX = 20.0              # "300W 20A" module rating
FUSE_A = 20.0

SCEN = ['repouso', 'interacao', 'danca', 'pico']
SCEN_PT = {'repouso': 'Repouso (servos travados, IA ociosa)',
           'interacao': 'Interação (fala, cabeça e gestos)',
           'danca': 'Dança (tudo em movimento)',
           'pico': 'Pico de projeto (todos no máximo de giro)'}

# Servo types at 6 V: (idle, moving average, moving max, stall)
MG995 = dict(idle=0.01, move=0.60, run_max=0.90, stall=2.5, src='DS: 0,5-0,9 A girando, 2,5 A travado (6 V)')
MG995C = dict(MG995, src='DS: igual ao MG995 (versão 360°)')
SG90 = dict(idle=0.01, move=0.20, run_max=0.30, stall=0.75, src='EST: medições típicas do SG90')
MG90S = dict(idle=0.01, move=0.25, run_max=0.40, stall=0.80, src='EST: medições típicas do MG90S')

# name, qty, type, holding current against gravity (EST), duty in motion per scenario
SERVOS = [
    ('Pescoço (giro)',        1, MG995,  0.02, dict(repouso=0, interacao=0.30, danca=0.8, pico=1)),
    ('Cabeça (inclinação)',   1, MG995,  0.20, dict(repouso=0, interacao=0.30, danca=0.8, pico=1)),
    ('Orelhas',               2, SG90,   0.01, dict(repouso=0, interacao=0.20, danca=0.8, pico=1)),
    ('Ombro pitch',           2, MG995,  0.40, dict(repouso=0, interacao=0.20, danca=0.8, pico=1)),
    ('Ombro roll',            2, MG995,  0.15, dict(repouso=0, interacao=0.20, danca=0.8, pico=1)),
    ('Cotovelo',              2, MG995,  0.20, dict(repouso=0, interacao=0.20, danca=0.8, pico=1)),
    ('Garra',                 2, MG90S,  0.05, dict(repouso=0, interacao=0.10, danca=0.5, pico=1)),
    ('Perna (giro do pé)',    2, MG995,  0.05, dict(repouso=0, interacao=0.05, danca=0.8, pico=1)),
    ('Roda (MG995 360°)',     2, MG995C, 0.00, dict(repouso=0, interacao=0.05, danca=0.8, pico=1)),
]

# 5.1 V loads: name, current per scenario, source
LOGIC = [
    ('Raspberry Pi 5 (placa)', dict(repouso=0.55, interacao=0.90, danca=1.10, pico=1.60),
     'DS/EST: ~2,7 W ocioso, ~8 W em carga máxima'),
    ('RPLiDAR C1 (USB)', dict(repouso=0.25, interacao=0.25, danca=0.25, pico=0.60),
     'EST: partida do motor no pico; conferir datasheet'),
    ('Câmera Pi (CSI)', dict(repouso=0.15, interacao=0.15, danca=0.15, pico=0.25), 'EST'),
    ('Microfone USB', dict(repouso=0.05, interacao=0.05, danca=0.05, pico=0.10), 'EST'),
    ('Nextion NX4827T043', dict(repouso=0.25, interacao=0.25, danca=0.25, pico=0.30),
     'DS: ~250 mA com brilho máximo'),
    ('Amplificador MAX98357A + alto-falante 3 W', dict(repouso=0.01, interacao=0.10, danca=0.40, pico=0.75),
     'DS: 3,2 W em 4 Ω, ~92 % de eficiência'),
    ('Lógica da placa (2× PCA9685, INA226, LEDs)', dict(repouso=0.04, interacao=0.04, danca=0.04, pico=0.04),
     'DS: < 10 mA por CI + LEDs'),
]


def servo_current(t, hold, duty, scen):
    if scen == 'pico':
        return t['run_max']
    return hold * (1 - duty) + t['move'] * duty + t['idle']


def fmt(x, d=2):
    return (('%.' + str(d) + 'f') % x).replace('.', ',')


def main():
    out = []
    p = out.append
    tot_servo = {s: 0.0 for s in SCEN}
    p('### Barramento de 6,0 V (servos, buck 1)\n')
    p('| Servo | Qtd | ' + ' | '.join(SCEN_PT[s].split(' (')[0] for s in SCEN) + ' | Travado | Fonte |')
    p('|---|---:|' + '---:|' * (len(SCEN) + 1) + '---|')
    stall_total = 0.0
    for name, q, t, hold, duty in SERVOS:
        row = []
        for s in SCEN:
            i = q * servo_current(t, hold, duty[s], s)
            tot_servo[s] += i
            row.append(fmt(i))
        stall_total += q * t['stall']
        p('| %s | %d | %s | %s | %s |' % (name, q, ' | '.join(row), fmt(q * t['stall'], 1), t['src']))
    p('| **Total (A)** | **16** | %s | **%s** | |' % (
        ' | '.join('**%s**' % fmt(tot_servo[s]) for s in SCEN), fmt(stall_total, 1)))
    p('| **Potência (W)** | | %s | **%s** | |\n' % (
        ' | '.join('**%s**' % fmt(tot_servo[s] * V_SERVO, 1) for s in SCEN), fmt(stall_total * V_SERVO, 0)))

    tot_logic = {s: 0.0 for s in SCEN}
    p('### Barramento de 5,1 V (lógica, buck 2)\n')
    p('| Carga | ' + ' | '.join(SCEN_PT[s].split(' (')[0] for s in SCEN) + ' | Fonte |')
    p('|---|' + '---:|' * len(SCEN) + '---|')
    for name, cur, src in LOGIC:
        for s in SCEN:
            tot_logic[s] += cur[s]
        p('| %s | %s | %s |' % (name, ' | '.join(fmt(cur[s]) for s in SCEN), src))
    p('| **Total (A)** | %s | |' % ' | '.join('**%s**' % fmt(tot_logic[s]) for s in SCEN))
    p('| **Potência (W)** | %s | |\n' % ' | '.join('**%s**' % fmt(tot_logic[s] * V_LOGIC, 1) for s in SCEN))

    e_nom = BATT_MAH / 1000 * BATT_V_NOM
    e_use = e_nom * BATT_USABLE
    p('### Bateria e autonomia\n')
    p('Bateria: LiPo 3S %d mAh, %s V nominal = **%s Wh**; utilizável (%d %%, corte em 3,3 V/célula) = '
      '**%s Wh**. Eficiência dos bucks: %d %%.\n' % (BATT_MAH, fmt(BATT_V_NOM, 1), fmt(e_nom, 1),
                                                     BATT_USABLE * 100, fmt(e_use, 1), ETA * 100))
    p('| Cenário | Servos (W) | Lógica (W) | Na bateria (W) | Corrente na bateria (A, 11,1 V / 9,9 V) | Autonomia |')
    p('|---|---:|---:|---:|---:|---:|')
    res = {}
    for s in SCEN:
        ps, pl = tot_servo[s] * V_SERVO, tot_logic[s] * V_LOGIC
        pb = (ps + pl) / ETA
        hrs = e_use / pb
        res[s] = (ps, pl, pb)
        p('| %s | %s | %s | %s | %s / %s | %s |' % (
            SCEN_PT[s], fmt(ps, 1), fmt(pl, 1), fmt(pb, 1), fmt(pb / BATT_V_NOM, 1), fmt(pb / BATT_V_LOW, 1),
            ('%d min' % round(hrs * 60)) if s != 'pico' else '(transitório)'))
    p('')

    p('### Verificação dos componentes\n')
    i1, i2 = tot_servo['pico'], tot_logic['pico']
    ib = res['pico'][2] / BATT_V_LOW
    p('| Item | Exigido no pico | Capacidade | Folga |')
    p('|---|---:|---:|---:|')
    p('| Buck 1, 6,0 V | %s A | %s A | %d %% |' % (fmt(i1, 1), fmt(BUCK_A_MAX, 0), round((1 - i1 / BUCK_A_MAX) * 100)))
    p('| Buck 2, 5,1 V | %s A | %s A | %d %% |' % (fmt(i2, 1), fmt(BUCK_A_MAX, 0), round((1 - i2 / BUCK_A_MAX) * 100)))
    p('| Fusível da bateria (bateria a 9,9 V) | %s A | %s A | %d %% |' % (fmt(ib, 1), fmt(FUSE_A, 0),
                                                                       round((1 - ib / FUSE_A) * 100)))
    p('| Conector J11 do Pi (JST-VH) | %s A | 10 A | %d %% |' % (fmt(i2, 1), round((1 - i2 / 10) * 100)))
    p('| Todos os servos travados (falha) | %s A | %s A | **excede** |\n' % (fmt(stall_total, 1),
                                                                           fmt(BUCK_A_MAX, 0)))
    print('\n'.join(out))


if __name__ == '__main__':
    main()
