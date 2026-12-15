# Memorial de cálculo — balanço energético do Roboldo

Critério 3 da issue [#1](https://github.com/ROBOLDO-UERN/Roboldo-Hardware-CAD/issues/1). Arquitetura: Raspberry Pi 5 + 2× PCA9685, bateria LiPo 3S, buck de 6,0 V para os servos e buck de 5,1 V para a lógica.

As tabelas abaixo são geradas por [`eletrica/tools/energy_balance.py`](../../eletrica/tools/energy_balance.py). Para mudar uma corrente, altere o script e rode de novo.

## Premissas

- **Fontes dos valores:** `DS` = dado do fabricante; `EST` = estimativa, a confirmar medindo o robô real (o INA226 mede a corrente da bateria).
- **Corrente de cada servo:** `parado × (1 − d) + girando × d + ociosa`. `d` é a fração do tempo em movimento em cada cenário. "Parado" é a corrente para sustentar a peça contra a gravidade (estimada: ombro pitch 0,4 A; cotovelo e inclinação da cabeça 0,2 A).
- **Pico de projeto:** todos os 16 servos girando ao mesmo tempo na corrente máxima de giro. Serve para dimensionar bucks e fusível; não é um regime contínuo.
- **Travado:** todos os servos bloqueados ao mesmo tempo. É uma condição de falha, não de projeto.
- **Bateria:** usa-se 80 % da energia nominal (corte em 3,3 V/célula). A corrente na bateria é calculada também a 9,9 V, a tensão do pack quase descarregado, quando a corrente é maior.

## Resultados

### Barramento de 6,0 V (servos, buck 1)

| Servo | Qtd | Repouso | Interação | Dança | Pico de projeto | Travado | Fonte |
|---|---:|---:|---:|---:|---:|---:|---|
| Pescoço (giro) | 1 | 0,03 | 0,20 | 0,49 | 0,90 | 2,5 | DS: 0,5-0,9 A girando, 2,5 A travado (6 V) |
| Cabeça (inclinação) | 1 | 0,21 | 0,33 | 0,53 | 0,90 | 2,5 | DS: 0,5-0,9 A girando, 2,5 A travado (6 V) |
| Orelhas | 2 | 0,04 | 0,12 | 0,34 | 0,60 | 1,5 | EST: medições típicas do SG90 |
| Ombro pitch | 2 | 0,82 | 0,90 | 1,14 | 1,80 | 5,0 | DS: 0,5-0,9 A girando, 2,5 A travado (6 V) |
| Ombro roll | 2 | 0,32 | 0,50 | 1,04 | 1,80 | 5,0 | DS: 0,5-0,9 A girando, 2,5 A travado (6 V) |
| Cotovelo | 2 | 0,42 | 0,58 | 1,06 | 1,80 | 5,0 | DS: 0,5-0,9 A girando, 2,5 A travado (6 V) |
| Garra | 2 | 0,12 | 0,16 | 0,32 | 0,80 | 1,6 | EST: medições típicas do MG90S |
| Perna (giro do pé) | 2 | 0,12 | 0,17 | 1,00 | 1,80 | 5,0 | DS: 0,5-0,9 A girando, 2,5 A travado (6 V) |
| Roda (MG995 360°) | 2 | 0,02 | 0,08 | 0,98 | 1,80 | 5,0 | DS: igual ao MG995 (versão 360°) |
| **Total (A)** | **16** | **2,10** | **3,05** | **6,91** | **12,20** | **33,1** | |
| **Potência (W)** | | **12,6** | **18,3** | **41,4** | **73,2** | **199** | |

### Barramento de 5,1 V (lógica, buck 2)

| Carga | Repouso | Interação | Dança | Pico de projeto | Fonte |
|---|---:|---:|---:|---:|---|
| Raspberry Pi 5 (placa) | 0,55 | 0,90 | 1,10 | 1,60 | DS/EST: ~2,7 W ocioso, ~8 W em carga máxima |
| RPLiDAR C1 (USB) | 0,25 | 0,25 | 0,25 | 0,60 | EST: partida do motor no pico; conferir datasheet |
| Câmera Pi (CSI) | 0,15 | 0,15 | 0,15 | 0,25 | EST |
| Microfone USB | 0,05 | 0,05 | 0,05 | 0,10 | EST |
| Nextion NX4827T043 | 0,25 | 0,25 | 0,25 | 0,30 | DS: ~250 mA com brilho máximo |
| Amplificador MAX98357A + alto-falante 3 W | 0,01 | 0,10 | 0,40 | 0,75 | DS: 3,2 W em 4 Ω, ~92 % de eficiência |
| Lógica da placa (2× PCA9685, INA226, LEDs) | 0,04 | 0,04 | 0,04 | 0,04 | DS: < 10 mA por CI + LEDs |
| **Total (A)** | **1,30** | **1,74** | **2,24** | **3,64** | |
| **Potência (W)** | **6,6** | **8,9** | **11,4** | **18,6** | |

### Bateria e autonomia

Bateria: LiPo 3S 2200 mAh, 11,1 V nominal = **24,4 Wh**; utilizável (80 %, corte em 3,3 V/célula) = **19,5 Wh**. Eficiência dos bucks: 90 %.

| Cenário | Servos (W) | Lógica (W) | Na bateria (W) | Corrente na bateria (A, 11,1 V / 9,9 V) | Autonomia |
|---|---:|---:|---:|---:|---:|
| Repouso (servos travados, IA ociosa) | 12,6 | 6,6 | 21,4 | 1,9 / 2,2 | 55 min |
| Interação (fala, cabeça e gestos) | 18,3 | 8,9 | 30,2 | 2,7 / 3,0 | 39 min |
| Dança (tudo em movimento) | 41,4 | 11,4 | 58,7 | 5,3 / 5,9 | 20 min |
| Pico de projeto (todos no máximo de giro) | 73,2 | 18,6 | 102,0 | 9,2 / 10,3 | (transitório) |

### Verificação dos componentes

| Item | Exigido no pico | Capacidade | Folga |
|---|---:|---:|---:|
| Buck 1, 6,0 V | 12,2 A | 20 A | 39 % |
| Buck 2, 5,1 V | 3,6 A | 20 A | 82 % |
| Fusível da bateria (bateria a 9,9 V) | 10,3 A | 20 A | 49 % |
| Conector J11 do Pi (JST-VH) | 3,6 A | 10 A | 64 % |
| Todos os servos travados (falha) | 33,1 A | 20 A | **excede** |

## Conclusões

1. **Autonomia:** cerca de **40 min** em uso normal (interação), **20 min** dançando e quase **1 h** em repouso. Para mais autonomia, a opção direta é uma bateria 3S maior (por exemplo, 4000–5000 mAh), se couber no corpo.
2. **Buck 1 (6,0 V):** o pico de projeto (12,2 A) fica dentro dos 20 A do módulo, com 39 % de folga.
3. **Buck 2 (5,1 V):** folga grande (3,6 A de 20 A).
4. **Fusível de 20 A:** o pico na bateria é de 10,3 A com o pack descarregado. O fusível não queima em operação normal e protege contra curto.
5. **Servos travados:** todos bloqueados pediriam 33 A, mais que os 20 A do buck 1. O buck entra em limitação e a tensão dos servos cai. Isso não danifica a placa, mas o firmware deve evitar:
   - ligar todos os servos de uma vez: liberar o `SERVO_OE` com todos os canais já na posição atual e mover em rampa;
   - manter servos forçando contra batentes mecânicos.
6. **Corrente de partida:** ao ligar, os servos saltam para a posição comandada ao mesmo tempo. O `SERVO_OE` (GPIO17, com pull-up) mantém as saídas desligadas até o Pi assumir o controle; isso já está no esquemático.
7. **Taxa de descarga da bateria:** o pico na bateria (≈ 10 A) é cerca de 5C para 2200 mAh. Conferir no rótulo do pack que ele é de pelo menos 10C contínuo (packs Gens Ace dessa capacidade costumam ser de 25C ou mais).
8. **Próxima validação:** medir as correntes reais com o INA226 em cada cenário e atualizar as estimativas `EST` do script.
