# ⚙️ Roboldo-Hardware-CAD — Mecânica 3D, Estrutura & Projeto Elétrico

Repositório oficial de engenharia mecânica e elétrica do **Roboldo** (**LAR / UERN**): modelagem CAD 3D, peças para impressão 3D (`.STL` / `.STEP`), esquemas elétricos, dimensionamento de energia e lista de materiais (BOM).

---

## 🎯 Escopo do Repositório

- **Modelagem Mecânica CAD 3D (`cad_3d/`)**: Estrutura física do Roboldo (cabeça, tronco, braços, chassi, suportes de sensores LiDAR/câmera e encaixe da tela Nextion).
- **Projeto Elétrico (`eletrica/`)**: Diagramas de ligação, distribuição de tensão (bateria, BMS, reguladores step-down), barramentos de motores e sensores.
- **BOM (`docs/BOM.md`)**: Lista completa de componentes mecânicos e eletrônicos utilizados na montagem.

---

## 👥 Equipes Responsáveis (`CODEOWNERS`)

- **Zona Principal**: `@ROBOLDO-UERN/zona-mecanica-hardware` ([📋 Project Zona 4](https://github.com/orgs/ROBOLDO-UERN/projects/4))
- **Coordenação**: `@ROBOLDO-UERN/professores` & `@ROBOLDO-UERN/bolsistas`
- **Painel Geral da Organização**: [📋 Central Geral de Trabalhos (Project #6)](https://github.com/orgs/ROBOLDO-UERN/projects/6)

---

## 📂 Estrutura de Diretórios

```text
Roboldo-Hardware-CAD/
├── cad_3d/
│   ├── cabeca/        # Peças 3D da cabeça e suporte da tela Nextion
│   ├── bracos/        # Articulações, engrenagens e suportes de servos/motores
│   └── chassi_base/   # Base móvel, suporte de bateria e sensores (LiDAR)
├── eletrica/          # Esquemas elétricos (KiCad / PDF) e diagrama de blocos
└── docs/              # BOM (Lista de Materiais) e manual de montagem física
```
