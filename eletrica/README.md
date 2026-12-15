# Projeto Elétrico & Diagramas de Ligação

Documentação completa: [`docs/hardware/electrical-modeling.md`](../docs/hardware/electrical-modeling.md).

| Pasta | Conteúdo |
|---|---|
| `tools/` | Scripts Python que reconstroem o esquemático (`roboldo_sch.py`) e a placa (`roboldo_pcb.py`) no Fusion, ajustes do corpo para a placa (`roboldo_body.py`), regras DRC da JLCPCB (`roboldo_jlc.dru`) e o cálculo do balanço energético (`energy_balance.py`) |
| `lbr/` | `Roboldo.lbr`: peças que faltam nas bibliotecas do Fusion (INA226, ilhas para fio), gerada por `tools/makelib.py` |

## Como usar os scripts no Fusion

Os scripts rodam dentro do Fusion (API `adsk.electron`), com o documento `Power System` aberto:

```python
import sys, importlib
sys.path.insert(0, r'<caminho do repositório>/eletrica/tools')
import roboldo_sch as R; importlib.reload(R)
```

A ordem das chamadas de cada script está na sua docstring. O balanço energético roda fora do Fusion:

```sh
python eletrica/tools/energy_balance.py
```
