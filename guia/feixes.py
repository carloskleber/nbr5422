#!/usr/bin/env python3
"""Efeito do feixe de condutores sobre a potência natural e o gradiente superficial
(Guia de Aplicação da NBR 5422, cap. 11 "Cabos", seção "Feixes de condutores").

Caso ilustrativo, NÃO é o projeto de uma linha real:
  - linha de 500 kV (tensão de operação 500 kV eficaz, fase-fase), circuito simples;
  - fases em triângulo com distância média geométrica entre fases Dm = 8,5 m
    (da ordem das linhas de 500 kV em delta, p. ex. 7,3 m x 7,5 m na LT 500 kV
    Interligação Norte/Sul III, Machado et al., SNPTEE 2007);
  - subcondutor CAA Rail 954 kcmil 45/7 (d = 29,59 mm, fios de Al de 3,698 mm,
    alma de 7,399 mm; Southwire SPEC 80100, ASTM B232);
  - feixe simétrico (subcondutores nos vértices de um polígono regular de lado s).

Modelo (linha transposta, sem efeito do solo e dos para-raios):
  RMG do subcondutor: calculado da geometria dos 45 fios de alumínio
      (camadas de 9, 15 e 21 fios; a alma de aço é desprezada), com
      RMG de cada fio = r_fio * exp(-1/4).
  Raio do círculo do feixe:       R = s / (2 sen(pi/n))
  Raio equivalente (indutância):  Req_L = (n * RMG * R^(n-1))^(1/n)
  Raio equivalente (capacitância): Req_C = (n * r * R^(n-1))^(1/n)
  L1 = 2e-7 ln(Dm/Req_L) H/m;  C1 = 2 pi eps0 / ln(Dm/Req_C) F/m
  Zc = sqrt(L1/C1);  potência natural (SIL) = U^2 / Zc
  Gradiente médio do subcondutor: g_med = q / (2 pi eps0 n r), q = C1 U/sqrt(3)
  Gradiente máximo (Markt e Mengele): g_max = g_med [1 + (n-1) r / R]
  (valores eficazes, kV/cm). O efeito do solo aumenta C1 em alguns por cento e
  as fases externas e central diferem entre si; para o projeto, usar o cálculo
  com as imagens e a geometria real (cap. 10 do guia; EPRI 2005, cap. 4 e 8).

Referências:
  EPRI, AC Transmission Line Reference Book - 200 kV and Above, 3. ed., 2005.
  Southwire, SPEC 80100 - ACSR, ASTM B232.
  https://cabletechsupport.southwire.com/tile/23/spec/80100/?country=US

Uso: python3 feixes.py  -> resultados/feixes.csv
"""
import csv
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EPS0 = 8.854187817e-12
IN = 0.0254

U = 500e3          # V eficaz, fase-fase
DM = 8.5           # m, distância média geométrica entre fases

# CAA Rail 954 kcmil 45/7 (Southwire SPEC 80100)
D_COND = 1.165 * IN
D_AL = 0.1456 * IN
D_ALMA = 0.2913 * IN
CAMADAS_AL = (9, 15, 21)


def rmg_subcondutor():
    """RMG dos fios de alumínio pela definição (produto das distâncias)."""
    a = D_AL / 2
    fios = []
    for k, nf in enumerate(CAMADAS_AL):
        rc = D_ALMA / 2 + a * (2 * k + 1)
        fase = 0.0 if k % 2 == 0 else math.pi / nf
        fios += [(rc * math.cos(2 * math.pi * i / nf + fase),
                  rc * math.sin(2 * math.pi * i / nf + fase)) for i in range(nf)]
    N = len(fios)
    soma = 0.0
    for i, (xi, yi) in enumerate(fios):
        for j, (xj, yj) in enumerate(fios):
            d = a * math.exp(-0.25) if i == j else math.hypot(xi - xj, yi - yj)
            soma += math.log(d)
    return math.exp(soma / N ** 2)


def caso(n, s, rmg):
    r = D_COND / 2
    if n == 1:
        R = 0.0
        req_l, req_c = rmg, r
    else:
        R = s / (2 * math.sin(math.pi / n))
        req_l = (n * rmg * R ** (n - 1)) ** (1 / n)
        req_c = (n * r * R ** (n - 1)) ** (1 / n)
    L1 = 2e-7 * math.log(DM / req_l)
    C1 = 2 * math.pi * EPS0 / math.log(DM / req_c)
    zc = math.sqrt(L1 / C1)
    sil = U ** 2 / zc
    q = C1 * U / math.sqrt(3)
    g_med = q / (2 * math.pi * EPS0 * n * r) / 1e5      # kV/cm
    g_max = g_med * (1 + (n - 1) * r / R) if n > 1 else g_med
    return dict(n=n, s_m=s, R_m=round(R, 4), Req_L_mm=round(req_l * 1e3, 1),
                Req_C_mm=round(req_c * 1e3, 1),
                L1_mHkm=round(L1 * 1e6, 4), C1_nFkm=round(C1 * 1e12, 3),
                X1_ohmkm=round(2 * math.pi * 60 * L1 * 1e3, 4),
                Zc_ohm=round(zc, 1), SIL_MW=round(sil / 1e6, 0),
                gmed_kVcm=round(g_med, 2), gmax_kVcm=round(g_max, 2))


def main():
    rmg = rmg_subcondutor()
    print("RMG Rail (Al, 45 fios) = %.2f mm  (r = %.2f mm, RMG/r = %.3f)"
          % (rmg * 1e3, D_COND / 2 * 1e3, rmg / (D_COND / 2)))
    casos = [(1, 0.0), (2, 0.457), (3, 0.457), (4, 0.457), (6, 0.457),
             (4, 0.30), (4, 0.60), (4, 0.80), (4, 0.95), (4, 1.20), (4, 1.50)]
    linhas = [caso(n, s, rmg) for n, s in casos]
    os.makedirs(os.path.join(HERE, "resultados"), exist_ok=True)
    with open(os.path.join(HERE, "resultados", "feixes.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    for l in linhas:
        print("n=%d s=%.3f  Zc=%6.1f  SIL=%5.0f MW  gmax=%5.2f kV/cm"
              % (l["n"], l["s_m"], l["Zc_ohm"], l["SIL_MW"], l["gmax_kVcm"]))


if __name__ == "__main__":
    main()
