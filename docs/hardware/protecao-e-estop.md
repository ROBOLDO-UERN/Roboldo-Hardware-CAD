# Proteção elétrica e parada de emergência (E-Stop)

Critério 4 da issue [#1](https://github.com/ROBOLDO-UERN/Roboldo-Hardware-CAD/issues/1). As correntes vêm do [memorial de cálculo](balanco-energetico.md).

## 1. Proteções da entrada da bateria

| Proteção | Onde | Especificação | Por quê |
|---|---|---|---|
| Fusível principal | Chicote da bateria, no fio +, logo após o XT60 | Fusível de lâmina ATC/ATO **20 A**, porta-fusível em linha para 14 AWG | Pico de operação na bateria: 10,3 A (pack a 9,9 V). Abre em curto-circuito antes de danificar fios de 14 AWG |
| Chave geral | Chicote da bateria, após o fusível | Chave DC **≥ 20 A / 12 V** (gangorra automotiva ou chave tipo *loop key* XT60) | Desliga o robô inteiro (Pi, display, servos) |
| Inversão de polaridade | Placa: D1 (SMBJ15A) entre VBAT_IN e GND | TVS 15 V, 600 W | Com a bateria invertida, D1 conduz e o fusível de 20 A abre. Também absorve picos de tensão |
| Monitoramento | Placa: U3 (INA226) + R1 (shunt 2 mΩ) | I2C 0x45, alerta no GPIO27 | Tensão e corrente da bateria; o Pi desliga com segurança antes de 3,3 V/célula |
| Limite dos bucks | Módulos de 300 W | Ajuste de corrente (CC) no máximo, 20 A | Com todos os servos travados (33 A), o buck 1 limita a corrente em vez de abrir o fusível |
| Habilitação dos servos | Placa: SERVO_OE (GPIO17) com pull-up R6 | Saídas PWM desligadas até o Pi liberar | Evita que os servos saltem ao ligar |

## 2. Parada de emergência (E-Stop) — fora da placa

O E-Stop **corta a alimentação do buck 1 (servos, 6,0 V)**. O Pi, o display e o áudio continuam ligados, então o robô não perde o estado nem corrompe o cartão SD.

A corrente na entrada do buck 1 chega a ~13,5 A (buck em 20 A de saída, bateria a 9,9 V). Os contatos de botões de emergência de 22 mm não são feitos para interromper essa corrente em DC. Por isso o botão comanda um **relé automotivo**, e o contato do relé interrompe a potência.

```
 J3 (B1 IN+) ──┬──────────────── 30  RELÉ  87 ─────────── Buck 1 IN+
   (VBAT)      │                    12 V 40 A
               └─ fusível 1 A ─ E-STOP (NF) ─ 86 ─┬─ bobina ─┬─ 85 ─── J4 (B1 IN−)
                                                  └──|◄──────┘            │
                                                   1N4007 (catodo no 86)  │
 J4 (B1 IN−) ─────────────────────────────────────────────────────────── Buck 1 IN−
```

- **Normal:** o botão (contato NF) fica fechado, a bobina fica energizada e o contato 30–87 fica fechado. O buck 1 recebe energia.
- **Botão pressionado:** o contato NF abre, a bobina desenergiza e o contato 30–87 abre. Os servos ficam sem energia.
- **À prova de falha:** um fio rompido no circuito do botão ou da bobina também corta os servos.
- **Liberar:** gire o botão para destravar. O relé fecha e os servos voltam a receber energia.

### Componentes

| Item | Especificação | Qtd |
|---|---|---:|
| Botão de emergência | Cogumelo vermelho 22 mm, trava com liberação por giro, bloco de contato **1 NF** | 1 |
| Relé | Automotivo 12 V, 4 pinos, SPST NA, **40 A** (pinos 30/85/86/87) | 1 |
| Diodo de roda livre | 1N4007 na bobina, catodo no pino 86. Dispensável se o relé já tiver diodo interno (atenção à polaridade indicada no relé) | 1 |
| Fusível do circuito de comando | Mini lâmina **1 A** em linha, logo na derivação do J3 | 1 |
| Fios de potência (J3 → 30, 87 → buck, J4 → buck) | 14 AWG silicone | — |
| Fios de comando (fusível → botão → 86, 85 → J4) | 20 AWG | — |

A bobina consome ~0,15 A a 12 V e um relé automotivo típico arma a partir de ~7–8 V, então funciona em toda a faixa da bateria 3S (9,9–12,6 V).

### Montagem

- Botão em local visível e alcançável, na parte de trás ou no topo do corpo, longe das partes móveis dos braços.
- Relé preso no deque eletrônico, perto do buck 1, com abraçadeira.

### Comportamento esperado no firmware

- Com o E-Stop pressionado, o Pi continua rodando e a corrente da bateria cai (visível no INA226). Não existe sinal dedicado do botão para o Pi.
- Ao liberar o botão, os servos vão direto para a última posição comandada. Os braços podem ter caído pela gravidade nesse meio-tempo, então vão subir de uma vez. Procedimento recomendado:
  1. Antes de liberar o botão, levar o SERVO_OE para nível alto (saídas desligadas).
  2. Liberar o botão.
  3. Reabilitar os servos em rampa.

## 3. Ensaio de aceitação

1. Com os servos parados, pressione o E-Stop. O LED amarelo (6V) da placa deve apagar e o LED verde (5V) deve continuar aceso.
2. Com os servos em movimento, pressione o E-Stop. Todos devem parar e ficar soltos em menos de 0,5 s.
3. Desconecte um fio do botão. Os servos devem ficar sem energia (teste da proteção à prova de falha).
4. Com o E-Stop liberado, meça a tensão no pino 86 do relé: deve ser igual à da bateria, com queda menor que 0,2 V.
