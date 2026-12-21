#!/usr/bin/env python3
"""Campos elétrico e magnético, gradiente superficial, corona visual,
radiointerferência (RI) e ruído audível (RA) por classe de tensão
(NBR 5422:2024, Seção 10). Guia de Aplicação da NBR 5422, cap. 10.

Método
  - Cargas por coeficientes de potencial de Maxwell, com imagens no solo
    perfeitamente condutor; cada fase em feixe é substituída pelo condutor de
    raio equivalente r_eq = (n r R^(n-1))^(1/n), R = s / (2 sen(pi/n)).
    Para-raios desprezados (reduzem o gradiente em poucos por cento).
  - Gradiente médio do subcondutor g_m = q / (n 2 pi eps0 r); gradiente
    máximo g_max = g_m [1 + (n-1) r / R] (Markt e Mengele).
  - Corona visual (Peek): E_v = 30 m delta [1 + 0,301 / sqrt(delta r)] kV/cm
    de crista, r em cm; m = 0,82 (cabo encordoado), delta = 1; dividido por
    raiz(2) para comparar com o gradiente eficaz.
  - RI: fórmula CIGRE, tempo bom, 0,5 MHz, condutores envelhecidos
    (CISPR TR 18-3:2017, 5.3): E = 3,5 g_max + 12 r - 33 log10(D/20) - 30
    dB(uV/m), g_max em kV/cm eficaz, r em cm, D distância direta à fase (m).
    Combinação das fases: se uma excede as outras em 3 dB ou mais, vale ela;
    senão, média das duas maiores + 1,5 dB.
  - RA: fórmula BPA (Chartier e Stearns, 1981), chuva, L50:
    SLA = 120 log g + k log n + 55 log d - 11,4 log D + AN0, d em cm, D em m;
    n < 3: k = 0, AN0 = -115,4; n >= 3: k = 26,4, AN0 = -128,4.
    Soma energética das fases.
  - Campo elétrico a 1,5 m do solo (10.1.4.1) e campo magnético por
    Biot-Savart (sem correntes de retorno pelo solo), valores eficazes.

Premissas ILUSTRATIVAS: geometria horizontal (fases em -b, 0, +b) e largura
de faixa do script faixa.py; altura média das fases h; altura mínima no meio
do vão h_min = h - f/3 (catenária: altura média = mínima + f/3); tensão Um;
corrente de 1 A/kcmil por subcondutor, perto da capacidade térmica usual
(só para ordem de grandeza do campo magnético); feixe com espaçamento de 457 mm; sinal mínimo de
rádio AM de 66 dB(uV/m) para a relação sinal/ruído (premissa, como no exemplo
de 230 kV). Os números servem para ordem de grandeza, não para projeto.

Uso: python3 campos.py  -> resultados/campos.csv
"""
import csv
import math
import os

import numpy as np

import cabos
import faixa

HERE = os.path.dirname(os.path.abspath(__file__))
EPS0 = 8.854e-12
A = np.exp(2j * np.pi / 3)
S_FEIXE = 0.457          # m, espaçamento entre subcondutores
M_SUP, DELTA = 0.82, 1.0
SINAL_AM = 66.0          # dB(uV/m), premissa
E_OCUP, E_PUB = 8.33, 4.17     # kV/m, ANEEL REN 915/2021
B_OCUP, B_PUB = 1000.0, 200.0  # uT


def raio_equivalente(r, n):
    if n == 1:
        return r, 0.0
    R = S_FEIXE / (2.0 * math.sin(math.pi / n))
    return (n * r * R ** (n - 1)) ** (1.0 / n), R


def cargas(xs, ys, reqs, Vf):
    n = len(xs)
    P = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            P[i, j] = (math.log(2 * ys[i] / reqs[i]) if i == j else
                       math.log(math.hypot(xs[i] - xs[j], ys[i] + ys[j])
                                / math.hypot(xs[i] - xs[j], ys[i] - ys[j])))
    P /= 2 * math.pi * EPS0
    return np.linalg.solve(P, np.array([Vf, Vf * A ** 2, Vf * A], dtype=complex))


def campo_E(q, xs, ys, x, y0=1.5):
    ex = ey = 0j
    for k in range(len(q)):
        for s, yk in ((1, ys[k]), (-1, -ys[k])):
            dx, dy = x - xs[k], y0 - yk
            r2 = dx * dx + dy * dy
            ex += s * q[k] / (2 * math.pi * EPS0) * dx / r2
            ey += s * q[k] / (2 * math.pi * EPS0) * dy / r2
    return math.sqrt(abs(ex) ** 2 + abs(ey) ** 2) / 1e3   # kV/m


def campo_B(I, xs, ys, x, y0=1.5):
    Iv = [I, I * A ** 2, I * A]
    bx = by = 0j
    for k in range(3):
        dx, dy = x - xs[k], y0 - ys[k]
        r2 = dx * dx + dy * dy
        bx += 2e-7 * Iv[k] * (-dy) / r2
        by += 2e-7 * Iv[k] * dx / r2
    return math.sqrt(abs(bx) ** 2 + abs(by) ** 2) * 1e6    # uT


