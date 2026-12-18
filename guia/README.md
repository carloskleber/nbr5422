# Cálculos do Guia de Aplicação da NBR 5422

Rotinas de cálculo usadas nas tabelas e figuras do *NBR 5422:2024 – Guia de Aplicação* (C. K. C. Arruda, licença CC BY 4.0 para o PDF). Só Python 3, sem pacotes externos.

| Script | O que calcula | Saída em `resultados/` |
|---|---|---|
| `distancias.py` | Distâncias internas (Seção 9), externas (Seção 7) e termo D da faixa (17.2.2.5) de 69 a 765 kV: NBR 5422:1985, NBR 5422:2024 + Em1, EN 50341-1:2012, NESC 232 e CIGRE TB 348. Usa `nbr5422_clearances.py`. | `A_internas.csv`, `B_externas.csv`, `C_faixa.csv`, `D_linha_viva.csv`, `delta_vs_NBR2024.csv`, `distancias_longo.csv` |
| `cabos.py` | Tabela informativa de cabos CAA, CA e CAL (dados de catálogo com fontes no cabeçalho). | `cabos.csv` |
| `flechas.py` | Flecha por cabo, vão (200 a 600 m) e temperatura (15 a 90 °C), com referência H/p = 1125 m (Tab. 16) ou EDS 18 %. | `flechas.csv` |
| `faixa.py` | Largura da faixa pelo balanço (17.2.2) por tensão e configuração (horizontal, triangular, vertical). | `faixa.csv` |

Para regenerar tudo:

```sh
cd guia
python3 distancias.py && python3 cabos.py && python3 flechas.py && python3 faixa.py
```

As premissas de cada estudo estão no docstring do script. Os casos de flecha e de faixa são **ilustrativos** (clima, geometria de torre e cadeias hipotéticos) e não substituem o projeto de uma linha real.
