# Cálculos do Guia de Aplicação da NBR 5422

Rotinas de cálculo usadas nas tabelas e figuras do *NBR 5422:2024 – Guia de Aplicação* (C. K. C. Arruda, licença CC BY 4.0 para o PDF). Python 3; `aterramento.py`, `meteorologia.py` e `projeto230/` usam numpy.

| Script | O que calcula | Saída em `resultados/` |
|---|---|---|
| `distancias.py` | Distâncias internas (Seção 9), externas (Seção 7) e termo D da faixa (17.2.2.5) de 69 a 765 kV: NBR 5422:1985, NBR 5422:2024 + Em1, EN 50341-1:2012, NESC 232 e CIGRE TB 348. Usa `nbr5422_clearances.py`. | `A_internas.csv`, `B_externas.csv`, `C_faixa.csv`, `D_linha_viva.csv`, `delta_vs_NBR2024.csv`, `distancias_longo.csv` |
| `cabos.py` | Tabela informativa de cabos CAA, CA e CAL (dados de catálogo com fontes no cabeçalho). | `cabos.csv` |
| `flechas.py` | Flecha por cabo, vão (200 a 600 m) e temperatura (15 a 90 °C), com referência H/p = 1125 m (Tab. 16) ou EDS 18 %. | `flechas.csv` |
| `feixes.py` | Efeito do número de subcondutores e do espaçamento do feixe (500 kV, 4 × Rail, inclusive feixe expandido) sobre reatância, impedância característica, potência natural e gradiente superficial máximo (Markt e Mengele). Cap. 11. | `feixes.csv` |
| `faixa.py` | Largura da faixa pelo balanço (17.2.2) por tensão e configuração (horizontal, triangular, vertical). | `faixa.csv` |
| `meteorologia.py` | Sensibilidade aos dados meteorológicos (cap. 5): dispersão de $V_T$ pelo Anexo A em função dos anos de registro (Monte Carlo), fator $G_L$, período de retorno equivalente de uma linha com $k$ trechos independentes e resfriamento convectivo em vento fraco (CIGRE TB 601). Usa numpy. | `meteo_gumbel.csv`, `meteo_GL.csv`, `meteo_comprimento.csv`, `meteo_conveccao.csv` |
| `travessias.py` | Travessias (Seções 7 e 20): distância vertical por obstáculo em NB-182:1972, NBR 5422:1985, NBR 5422:2024 + Em1 (quatro condições), EN 50341-1 e NESC; cruzamento entre linhas com e sem para-raios na inferior (7.2.5.2); abaixamento por rompimento do condutor no vão adjacente (20.2.3), com o condutor do exemplo de 230 kV. Usa `distancias.py`. | `travessias_vertical.csv`, `travessias_linhas.csv`, `travessias_rompimento.csv`, `travessias_perfil.csv` |
| `campos.py` | Campos elétrico e magnético a 1,5 m, gradiente superficial (Markt e Mengele), corona visual (Peek), RI (fórmula CIGRE, CISPR TR 18-3) e RA (fórmula BPA) por classe de tensão, nas configurações de `faixa.py` (cap. 10). Usa numpy. | `campos.csv` |
| `aterramento.py` | Resistência de contrapesos radiais (fórmula de Sunde e método do potencial médio) e elevação de potencial com e sem para-raios (escada infinita). Exemplo didático do cap. 15. | saída no terminal |
| `projeto230/lt230.py` | Projeto exemplo de LT 230 kV pela NBR 5422:2024 (premissas em `premissas.py`, memorial em `MEMORIAL.md`). Usado nos cap. 6, 11, 12, 15 e 18. | `projeto230/resultados.md`, `resultados.json` |
| `projeto230/perfil.py` | Plotação do exemplo 230 kV num trecho hipotético de 6 km (catenária em vão desnivelado, vão regulador iterativo, quatro pares temperatura/distância, vão de peso e arrancamento) e estimativa de quantitativos para 120 km. Cap. 18. Rodar depois de `lt230.py`. | `exemplo230_terreno.csv`, `exemplo230_torres.csv`, `exemplo230_cabos.csv`, `exemplo230_perfil.json` |

Para regenerar tudo:

```sh
cd guia
python3 distancias.py && python3 cabos.py && python3 flechas.py && python3 faixa.py
python3 aterramento.py && python3 meteorologia.py && python3 feixes.py
python3 aterramento.py && python3 meteorologia.py && python3 campos.py
(cd projeto230 && python3 lt230.py)
python3 travessias.py
python3 aterramento.py
(cd projeto230 && python3 lt230.py && python3 perfil.py)
```

As premissas de cada estudo estão no docstring do script. Os casos de flecha e de faixa são **ilustrativos** (clima, geometria de torre e cadeias hipotéticos) e não substituem o projeto de uma linha real.
