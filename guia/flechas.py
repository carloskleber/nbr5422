#!/usr/bin/env python3
"""Comparação de flechas: cabo x vão x temperatura (Guia de Aplicação da NBR 5422).

Premissas (ilustrativas):
  - Vão nivelado e isolado; catenária exata.
  - Estado de referência: temperatura média das mínimas diárias do mês mais
    frio t_ref = 15 °C, condição inicial, sem vento, com o parâmetro da
    catenária H/p = 1125 m, limite da Tabela 16 da NBR 5422:2024 para
    terreno de categoria B e cabo singelo sem proteção contra vibrações (11.3.1).
  - Para comparação, um segundo critério de referência no estilo da
    NBR 5422:1985: tração a 15 °C igual a 18 % da carga de ruptura (EDS),
    valor ilustrativo dentro da faixa de 14 % a 21 % que aquela versão usava.
  - Mudança de estado pela igualdade de comprimentos (modelo linear elástico
    e térmico, um único módulo E e um único alfa por cabo):
        S(H2, t2) = S(H1, t1) [1 + alfa (t2 - t1)] (1 + H2/EA) / (1 + H1/EA),
    com S(H) = (2H/p) senh(pL/2H) e flecha f = (H/p)[cosh(pL/2H) - 1].
  - Sem fluência: os valores são da condição inicial. A NBR 5422 (11.2.5) pede
    a condição final com fluência de 10 anos para as temperaturas de projeto;
    a fluência aumenta as flechas (ver CIGRE TB 324).

Uso: python3 flechas.py  -> resultados/flechas.csv
"""
import csv
import math
import os

import cabos

HERE = os.path.dirname(os.path.abspath(__file__))

T_REF = 15.0
HP_REF = 1125.0
EDS_REF = 0.18
CRITERIOS = ["H/p 1125 m", "EDS 18 %"]
VAOS = [200.0, 300.0, 400.0, 500.0, 600.0]
TEMPS = [15.0, 50.0, 75.0, 90.0]
CABOS = ["Linnet", "Grosbeak", "Drake", "Rail", "Bluejay",
         "Tulip", "Arbutus", "Canton", "Flint", "Greeley"]


def comprimento(H, p, L):
    return 2.0 * H / p * math.sinh(p * L / (2.0 * H))


def flecha(H, p, L):
    return H / p * (math.cosh(p * L / (2.0 * H)) - 1.0)


def mudanca_estado(c, L, H1, t1, t2):
    p, EA, a = c["p_Nm"], c["EA_kN"] * 1e3, c["alfa"]
    s1 = comprimento(H1, p, L)

    def g(H2):
        return comprimento(H2, p, L) - s1 * (1 + a * (t2 - t1)) * (1 + H2 / EA) / (1 + H1 / EA)

    lo, hi = 0.05 * H1, 5.0 * H1
    for _ in range(200):               # bissecção: g decresce com H2
        mid = 0.5 * (lo + hi)
        if g(mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def calcula():
    linhas = []
    for nome in CABOS:
        c = cabos.por_nome(nome)
        for crit in CRITERIOS:
          H1 = HP_REF * c["p_Nm"] if crit.startswith("H/p") else EDS_REF * c["RTS_kN"] * 1e3
          for L in VAOS:
            for t in TEMPS:
                H = mudanca_estado(c, L, H1, T_REF, t)
                linhas.append(dict(criterio=crit, material=c["material"], cabo=nome, vao_m=L, t_C=t,
                                   H_kN=H / 1e3, H_p_m=H / c["p_Nm"],
                                   pct_RTS=100.0 * H / (c["RTS_kN"] * 1e3),
                                   flecha_m=flecha(H, c["p_Nm"], L)))
    return linhas


def main():
    out = os.path.join(HERE, "resultados")
    os.makedirs(out, exist_ok=True)
    linhas = calcula()
    cols = ["criterio", "material", "cabo", "vao_m", "t_C", "H_kN", "H_p_m", "pct_RTS", "flecha_m"]
    with open(os.path.join(out, "flechas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in linhas:
            w.writerow({k: ("%.3f" % v if isinstance(v, float) else v) for k, v in r.items()})
    for r in linhas:
        if r["vao_m"] == 400.0 and r["t_C"] in (15.0, 90.0):
            print("%-10s %-9s L=400 t=%3.0f  H/p=%6.0f m  %%RTS=%4.1f  f=%6.2f m"
                  % (r["criterio"], r["cabo"], r["t_C"], r["H_p_m"], r["pct_RTS"], r["flecha_m"]))


if __name__ == "__main__":
    main()
