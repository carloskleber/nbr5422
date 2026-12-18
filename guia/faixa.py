#!/usr/bin/env python3
"""Largura da faixa de passagem pelo critério do balanço (NBR 5422:2024, 17.2.2),
por tensão e por configuração das fases (Guia de Aplicação da NBR 5422).

L = 2 (b + d + D)  fases simétricas em relação ao eixo do suporte (17.2.2.5.1)
L = 2 (d + D)      todas as fases de um mesmo lado do eixo (17.2.2.5.2)

  b  distância do eixo do suporte à fixação do condutor mais afastado
  d  (f + Li) sen(beta_max): projeção horizontal da flecha e da cadeia em balanço
  D  distância horizontal de segurança, 9.4.1 com kg = 1,28 e Kcs = 1,35 (Em1)

Premissas ILUSTRATIVAS (não são de nenhum projeto real):
  - Clima: o mesmo do exemplo da LT 230 kV do guia (série hipotética de máximos
    anuais de 10 min a 10 m, categoria B, Ktur = 1,12): Vp10 = 19,06 / 25,25 /
    30,67 m/s para T = 2 / 10 / 50 anos. Vp30 = Kint Kalt Krug Vp (8.2.2.1, Em1),
    com Kint = 1,22 e Krug = 1 (categoria B) e Kalt = (h/10)^0,16 na altura
    média das fases h. Temperatura ambiente máxima 34 °C; nível do mar.
  - Ângulo de balanço por 8.9 (beta_max = beta + 2 sigma), vão de vento igual ao
    vão gravante. Em feixes, o ângulo é o do subcondutor (8.9.2).
  - Flecha a 34 °C, condição inicial (sem fluência), a partir de H/p = 1125 m a
    15 °C (ver flechas.py). O valor da Tabela 16 vale para cabos singelos sem
    proteção; nos feixes é só uma referência comum.
  - Cadeia de suspensão em I de isoladores U120B (passo 146 mm, distância de
    escoamento 295 mm), número pela distância de escoamento específica unificada
    de 27,8 mm/kV sobre Um/raiz(3) (IEC 60815-1, poluição leve), mais 0,5 m de
    ferragens.
  - Braço da torre: a = Li sen(beta_t) + c + w/2, com c = maior entre a distância
    fase-terra de frequência fundamental (balanço de 10 anos) e a de frente lenta
    (balanço de 2 anos), ambas da Seção 9 com kg = 1,25 e Kcs = 1,20, e w a
    largura do mastro. Configurações: horizontal b = 2a; triangular (delta)
    b = a; vertical com todas as fases de um lado, b não entra (17.2.2.5.2).

Uso: python3 faixa.py  -> resultados/faixa.csv
"""
import csv
import math
import os

import cabos
import flechas
import nbr5422_clearances as nb

HERE = os.path.dirname(os.path.abspath(__file__))
ATM = nb.Atmosphere(delta=1.0, hc=1.0)

VP10 = {2: 19.06, 10: 25.25, 50: 30.67}       # m/s, 10 min, 10 m (exemplo 230 kV)
KINT30, KRUG, ALFA_RUG = 1.22, 1.0, 0.16       # categoria B (Tab. 9, 4.9.4)
T_AMB_MAX = 34.0
RHO = 1.225 * 288.15 / (T_AMB_MAX + 273.15)    # 4.7, nível do mar

USCD = 27.8          # mm/kV, IEC 60815-1, classe b (leve)
DISCO_PASSO, DISCO_ESC = 0.146, 295.0
FERRAGENS = 0.5

# Un, Um, cabo, n subcondutores, vão (m), altura média das fases (m), largura do mastro (m)
LINHAS = [
    (69,  72.5, "Linnet",   1, 250.0, 12.0, 1.0),
    (138, 145.0, "Grosbeak", 1, 350.0, 15.0, 1.0),
    (230, 242.0, "Bluejay",  1, 450.0, 18.0, 1.5),
    (345, 362.0, "Rail",     2, 450.0, 20.0, 1.5),
    (440, 460.0, "Grosbeak", 4, 450.0, 22.0, 2.0),
    (500, 550.0, "Rail",     4, 450.0, 24.0, 2.0),
    (765, 800.0, "Bluejay",  4, 500.0, 28.0, 2.5),
]


def balanco(c, T, h):
    """8.9.1 a 8.9.4: retorna (V30, beta, beta_max) em m/s e graus."""
    V = KINT30 * (h / 10.0) ** ALFA_RUG * KRUG * VP10[T]
    q0 = 0.5 * RHO * V * V
    K = 1.0 if V < 10.0 else 0.3 + 3.68 * math.exp(-0.163 * V)
    beta = math.degrees(math.atan(K * q0 * c["d_mm"] / 1e3 / c["p_Nm"]))
    sig = 2.25 * (1.0 - math.exp(-V * V / 230.0))
    return V, beta, beta + 2.0 * sig


def cadeia(um):
    n = math.ceil(USCD * um / math.sqrt(3.0) / DISCO_ESC)
    return n, n * DISCO_PASSO + FERRAGENS


def calcula():
    linhas = []
    for un, um, nome, nsub, vao, h, w in LINHAS:
        c = cabos.por_nome(nome)
        n_iso, Li = cadeia(um)
        # janela da torre
        _, _, b10 = balanco(c, 10, h)
        _, _, b2 = balanco(c, 2, h)
        c_ff = nb.d_ff_pg(un, um / un, 1.25, ATM)
        c_fl = nb.d_fl_pg(un, nb.fsfl_table14(un), 1.20, 1.25, ATM)
        a = max(Li * math.sin(math.radians(b10)) + c_ff,
                Li * math.sin(math.radians(b2)) + c_fl) + w / 2.0
        # faixa
        V50, _, b50 = balanco(c, 50, h)
        H = flechas.mudanca_estado(c, vao, flechas.HP_REF * c["p_Nm"], flechas.T_REF, T_AMB_MAX)
        f = flechas.flecha(H, c["p_Nm"], vao)
        d = (f + Li) * math.sin(math.radians(b50))
        D = nb.d_fl_pg(un, nb.fsfl_table14(un), 1.35, 1.28, ATM)
        for config, b in (("horizontal", 2.0 * a), ("triangular", a), ("vertical", 0.0)):
            L = 2.0 * (b + d + D)
            linhas.append(dict(Un_kV=un, Um_kV=um, cabo="%d x %s" % (nsub, nome) if nsub > 1 else nome,
                               vao_m=vao, h_m=h, n_isol=n_iso, Li_m=Li, a_m=a,
                               V30_50a_ms=V50, beta_max_graus=b50, flecha_m=f,
                               config=config, b_m=b, d_m=d, D_m=D, L_m=L,
                               L_adot_m=2.0 * math.ceil(L / 2.0)))
    return linhas


def main():
    out = os.path.join(HERE, "resultados")
    os.makedirs(out, exist_ok=True)
    linhas = calcula()
    cols = list(linhas[0].keys())
    with open(os.path.join(out, "faixa.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in linhas:
            w.writerow({k: ("%.2f" % v if isinstance(v, float) else v) for k, v in r.items()})
    for r in linhas:
        print("%3d kV %-14s %-10s Li=%4.2f a=%4.2f b=%5.2f d=%5.2f D=%4.2f L=%5.1f m (beta %4.1f, f %5.2f)"
              % (r["Un_kV"], r["cabo"], r["config"], r["Li_m"], r["a_m"], r["b_m"],
                 r["d_m"], r["D_m"], r["L_m"], r["beta_max_graus"], r["flecha_m"]))


if __name__ == "__main__":
    main()
