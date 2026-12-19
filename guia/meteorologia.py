#!/usr/bin/env python3
"""Sensibilidade do projeto aos dados meteorológicos (Guia de Aplicação da NBR 5422, cap. 5).

Quatro estudos ilustrativos, todos com premissas explícitas:

1. Incerteza de amostragem da velocidade de referência V_R (Anexo A).
   Supõe-se que os máximos anuais de 10 min sigam uma Gumbel "verdadeira" com
   média 17,5 m/s e desvio-padrão 3,2 m/s (premissas do exemplo de 230 kV,
   projeto230/premissas.py). Sorteiam-se N_MC séries de n anos, estima-se
   V_T pelo método do Anexo A (C1, C2 em função de n) e registram-se os
   percentis 5 % e 95 % da estimativa. A força do vento é proporcional a V^2,
   então a faixa de força é a faixa de V ao quadrado.

2. Fator de efetividade G_L (8.5.2.4, Figura 17): fração da pressão de
   pico que atua em média ao longo do vão, por não haver correlação total
   das rajadas no comprimento do vão.

3. Efeito do comprimento da linha: se a linha atravessa k trechos com
   ventos extremos independentes entre si, cada um com período de retorno
   T, a probabilidade anual de algum trecho exceder o vento de projeto é
   1 - (1 - 1/T)^k, e o período de retorno "da linha" é o inverso.
   A independência total é um limite superior (ventos sinóticos são
   correlacionados por centenas de km; tormentas, por poucos km).

4. Resfriamento convectivo forçado e ampacidade em vento fraco
   (CIGRE TB 601, 3.5 e Tabela 4: Nu = B1 Re^n, vento perpendicular).
   Condutor CAA 1113 kcmil Bluejay 45/7, D = 31,98 mm, fio externo 3,99 mm
   -> rugosidade Rs = d/[2(D-d)] = 0,071 (> 0,05). Ar a 40 °C de filme,
   nu = 1,7e-5 m2/s (ordem de grandeza; a razão entre casos quase não depende
   dele). A ampacidade varia com a raiz da perda total; aqui, com a
   simplificação de que a convecção domina o balanço (sem radiação e sol),
   I ~ sqrt(P_c). Mostra o efeito da incerteza de +/- 0,5 m/s exigida pela
   OMM para V <= 5 m/s (WMO-No. 8, Vol. I, Anexo 1.A).

Uso: python3 meteorologia.py  -> resultados/meteo_*.csv
"""
import csv
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "resultados")

# ---------------------------------------------------------------- 1. Gumbel
MEDIA, DESVIO = 17.5, 3.2          # m/s, máximos anuais 10 min, 10 m, cat. B
ANOS = [10, 15, 25, 50]
PERIODOS = [50, 150]
N_MC = 20000
SEED = 5422


def c1c2(n):
    """Parâmetros C1 (= desvio de z) e C2 (= média de z) do Anexo A.2.2.1."""
    i = np.arange(1, n + 1)
    z = -np.log(-np.log(i / (n + 1.0)))
    return z.std(), z.mean()      # desvio populacional (1/n), como na norma


def vT(media, desvio, n, T):
    c1, c2 = c1c2(n)
    alfa = c1 / desvio
    beta = media - c2 / alfa
    return beta - math.log(-math.log(1.0 - 1.0 / T)) / alfa


def estudo_gumbel():
    # Gumbel "verdadeira" pelos momentos (n -> infinito)
    a_true = math.pi / (DESVIO * math.sqrt(6.0))
    b_true = MEDIA - 0.5772156649 / a_true
    rng = np.random.default_rng(SEED)
    linhas = []
    for T in PERIODOS:
        v_true = b_true - math.log(-math.log(1.0 - 1.0 / T)) / a_true
        for n in ANOS:
            u = rng.random((N_MC, n))
            x = b_true - np.log(-np.log(u)) / a_true
            c1, c2 = c1c2(n)
            m, s = x.mean(axis=1), x.std(axis=1, ddof=1)
            alfa = c1 / s
            beta = m - c2 / alfa
            est = beta - math.log(-math.log(1.0 - 1.0 / T)) / alfa
            p5, p50, p95 = np.percentile(est, [5, 50, 95])
            linhas.append(dict(
                T=T, n=n, C1=round(c1, 5), C2=round(c2, 5),
                V_verdadeiro=round(v_true, 2),
                V_p5=round(p5, 2), V_p50=round(p50, 2), V_p95=round(p95, 2),
                forca_p5_pct=round(100 * ((p5 / v_true) ** 2 - 1), 1),
                forca_p95_pct=round(100 * ((p95 / v_true) ** 2 - 1), 1)))
    return linhas


# ---------------------------------------------------------------- 2. G_L
def GL(L):
    if L < 200:
        return 1.0
    if L >= 800:
        return 0.858
    return 1.693e-10 * L**3 - 1.093e-7 * L**2 - 0.0002686 * L + 1.057


# ---------------------------------------------------------------- 3. comprimento
def estudo_comprimento():
    linhas = []
    for T in PERIODOS:
        for k in [1, 2, 5, 10, 20]:
            p = 1.0 - (1.0 - 1.0 / T) ** k
            linhas.append(dict(T_trecho=T, k_trechos=k, P_anual=round(p, 4),
                               T_linha=round(1.0 / p, 1)))
    return linhas


# ---------------------------------------------------------------- 4. convecção
D = 31.98e-3
RS = 0.071
NU = 1.7e-5


def nusselt(V):
    re = V * D / NU
    if re < 2650:
        b, n = 0.641, 0.471
    elif RS <= 0.05:
        b, n = 0.178, 0.633
    else:
        b, n = 0.048, 0.800
    return b * re**n, re


def estudo_conveccao():
    ref, _ = nusselt(1.0)
    linhas = []
    for V in [0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 10.0]:
        nu, re = nusselt(V)
        lo, _ = nusselt(max(V - 0.5, 0.1))
        hi, _ = nusselt(V + 0.5)
        linhas.append(dict(
            V=V, Re=round(re), Pc_rel_1ms=round(nu / ref, 3),
            Pc_menos05_pct=round(100 * (lo / nu - 1), 1),
            Pc_mais05_pct=round(100 * (hi / nu - 1), 1),
            I_menos05_pct=round(100 * (math.sqrt(lo / nu) - 1), 1),
            I_mais05_pct=round(100 * (math.sqrt(hi / nu) - 1), 1)))
    return linhas


def grava(nome, linhas):
    with open(os.path.join(OUT, nome), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    # conferência com a Tabela A.1 da norma (n = 10: C1 = 0,94963; C2 = 0,49521)
    c1, c2 = c1c2(10)
    assert abs(c1 - 0.94963) < 1e-4 and abs(c2 - 0.49521) < 1e-4, (c1, c2)
    g = estudo_gumbel()
    grava("meteo_gumbel.csv", g)
    grava("meteo_GL.csv", [dict(L=L, GL=round(GL(L), 3)) for L in
                           [100, 200, 300, 400, 500, 600, 700, 800, 1000]])
    grava("meteo_comprimento.csv", estudo_comprimento())
    grava("meteo_conveccao.csv", estudo_conveccao())
    for nome in ["gumbel", "GL", "comprimento", "conveccao"]:
        print(open(os.path.join(OUT, f"meteo_{nome}.csv")).read())
