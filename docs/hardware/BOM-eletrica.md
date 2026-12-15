# Lista de materiais elétricos (BOM) — Roboldo

Critério 5 da issue [#1](https://github.com/ROBOLDO-UERN/Roboldo-Hardware-CAD/issues/1). Arquitetura: Raspberry Pi 5 + 2× PCA9685. Substitui a parte eletrônica do `docs/BOM.md` antigo, que listava 2× ESP32, display DWIN e sensores de toque TTP223; esses itens saíram do projeto.

Coluna **Status**: `tem` = a equipe já possui; `comprar`; `?` = não confirmado.

## 1. Placa principal (PCB "ROBOLDO MAIN" v1)

PCB: 72 × 100 mm, 2 camadas, cobre 2 oz, FR-4 1,6 mm, regras JLCPCB ([`eletrica/tools/roboldo_jlc.dru`](../../eletrica/tools/roboldo_jlc.dru)). Componentes SMD montados pela fábrica; THT soldados à mão.

| Ref. | Qtd | Valor / peça | Encapsulamento | Montagem | Observação |
|---|---:|---|---|---|---|
| U1, U2 | 2 | PCA9685PW (driver PWM 16 canais) | TSSOP-28 | SMD | I2C 0x40 e 0x41 |
| U3 | 1 | INA226AIDGSR (monitor de corrente/tensão) | VSSOP-10 | SMD | I2C 0x45 |
| R1 | 1 | Shunt 2 mΩ 1 % 2 W | 2512 | SMD | Medição da bateria |
| D1 | 1 | SMBJ15A (TVS 15 V 600 W) | SMB | SMD | Inversão de polaridade / surtos |
| RA0–RA15, RB0–RB15 | 32 | 220 Ω 1 % | 0603 | SMD | Série nas saídas PWM |
| R2, R6 | 2 | 10 kΩ | 0603 | SMD | Pull-ups ALERT e SERVO_OE |
| R3 | 1 | 4,7 kΩ | 0603 | SMD | LED VBAT |
| R4 | 1 | 2,2 kΩ | 0603 | SMD | LED 6 V |
| R5 | 1 | 1,5 kΩ | 0603 | SMD | LED 5 V |
| R7 | 1 | 1 kΩ | 0603 | SMD | LED de status |
| D2 / D3 / D4 / D5 | 4 | LED vermelho / amarelo / verde / azul | 0603 | SMD | VBAT / 6 V / 5 V / status |
| C3, C6, C9 | 3 | 100 nF 50 V X7R | 0603 | SMD | Desacoplamento |
| C4, C5, C7, C10 | 4 | 10 µF 16 V X5R | 0805 | SMD | |
| C1 | 1 | 100 µF 25 V eletrolítico | Radial Ø6,3 mm, passo 2,5 | THT | Entrada da bateria |
| C2 | 1 | 220 µF 10 V eletrolítico | Radial Ø6,3 mm, passo 2,5 | THT | Barramento 5 V |
| C8, C11 | 2 | 1000 µF 16 V eletrolítico, baixa ESR | Radial Ø10 mm, passo 5,0 | THT | Barramento dos servos. O modelo 3D usa 11 mm de altura; peças comuns têm 12,5–20 mm: conferir a folga acima da placa |
| SA0–SA15, SB0–SB15 | 32 | Barra de pinos macho 1×3, 2,54 mm | THT | Mão | Comprar 3 barras 1×40 e cortar |
| J12 | 1 | Conector IDC 2×20 macho com guia (box header), 2,54 mm | THT | Mão | Para o cabo flat do Pi |
| J11 | 1 | JST B2P-VH (2 vias, 3,96 mm, 10 A) | THT | Mão | Alimentação do Pi |
| J13 | 1 | JST B4B-XH-A (4 vias, 2,5 mm) | THT | Mão | Nextion |
| J14 | 1 | Barra de pinos fêmea 1×7, 2,54 mm | THT | Mão | Encaixe do módulo MAX98357A |
| J1–J10 | — | Ilhas para fio (sem peça) | — | — | Fios 14/16 AWG soldados direto |

## 2. Módulos e periféricos

| Item | Qtd | Especificação | Status |
|---|---:|---|---|
| Raspberry Pi 5 | 1 | Com cooler ativo oficial | ? |
| Cartão microSD | 1 | 32 GB ou mais, classe A2 | ? |
| Buck DC-DC 300 W 20 A | 2 | Ajustável (anúncio MLB61236076), 60 × 53 × 30 mm. Buck 1 = 6,0 V, buck 2 = 5,1 V | tem |
| Bateria LiPo 3S | 1 | Gens Ace 2200 mAh 11,1 V, **≥ 10C** contínuo | ? |
| Carregador balanceador LiPo | 1 | Para 3S, com balanceamento (fica fora do robô) | ? |
| Display Nextion NX4827T043 | 1 | 4,3", UART, com cabo de 4 vias | ? |
| Amplificador MAX98357A | 1 | Módulo I2S, ordem de pinos da Adafruit 3006 (LRC, BCLK, DIN, GAIN, SD, GND, VIN) | ? |
| Alto-falante | 1 | 4–8 Ω, 3 W | ? |
| RPLiDAR C1 | 1 | Com placa adaptadora USB | ? |
| Microfone USB | 1 | — | ? |
| Câmera Raspberry Pi | 1 | Camera Module 3 + cabo FFC para Pi 5 (22 vias no Pi) | ? |

## 3. Servos

| Item | Qtd | Uso | Status |
|---|---:|---|---|
| MG995 (180°) | 10 | Pescoço, inclinação da cabeça, ombros (pitch e roll), cotovelos, giro dos pés | ? |
| MG995 360° (rotação contínua) | 2 | Rodas dos pés | tem |
| SG90 | 2 | Orelhas | ? |
| MG90S | 2 | Garras | ? |
| Extensões de servo (macho-fêmea, 3 vias) | ~12 | Braços e pernas, passando pelos eixos ocos; comprimentos a definir na montagem | comprar |

## 4. Chicote, conectores e proteções

| Item | Qtd | Especificação | Onde |
|---|---:|---|---|
| Conector XT60 (par macho/fêmea) | 1 | Conferir o conector que vem na bateria | Bateria → chicote |
| Porta-fusível de lâmina em linha | 1 | ATC/ATO, para 14 AWG | Fio + da bateria |
| Fusível de lâmina ATC | 2 | **20 A** (1 em uso + 1 reserva) | |
| Chave geral | 1 | DC **≥ 20 A / 12 V** | Após o fusível |
| Botão de emergência | 1 | Cogumelo 22 mm, trava com liberação por giro, bloco **1 NF** | Ver [proteção e E-Stop](protecao-e-estop.md) |
| Relé automotivo | 1 | 12 V, 4 pinos, SPST NA, **40 A** | Entrada do buck 1 |
| Diodo 1N4007 | 1 | Roda livre na bobina do relé | |
| Porta-fusível mini lâmina em linha + fusível | 1 | **1 A** | Circuito de comando do E-Stop |
| Carcaça JST VHR-2N + 2 terminais SVH-21T-P1.1 | 1 | Para o J11 | Cabo de alimentação do Pi |
| Cabo com plugue USB-C macho (pigtail) | 1 | Fios ≥ 18 AWG, sem PD | J11 → USB-C do Pi 5 |
| Carcaça JST XHP-4 + 4 terminais SXH-001T-P0.6 | 1 | Para o J13 | Cabo do Nextion |
| Cabo flat 40 vias + 2 conectores IDC fêmea 2×20 | 1 | ~15 cm | J12 → GPIO do Pi |
| Fio de silicone 14 AWG | 1 m vermelho + 1 m preto | Bateria, buck 1, relé | |
| Fio de silicone 16 AWG | 0,5 m vermelho + 0,5 m preto | Buck 2 | |
| Fio 18 AWG | 0,3 m vermelho + 0,3 m preto | Cabo de alimentação do Pi | |
| Fio 20 AWG | 1 m | Comando do E-Stop | |
| Termo-retrátil | Kit | 2–6 mm | Todas as emendas |
| Abraçadeiras de nylon | ~20 | Até 3 mm de largura | Bucks e relé nos rasgos do deque |

## 5. Fixação da placa

| Item | Qtd | Especificação |
|---|---:|---|
| Parafuso M2.5 × 12 mm | 5 | Placa nos espaçadores impressos do deque |
| Porca M2.5 | 5 | Nos alojamentos sob o deque |

## Notas

- Comprimentos de fio são estimativas; medir no robô montado antes de cortar.
- Os códigos LCSC das peças SMD e o arquivo de posicionamento (CPL) para a montagem na JLCPCB serão gerados junto com os Gerbers, na etapa de fabricação.
- Correntes e margens que justificam fusíveis, bitolas e relé: [memorial de cálculo](balanco-energetico.md) e [proteção e E-Stop](protecao-e-estop.md).