def perfil_E(um, b, h, req):
    xs, ys = [-b, 0.0, b], [h] * 3
    q = cargas(xs, ys, [req] * 3, um * 1e3 / math.sqrt(3))
    return q, xs, ys


def gradiente(um, b, h, r, n):
    req, R = raio_equivalente(r, n)
    q, _, _ = perfil_E(um, b, h, req)
    gm = [abs(qk) / (n * 2 * math.pi * EPS0 * r) / 1e5 for qk in q]   # kV/cm
    return [g * (1 + (n - 1) * r / R) if n > 1 else g for g in gm]


def ri_cigre(g, r_cm, D):
    return 3.5 * g + 12.0 * r_cm - 33.0 * math.log10(D / 20.0) - 30.0


def combina_ri(v):
    v = sorted(v, reverse=True)
    return v[0] if v[0] - v[1] >= 3.0 else (v[0] + v[1]) / 2.0 + 1.5


def ra_bpa(g, d_cm, n, D):
    k, an0 = (0.0, -115.4) if n < 3 else (26.4, -128.4)
    return 120 * math.log10(g) + k * math.log10(n) + 55 * math.log10(d_cm) - 11.4 * math.log10(D) + an0


def h_minima_E(um, b, req, borda):
    """Menor altura mínima que atende 8,33 kV/m sob a linha e 4,17 kV/m na borda."""
    def ok(h):
        q, xs, ys = perfil_E(um, b, h, req)
        emax = max(campo_E(q, xs, ys, x) for x in np.arange(0.0, borda + 0.01, 0.25))
        return emax <= E_OCUP and campo_E(q, xs, ys, borda) <= E_PUB
    lo, hi = 1.5, 40.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    return hi


def calcula():
    out = []
    for r in faixa.calcula():
        if r["config"] != "horizontal":
            continue
        un, um = r["Un_kV"], r["Um_kV"]
        nome = r["cabo"].split(" x ")[-1]
        n = int(r["cabo"].split(" x ")[0]) if " x " in r["cabo"] else 1
        c = cabos.por_nome(nome)
        d_cm = c["d_mm"] / 10.0
        r_cm = d_cm / 2.0
        b, h, f = r["b_m"], r["h_m"], r["flecha_m"]
        borda = r["L_adot_m"] / 2.0
        hmin = max(h - f / 3.0, 6.0)
        req, _ = raio_equivalente(r_cm / 100.0, n)
        # gradiente na altura média (o que governa corona ao longo do vão)
        g = gradiente(um, b, h, r_cm / 100.0, n)
        gmax = max(g)
        ev = 30.0 * M_SUP * DELTA * (1 + 0.301 / math.sqrt(DELTA * r_cm)) / math.sqrt(2)
        xs = [-b, 0.0, b]
        ri = combina_ri([ri_cigre(gk, r_cm, math.hypot(borda - x, h)) for gk, x in zip(g, xs)])
        ra = 10 * math.log10(sum(10 ** (ra_bpa(gk, d_cm, n, math.hypot(borda - x, h - 1.5)) / 10)
                                 for gk, x in zip(g, xs)))
        # campos a 1,5 m, meio do vão
        q, xq, yq = perfil_E(um, b, hmin, req)
        xg = np.arange(0.0, borda + 0.01, 0.25)
        E = [campo_E(q, xq, yq, x) for x in xg]
        I = n * c["kcmil"] * 1.0
        B = [campo_B(I, xq, yq, x) for x in xg]
        out.append(dict(Un_kV=un, Um_kV=um, cabo=r["cabo"], n=n, d_mm=c["d_mm"], b_m=b,
                        h_med_m=h, h_min_m=hmin, faixa_m=r["L_adot_m"],
                        g_max_kVcm=gmax, Ev_kVcm=ev, g_Ev=gmax / ev,
                        RI_borda_dBuVm=ri, SNR_dB=SINAL_AM - ri, RA_borda_dBA=ra,
                        E_max_kVm=max(E), E_borda_kVm=E[-1], I_A=I,
                        B_max_uT=max(B), B_borda_uT=B[-1],
                        h_min_req_E_m=h_minima_E(um, b, req, borda)))
    return out


def main():
    res = calcula()
    os.makedirs(os.path.join(HERE, "resultados"), exist_ok=True)
    with open(os.path.join(HERE, "resultados", "campos.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(res[0].keys()))
        w.writeheader()
        for r in res:
            w.writerow({k: ("%.2f" % v if isinstance(v, float) else v) for k, v in r.items()})
    for r in res:
        print("%3d kV %-12s g=%5.2f Ev=%5.2f (%.2f) RI=%5.1f SNR=%5.1f RA=%5.1f "
              "E=%5.2f/%4.2f B=%6.1f/%5.1f hmin=%5.2f hreq=%5.2f faixa=%3d"
              % (r["Un_kV"], r["cabo"], r["g_max_kVcm"], r["Ev_kVcm"], r["g_Ev"],
                 r["RI_borda_dBuVm"], r["SNR_dB"], r["RA_borda_dBA"], r["E_max_kVm"],
                 r["E_borda_kVm"], r["B_max_uT"], r["B_borda_uT"], r["h_min_m"],
                 r["h_min_req_E_m"], r["faixa_m"]))


if __name__ == "__main__":
    main()
