# Diagrama de blocos — energia e barramentos

Critério 1 da issue [#1](https://github.com/ROBOLDO-UERN/Roboldo-Hardware-CAD/issues/1). Correntes de pico do [memorial de cálculo](balanco-energetico.md); proteções em [proteção e E-Stop](protecao-e-estop.md); peças na [BOM](BOM-eletrica.md).

Linhas cheias: energia, com bitola e corrente de pico. Linhas tracejadas: sinais.

```mermaid
flowchart LR
    subgraph CHICOTE["Chicote — fora da placa"]
        BAT["Bateria LiPo 3S<br/>2200 mAh · 11,1 V<br/>9,9–12,6 V"]
        FUS["Fusível 20 A<br/>+ chave geral"]
        EST["Botão E-Stop<br/>contato NF"]
        REL["Relé 12 V 40 A<br/>contato 30–87"]
    end

    subgraph PLACA["Placa principal 72 × 100 mm"]
        JBAT["J1 / J2<br/>entrada da bateria"]
        PROT["D1 SMBJ15A<br/>polaridade e surtos"]
        SHUNT["R1 2 mΩ + U3 INA226<br/>tensão e corrente · I2C 0x45"]
        VBAT(["VBAT"])
        J34["J3 / J4<br/>entrada buck 1"]
        J56["J5 / J6<br/>saída buck 1"]
        J78["J7 / J8<br/>entrada buck 2"]
        J910["J9 / J10<br/>saída buck 2"]
        VSERVO(["V_SERVO 6,0 V"])
        V5(["+5V 5,1 V"])
        V33(["+3,3V<br/>vindo do Pi"])
        PCAA["U1 PCA9685 · 0x40<br/>banco A: 16 canais"]
        PCAB["U2 PCA9685 · 0x41<br/>banco B: 16 canais"]
        J11["J11 JST-VH<br/>alimentação do Pi"]
        J13["J13 JST-XH<br/>Nextion"]
        J14["J14 soquete<br/>amplificador I2S"]
        J12["J12 IDC 2×20<br/>GPIO do Pi"]
    end

    subgraph MODULOS["Módulos"]
        B1["Buck 1 · 300 W<br/>6,0 V"]
        B2["Buck 2 · 300 W<br/>5,1 V"]
        PI["Raspberry Pi 5"]
        NEX["Nextion<br/>NX4827T043"]
        AMP["MAX98357A<br/>+ alto-falante 3 W"]
        LID["RPLiDAR C1"]
        MIC["Microfone USB"]
        CAM["Câmera Pi"]
    end

    subgraph SERVOS["Servos"]
        SA["Banco A · 12 servos<br/>cabeça, orelhas, braços<br/>CH12–15 livres"]
        SB["Banco B · 4 servos<br/>giro dos pés, rodas<br/>CH4–15 livres"]
    end

    BAT -- "14 AWG · 10,3 A" --> FUS --> JBAT --> PROT --> SHUNT --> VBAT
    VBAT --> J34 -- "14 AWG" --> REL -- "14 AWG · ≤ 13,5 A" --> B1
    J34 -- "1 A · 20 AWG" --> EST -. "bobina" .-> REL
    B1 -- "14 AWG · 12,2 A" --> J56 --> VSERVO
    VBAT --> J78 -- "16 AWG" --> B2 -- "16 AWG · 3,6 A" --> J910 --> V5

    VSERVO --> SA
    VSERVO --> SB
    PCAA -. "PWM" .-> SA
    PCAB -. "PWM" .-> SB

    V5 --> J11 -- "18 AWG · USB-C" --> PI
    V5 --> J13 --> NEX
    V5 --> J14 --> AMP
    PI -- "3,3 V" --> J12 --> V33
    V33 --> PCAA
    V33 --> PCAB
    V33 --> SHUNT

    J12 -. "I2C" .-> PCAA
    J12 -. "I2C" .-> PCAB
    J12 -. "I2C + ALERT" .-> SHUNT
    J12 -. "SERVO_OE GPIO17" .-> PCAA
    J12 -. "SERVO_OE GPIO17" .-> PCAB
    J12 -. "UART0" .-> J13
    J12 -. "I2S + SD" .-> J14
    PI -. "USB" .-> LID
    PI -. "USB" .-> MIC
    PI -. "CSI" .-> CAM
```

## Barramentos

| Barramento | Origem | Tensão | Pico | Cargas |
|---|---|---|---:|---|
| VBAT | Bateria 3S, após fusível, chave e shunt | 9,9–12,6 V | 10,3 A | Buck 1, buck 2 |
| V_SERVO | Buck 1 (via relé do E-Stop) | 6,0 V | 12,2 A | 16 servos nos bancos A e B |
| +5V | Buck 2 | 5,1 V | 3,6 A | Pi 5 (J11), Nextion (J13), amplificador (J14) |
| +3,3V | Regulador do Pi 5 (J12, pinos 1 e 17) | 3,3 V | 0,04 A | 2× PCA9685, INA226 |

O terra é único e comum: bateria, os dois bucks, o Pi e os servos.

Separação entre potência e lógica (EMI): os bucks separam o barramento de potência (6,0 V) do de lógica (5,1 V). Na placa, os 6 V sobem por uma trilha larga na borda direita até a fileira central dos conectores de servo. A camada inferior é um plano de terra contínuo; os sinais de lógica (I2C, OE, ALERT, I2S) passam por um único corredor (x 27–41 mm). Capacitores de 1000 µF (C8, C11) ficam no barramento dos servos; 220 µF + 10 µF (C2, C4) no de 5 V; e resistores de 220 Ω em série protegem cada saída PWM.
