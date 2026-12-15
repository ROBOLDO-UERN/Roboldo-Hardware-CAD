# Esquema elétrico, ligações e pinagem — Roboldo

Critério 2 da issue [#1](https://github.com/ROBOLDO-UERN/Roboldo-Hardware-CAD/issues/1). Na arquitetura atual, o "pinout dos ESPs" é substituído pelo pinout do Raspberry Pi 5 e dos canais dos dois PCA9685 (ver o [comentário de atualização](https://github.com/ROBOLDO-UERN/Roboldo-Hardware-CAD/issues/1#issuecomment-7718139373)).

Projeto no Fusion: pasta `004 - Eletrical`, documento `Power System` (esquemático v4, placa v1). Visão geral da energia: [diagrama de blocos](diagrama-de-blocos.md).

## 1. Esquemático (4 folhas)

| Folha | Conteúdo | Imagem |
|---|---|---|
| 1/4 Power | Entrada da bateria, D1, shunt + INA226, ilhas dos bucks, LEDs dos barramentos, J11 | [esquematico-1.png](img/esquematico-1.png) |
| 2/4 Pi interface | J12 (GPIO do Pi), pull-up do SERVO_OE, LED de status, Nextion (J13), amplificador (J14) | [esquematico-2.png](img/esquematico-2.png) |
| 3/4 Servo driver A | U1 PCA9685 0x40, 16 resistores de 220 Ω, 16 conectores de servo | [esquematico-3.png](img/esquematico-3.png) |
| 4/4 Servo driver B | U2 PCA9685 0x41, 16 resistores de 220 Ω, 16 conectores de servo | [esquematico-4.png](img/esquematico-4.png) |

![Folha 1 — Power](img/esquematico-1.png)
![Folha 2 — Pi interface](img/esquematico-2.png)
![Folha 3 — Servo driver A](img/esquematico-3.png)
![Folha 4 — Servo driver B](img/esquematico-4.png)

## 2. Placa e orientação

Placa de 72 × 100 mm. Nesta documentação, a placa é vista **de cima, com a borda das ilhas de fio (frente do robô) para baixo**. O conector do Pi (J12) fica na borda de trás.

![Serigrafia da placa](img/placa-serigrafia.png)

Vista do cobre da camada superior: [placa-topo.png](img/placa-topo.png).

## 3. Ilhas de fio na borda da frente (esquerda → direita)

| Ilha | Serigrafia | Ligar em | Fio |
|---|---|---|---|
| J9 | B2 OUT + (5.1V) | Buck 2, saída + | 16 AWG |
| J10 | B2 OUT − | Buck 2, saída − | 16 AWG |
| J7 | B2 IN + | Buck 2, entrada + | 16 AWG |
| J8 | B2 IN − | Buck 2, entrada − | 16 AWG |
| J3 | B1 IN + | Relé do E-Stop, pino 30 (o pino 87 vai ao buck 1, entrada +) | 14 AWG |
| J4 | B1 IN − | Buck 1, entrada −; bobina do relé, pino 85 | 14 AWG |
| J1 | BATTERY + (3S) | Bateria +, após o fusível de 20 A e a chave geral | 14 AWG |
| J2 | BATTERY − | Bateria − | 14 AWG |
| J5 | B1 OUT + (6.0V) | Buck 1, saída + | 14 AWG |
| J6 | B1 OUT − | Buck 1, saída − | 14 AWG |

Ligação do E-Stop entre J3/J4 e o buck 1: [proteção e E-Stop](protecao-e-estop.md).

**Antes** de soldar as saídas dos bucks: ajustar o buck 1 em 6,0 V e o buck 2 em 5,1 V, sem carga, com multímetro; girar o ajuste de corrente (CC) dos dois até o máximo.

## 4. Raspberry Pi 5

### 4.1 Alimentação — J11 (JST-VH, 2 vias, canto frontal esquerdo)

| Pino | Sinal |
|---|---|
| 1 | +5V (5,1 V) |
| 2 | GND |

Cabo de 18 AWG de um plugue VH até um plugue USB-C, na entrada de energia do Pi. Os pinos de 5 V do GPIO (2 e 4) **não** são ligados na placa.

### 4.2 GPIO — J12 (IDC 2×20, borda de trás)

Cabo flat de 40 vias, **pino 1 no pino 1** (marcado "1" na serigrafia, à direita do conector).

| Pino do Pi | GPIO / função | Sinal na placa | Vai para |
|---|---|---|---|
| 1, 17 | 3V3 | +3.3V | VDD dos 2 PCA9685 e do INA226 |
| 3 | GPIO2 SDA1 | I2C_SDA | U1, U2, U3 |
| 5 | GPIO3 SCL1 | I2C_SCL | U1, U2, U3 |
| 8 | GPIO14 TXD0 | NEX_RX | J13 pino 3 (RX do Nextion) |
| 10 | GPIO15 RXD0 | NEX_TX | J13 pino 2 (TX do Nextion) |
| 11 | GPIO17 | SERVO_OE | !OE de U1 e U2 (ativo em nível baixo; R6 puxa para alto) |
| 12 | GPIO18 PCM_CLK | I2S_BCLK | J14 pino 2 |
| 13 | GPIO27 | BATT_ALERT | ALERT do INA226 (dreno aberto, R2 pull-up) |
| 15 | GPIO22 | AMP_SD | J14 pino 5 |
| 16 | GPIO23 | STATUS_LED | LED azul D5 (via R7 1 kΩ) |
| 35 | GPIO19 PCM_FS | I2S_LRCLK | J14 pino 1 |
| 40 | GPIO21 PCM_DOUT | I2S_DIN | J14 pino 3 |
| 6, 9, 14, 20, 25, 30, 34, 39 | GND | GND | Terra comum |
| demais | — | não ligados | Livres para expansão |

Endereços I2C (barramento 1): **0x40** = PCA9685 A, **0x41** = PCA9685 B, **0x45** = INA226.

### 4.3 Configuração (`/boot/firmware/config.txt`)

```ini
dtparam=i2c_arm=on
enable_uart=1
dtoverlay=max98357a,sdmode-pin=22
usb_max_current_enable=1
```

No `raspi-config` → Interface → Serial: shell de login **não**, porta serial **sim**.

## 5. Servos

Cada banco tem 16 conectores 1×3 (2,54 mm): canais 0–7 à esquerda do CI e 8–15 à direita, numerados na serigrafia. Fileiras de trás para a frente: **S** (sinal, laranja), **+** (6 V, vermelho), **−** (GND, marrom). O fio marrom fica voltado para a borda da frente.

PWM de 50 Hz, pulsos de 0,5–2,5 ms. Resistores de 220 Ω em série em cada saída.

### Banco A — U1, I2C 0x40 (fileira de trás)

| Canal | Servo | Modelo |
|---:|---|---|
| 0 | Pescoço (giro) | MG995 |
| 1 | Cabeça (inclinação) | MG995 |
| 2 | Orelha esquerda | SG90 |
| 3 | Orelha direita | SG90 |
| 4 | Braço esq. — ombro pitch | MG995 |
| 5 | Braço esq. — ombro roll | MG995 |
| 6 | Braço esq. — cotovelo | MG995 |
| 7 | Braço esq. — garra | MG90S |
| 8 | Braço dir. — ombro pitch | MG995 |
| 9 | Braço dir. — ombro roll | MG995 |
| 10 | Braço dir. — cotovelo | MG995 |
| 11 | Braço dir. — garra | MG90S |
| 12–15 | Livres | — |

### Banco B — U2, I2C 0x41 (fileira da frente)

| Canal | Servo | Modelo |
|---:|---|---|
| 0 | Perna esq. — giro do pé | MG995 |
| 1 | Perna esq. — roda | MG995 360° |
| 2 | Perna dir. — giro do pé | MG995 |
| 3 | Perna dir. — roda | MG995 360° |
| 4–15 | Livres | — |

Regra de firmware das pernas: convergência direita + esquerda ≤ 45° (os pés ficam a mais de 12 mm um do outro). Acelerar as rodas em rampa.

## 6. Display Nextion — J13 (JST-XH 4 vias, borda direita)

| J13 | Sinal | Fio do Nextion (cor usual) |
|---:|---|---|
| 1 | +5V | Vermelho |
| 2 | TX do display → RXD0 do Pi | Azul |
| 3 | RXD0 ← TXD0 do Pi (RX do display) | Amarelo |
| 4 | GND | Preto |

Conferir as cores do cabo; a regra é: **TX do Nextion no pino 2**.

## 7. Amplificador de áudio — J14 (soquete 1×7, canto de trás à esquerda)

Módulo MAX98357A com a ordem de pinos da Adafruit 3006:

| J14 | Pino do módulo | Sinal |
|---:|---|---|
| 1 | LRC | I2S_LRCLK (GPIO19) |
| 2 | BCLK | I2S_BCLK (GPIO18) |
| 3 | DIN | I2S_DIN (GPIO21) |
| 4 | GAIN | não ligado (9 dB) |
| 5 | SD | AMP_SD (GPIO22) |
| 6 | GND | GND |
| 7 | VIN | +5V |

Alto-falante de 4–8 Ω, 3 W, no borne do módulo.

## 8. Ligados direto no Pi 5 (fora da placa)

| Dispositivo | Ligação |
|---|---|
| RPLiDAR C1 | Placa adaptadora USB → porta USB 2.0 do Pi |
| Microfone USB | Porta USB do Pi |
| Câmera | Conector CAM/DISP do Pi, cabo FFC de 22 vias |
| Tablet Samsung SM-X135G | Não ligado (bateria própria) |

## 9. LEDs da placa

| LED | Cor | Indica |
|---|---|---|
| D2 (BAT) | Vermelho | VBAT presente |
| D3 (6V) | Amarelo | Barramento dos servos ligado (apaga com o E-Stop) |
| D4 (5V) | Verde | Barramento de 5 V ligado |
| D5 (STS) | Azul | Status, controlado pelo GPIO23 |

## 10. Primeira energização

1. Sem bateria, medir que **não há curto** entre J1–J2, J5–J6 e J9–J10.
2. Ajustar os bucks (6,0 V e 5,1 V, sem carga) e o CC no máximo; depois soldar as saídas.
3. Ligar a bateria **sem Pi, servos ou módulos**. Os LEDs vermelho, amarelo e verde acendem. Medir 6,0 V em um pino "+" de servo e 5,1 V no J11.
4. Desligar. Ligar o Pi (J11 e cabo do J12) e iniciar. `i2cdetect -y 1` deve mostrar **40, 41 e 45**.
5. Desligar. Ligar **um** servo, colocar o GPIO17 em nível baixo e testar. Acrescentar os demais aos poucos.
6. Por último, o Nextion e o amplificador.
7. Testar o E-Stop conforme o [ensaio de aceitação](protecao-e-estop.md#3-ensaio-de-aceitação).

Regras: conectar e desconectar servos só com a energia desligada; manter o GPIO17 em nível alto (servos desligados) até o programa ter colocado todos os canais em uma posição segura.
