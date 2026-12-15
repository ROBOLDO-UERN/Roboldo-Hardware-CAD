# 📋 Bill of Materials (BOM) — Lista de Materiais do Roboldo

## Eletrônica

Lista completa (placa principal, módulos, servos, chicote e proteções): [`docs/hardware/BOM-eletrica.md`](hardware/BOM-eletrica.md).

| Subsistema | Componente | Especificação | Quantidade |
| :--- | :--- | :--- | :--- |
| Processamento | Raspberry Pi 5 | Com cooler ativo | 1 |
| Controle de servos | PCA9685 | Driver PWM 16 canais, I2C 0x40 / 0x41, na placa principal | 2 |
| Energia | Bateria LiPo 3S | 2200 mAh, 11,1 V | 1 |
| Energia | Buck DC-DC 300 W | 6,0 V (servos) e 5,1 V (lógica) | 2 |
| Monitoramento | INA226 | Tensão e corrente da bateria, I2C 0x45 | 1 |
| Interface Facial | Display Nextion | NX4827T043, 4,3" | 1 |
| Áudio | MAX98357A + alto-falante | I2S, 3 W | 1 |
| Navegação | Sensor LiDAR 2D | RPLiDAR C1 | 1 |
| Visão / voz | Câmera Pi + microfone USB | — | 1 + 1 |
| Atuadores | Servos | 10× MG995, 2× MG995 360°, 2× SG90, 2× MG90S | 16 |

## Mecânica

A completar pela equipe de CAD.
