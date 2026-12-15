# Modelagem elétrica do Roboldo

Documento principal da issue [#1](https://github.com/ROBOLDO-UERN/Roboldo-Hardware-CAD/issues/1) — modelagem elétrica, dimensionamento de energia e diagrama de ligações.

**Arquitetura:** Raspberry Pi 5 + 2× PCA9685 (32 canais de servo). Ela substitui a versão anterior com dois ESP32 e display DWIN; o motivo e as mudanças estão no [comentário de atualização da issue](https://github.com/ROBOLDO-UERN/Roboldo-Hardware-CAD/issues/1#issuecomment-7718139373).

## Resumo

| | |
|---|---|
| Bateria | LiPo 3S 2200 mAh (11,1 V, 24,4 Wh), fusível de 20 A, chave geral |
| Barramentos | **6,0 V** servos (buck 300 W) · **5,1 V** lógica (buck 300 W) · **3,3 V** do Pi |
| Controle | Raspberry Pi 5; PCA9685 em 0x40 (cabeça e braços) e 0x41 (pernas e rodas); INA226 em 0x45 (bateria) |
| Periféricos | Nextion NX4827T043 (UART), amplificador I2S MAX98357A, RPLiDAR C1 (USB), microfone USB, câmera Pi |
| Atuadores | 16 servos: 10× MG995, 2× MG995 360°, 2× SG90, 2× MG90S (16 canais livres) |
| Placa principal | 72 × 100 mm, 2 camadas, 2 oz, regras JLCPCB |
| Autonomia estimada | ~40 min em interação, ~20 min dançando, ~55 min em repouso |
| Parada de emergência | Botão NF + relé de 40 A cortando o buck dos servos; Pi e display continuam ligados |

## Documentos

| Critério da issue | Documento |
|---|---|
| 1. Diagrama de blocos da distribuição de energia e barramentos | [diagrama-de-blocos.md](diagrama-de-blocos.md) |
| 2. Esquema elétrico detalhado e pinout completo | [ligacoes-e-pinagem.md](ligacoes-e-pinagem.md) (esquemático em [img/](img/)) |
| 3. Memorial de cálculo do balanço energético e autonomia | [balanco-energetico.md](balanco-energetico.md) |
| 4. Proteção elétrica e parada de emergência física | [protecao-e-estop.md](protecao-e-estop.md) |
| 5. Lista de materiais elétricos (BOM) | [BOM-eletrica.md](BOM-eletrica.md) |
| 6. Documentação e arquivos de projeto no repositório | Este documento + [`eletrica/`](../../eletrica/) |

## Arquivos de projeto

O projeto nativo está no Fusion (projeto *Roboldo Construction*, pasta `004 - Eletrical`, documento `Power System`: esquemático v4, placa v1). O repositório guarda o que permite reconstruí-lo e revisá-lo:

| Arquivo | Função |
|---|---|
| [`eletrica/tools/roboldo_sch.py`](../../eletrica/tools/roboldo_sch.py) | Reconstrói as 4 folhas do esquemático no Fusion (API `adsk.electron`) |
| [`eletrica/tools/roboldo_pcb.py`](../../eletrica/tools/roboldo_pcb.py) | Reconstrói a placa: posicionamento, trilhas, planos de terra, serigrafia e DRC |
| [`eletrica/tools/roboldo_body.py`](../../eletrica/tools/roboldo_body.py) | Ajustes no corpo (FullBody) para a placa: espaçadores, furos, alojamentos de porca, rasgos de abraçadeira |
| [`eletrica/tools/makelib.py`](../../eletrica/tools/makelib.py) → [`eletrica/lbr/Roboldo.lbr`](../../eletrica/lbr/Roboldo.lbr) | Biblioteca de peças que faltam no Fusion (INA226, ilhas para fio) |
| [`eletrica/tools/roboldo_jlc.dru`](../../eletrica/tools/roboldo_jlc.dru) | Regras de projeto (DRC) da JLCPCB |
| [`eletrica/tools/energy_balance.py`](../../eletrica/tools/energy_balance.py) | Gera as tabelas do balanço energético |

## Pendências (fora desta issue)

- Gerbers, BOM com códigos LCSC e arquivo de posicionamento (CPL) para fabricar e montar a placa na JLCPCB.
- Medir as correntes reais com o INA226 e atualizar as estimativas (`EST`) do balanço energético.
- Posição de montagem do RPLiDAR C1 no corpo.
- Carregamento e auto-docking, e sensores IMU/proximidade: fora do escopo desta versão; abrir issues próprias se a equipe quiser.
