#!/usr/bin/env python3
"""Estudo comparativo de distancias de seguranca, LTs CA 69 a 765 kV.

Fontes comparadas
  NBR 5422:1985  metodo convencional (10.2.1, 10.3.1) e alternativo (10.2.2, 10.3.2)
  NBR 5422:2024 + Emenda 1:2024 (7.2, 7.3, 9, 17.2.2.5)
  EN 50341-1:2012 5.5, 5.9 e Anexo E (Del teorico) e Tabela 5.6 (Del empirico)
  NESC (IEEE C2) Regra 232 / Tabela 232-1 (via RUS Bulletin 1724E-200, Tab. 4-1)
  CIGRE TB 348 (2008) 3.2.2 e 3.3.1, formulacao do TB 72

Grupos: A internas no suporte; B externas (solo e obstaculos); C faixa (termo D);
D linha viva (reaproveitado de nbr5422_clearances.py).

Uso:  python3 distancias.py            -> CSVs em resultados/
Somente Python 3, sem pacotes externos.
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nbr5422_clearances as nb  # noqa: E402

SQ2, SQ3 = math.sqrt(2.0), math.sqrt(3.0)

SRC85C = "NBR5422_1985_conv"
SRC85A = "NBR5422_1985_alt"
SRC24 = "NBR5422_2024_Em1"
SRCENT = "EN50341-1_AnexoE"
SRCENE = "EN50341-1_Tab5.6"
SRCNE = "NESC_232"
SRCTB = "CIGRE_TB348_TB72"
SOURCES = [SRC85C, SRC85A, SRC24, SRCENT, SRCENE, SRCNE, SRCTB]

# Cenarios atmosfericos
SCEN = {
    "std": dict(alt=0.0, atm=nb.Atmosphere(delta=1.0, hc=1.0)),
    "alt1000": dict(alt=1000.0, atm=nb.Atmosphere.site(1000.0, -20.0, -45.0, wet=True)),
}

# Kcs da parcela eletrica (Tabela 6)
KCS_TIP, KCS_LIM = 1.35, 1.25


# --------------------------------------------------------------------------
# NBR 5422:1985
# --------------------------------------------------------------------------
def n85_conv(a, du, alt):
    """10.3.1: D = a + 0,01 (Du/sqrt3 - 50) se U > 87 kV; 10.3.1.2 altitude."""
    if du <= 87.0:
        return a
    s = 0.01 * (du / SQ3 - 50.0)
    if alt > 1000.0:
        s *= 1.0 + 0.03 * (alt - 1000.0) / 300.0
    return a + s


def n85_alt(a1, c, k, du, pu, alt, vl=0.0):
    """10.3.2: D = a1 + [((sqrt2 Du/sqrt3) Pu + VL) a2 / (500 k)]^1,667 b c,
    a2 = 1,15, b = 1,03; 10.3.2.4 altitude > 450 m: +3 %/300 m na 2a parcela.
    Piso de 10.3.2.1 aplicado pelo chamador."""
    v = (SQ2 * du / SQ3 * pu + vl) * 1.15 / (500.0 * k)
    s = v ** 1.667 * 1.03 * c
    if alt > 450.0:
        s *= 1.0 + 0.03 * (alt - 450.0) / 300.0
    return a1 + s


def n85_int_pg_conv(du, alt):
    """Tabela 4: partes vivas a elementos do suporte, D = 0,03 + 0,005 Du;
    10.2.1.3 altitude > 1000 m: +3 %/300 m na 2a parcela."""
    s = 0.005 * du
    if alt > 1000.0:
        s *= 1.0 + 0.03 * (alt - 1000.0) / 300.0
    return 0.03 + s


def n85_int_pp_conv(du, alt):
    """Tabela 4: fases de circuitos diferentes, termo a) D = 0,22 + 0,01 Du
    (o termo b) depende da flecha e nao e calculado)."""
    s = 0.01 * du
    if alt > 1000.0:
        s *= 1.0 + 0.03 * (alt - 1000.0) / 300.0
    return 0.22 + s


def n85_int_pg_alt(du, pu, alt, a=1.15):
    """10.2.2.4 com 10.2.2.1: D = [V Pu a / (500 k)]^1,667 b, k = 1,2, b = 1,03,
    V = crista fase-terra; 10.2.2.5 altitude > 450 m."""
    v = SQ2 * du / SQ3
    d = (v * pu * a / (500.0 * 1.2)) ** 1.667 * 1.03
    if alt > 450.0:
        d *= 1.0 + 0.03 * (alt - 450.0) / 300.0
    return d


# --------------------------------------------------------------------------
# NBR 5422:2024 + Em1: parcela eletrica (7.2.5.1 -> 9.4.1)
# --------------------------------------------------------------------------
def pe(un, kg, kcs, atm):
    return nb.d_fl_pg(un, nb.fsfl_table14(un), kcs, kg, atm)


def nbr_vertical(pbv, kg, un, atm):
    """Retorna dict com 2024+Em1 (7.2.2, 7.2.3)."""
    pt, pl = pe(un, kg, KCS_TIP, atm), pe(un, kg, KCS_LIM, atm)
    dv_lim_n = pbv + 0.60 + pl
    r = {
        "2024_tip_n": max(pbv + 0.90 + pt, dv_lim_n + 0.90),   # 7.2.2.1
        "2024_lim_n": dv_lim_n,                                 # 7.2.2.2
        "2024_tip_s": pbv + 0.60 + pt,                          # 7.2.3.1
        "2024_lim_s": pbv + pl,                                 # 7.2.3.2
        "Pe_tip": pt, "Pe_lim": pl,
    }
    return r


# --------------------------------------------------------------------------
# EN 50341-1:2012 Anexo E
# --------------------------------------------------------------------------
KA_ALT = [0, 100, 300, 500, 1000, 1500, 2000, 2500, 3000]
KA_TAB = [  # colunas: <=200, 201-400, 401-700, 701-1100, >1100 kV (Tabela E.2)
    [1.000, 1.000, 1.000, 1.000, 1.000],
    [0.994, 0.995, 0.997, 0.998, 0.999],
    [0.982, 0.985, 0.990, 0.993, 0.996],
    [0.970, 0.975, 0.982, 0.987, 0.992],
    [0.938, 0.946, 0.959, 0.970, 0.978],
    [0.904, 0.915, 0.934, 0.948, 0.960],
    [0.870, 0.883, 0.906, 0.923, 0.938],
    [0.834, 0.849, 0.875, 0.896, 0.913],
    [0.798, 0.815, 0.844, 0.867, 0.885],
]


def en_ka(alt, ucw):
    col = 0 if ucw <= 200 else 1 if ucw <= 400 else 2 if ucw <= 700 else \
        3 if ucw <= 1100 else 4
    for i in range(len(KA_ALT) - 1):
        if KA_ALT[i] <= alt <= KA_ALT[i + 1]:
            t = (alt - KA_ALT[i]) / (KA_ALT[i + 1] - KA_ALT[i])
            return KA_TAB[i][col] + t * (KA_TAB[i + 1][col] - KA_TAB[i][col])
    return KA_TAB[-1][col]


EN_KCS = 1.05                      # E.2.2
EN_KZ_FF, EN_KZ_SF, EN_KZ_PF = 0.961, 0.922, 0.910


def en_kgff(kg):
    return 0.74 + 0.26 * kg


def en_kgpf(kg):
    return 1.35 * kg - 0.35 * kg ** 2


def en_del_ff(u90, kg, alt):
    return u90 / (530.0 * en_ka(alt, u90) * EN_KZ_FF * en_kgff(kg))


def en_dpp_ff(u90, kg, alt):
    u = 1.2 * u90
    return u / (530.0 * en_ka(alt, u) * EN_KZ_FF * en_kgff(kg))


def en_del_sf(u2, kg, alt):
    u = EN_KCS * u2
    return 2.174 * (math.exp(u / (1080.0 * en_ka(alt, u) * EN_KZ_SF * kg)) - 1.0)


def en_dpp_sf(u2, kg, alt):
    u = 1.4 * EN_KCS * u2
    return 2.174 * (math.exp(u / (1080.0 * en_ka(alt, u) * EN_KZ_SF * kg)) - 1.0)


def en_d50_pe(us, kg, alt):
    ka = en_ka(alt, SQ2 * us / SQ3)
    return 1.642 * (math.exp(us / (750.0 * SQ3 * ka * EN_KZ_PF * en_kgpf(kg))) - 1.0) ** 0.83


def en_d50_pp(us, kg, alt):
    ka = en_ka(alt, SQ2 * us)
    return 1.642 * (math.exp(us / (750.0 * ka * EN_KZ_PF * en_kgpf(kg))) - 1.0) ** 0.83


def en_del_theory(us, u90, u2, kg, alt):
    """Del externo/interno: maior entre frente rapida e (Us > 245 kV) frente lenta
    (E.2.2: frente lenta so na faixa II)."""
    d = en_del_ff(u90, kg, alt)
    if us > 245.0:
        d = max(d, en_del_sf(u2, kg, alt))
    return d


def en_dpp_theory(us, u90, u2, kg, alt):
    d = en_dpp_ff(u90, kg, alt)
    if us > 245.0:
        d = max(d, en_dpp_sf(u2, kg, alt))
    return d


EN_T56 = [(72.5, 0.70, 0.80), (100, 0.90, 1.05), (123, 1.00, 1.15),
          (145, 1.20, 1.40), (170, 1.30, 1.50), (245, 1.70, 2.00),
          (300, 2.10, 2.40), (420, 2.80, 3.20), (525, 3.50, 4.00),
          (765, 4.90, 5.60)]


def en_t56(us):
    """Tabela 5.6 (empirica), interpolacao linear em Us; acima de 765 kV
    extrapolacao linear (sinalizada)."""
    t = EN_T56
    if us <= t[0][0]:
        return t[0][1], t[0][2], ""
    for i in range(len(t) - 1):
        if t[i][0] <= us <= t[i + 1][0]:
            f = (us - t[i][0]) / (t[i + 1][0] - t[i][0])
            note = "" if f in (0.0, 1.0) else "interpolado na Tab. 5.6"
            return (t[i][1] + f * (t[i + 1][1] - t[i][1]),
                    t[i][2] + f * (t[i + 1][2] - t[i][2]), note)
    f = (us - t[-2][0]) / (t[-1][0] - t[-2][0])
    return (t[-2][1] + f * (t[-1][1] - t[-2][1]),
            t[-2][2] + f * (t[-1][2] - t[-2][2]), "extrapolado acima de 765 kV")


# --------------------------------------------------------------------------
# CIGRE TB 348 3.2.2 / 3.3.1 (formulacao TB 72)
# --------------------------------------------------------------------------
def tb_ka(alt, m=1.0):
    return 1.0 / math.exp(alt / 8150.0) ** m            # (3.3), m = 1 (conservador)


def tb_pe_ff(u90, kg, alt):
    u50 = u90 / (1.0 - 1.3 * 0.06)                       # reproduz Tab. 3.1 (U50/U90 ~ 1,08)
    return u50 / (490.0 * tb_ka(alt) * en_kgff(kg))      # (3.1)


def tb_pp_ff(u90, kg, alt):
    u50 = u90 / (1.0 - 1.3 * 0.06)
    return 1.2 * u50 / (490.0 * tb_ka(alt) * en_kgff(kg))   # (3.4)


def tb_pe_sf(umax, kg, alt):
    return 2.17 * (math.exp(umax / (918.0 * tb_ka(alt) * kg)) - 1.0)        # (3.2)


def tb_pp_sf(umax, kg, alt):
    return 2.17 * (math.exp(1.4 * umax / (918.0 * tb_ka(alt) * kg)) - 1.0)  # (3.5)


def tb_pe_pf(us, alt, kgpf=1.25, kalpha=0.88):
    n = 1.0 if us <= 400 else 1.67
    return (us / (350.0 * kalpha * tb_ka(alt) * kgpf)) ** n                  # (3.10)


def tb_pp_pf(us, alt, kgpf=1.65, kalpha=0.88):
    n = 1.0 if us <= 400 else 1.67
    return (SQ3 * us / (350.0 * kalpha * tb_ka(alt) * kgpf)) ** n            # (3.12)


# --------------------------------------------------------------------------
# NESC Regra 232 (Tabela 232-1, 750 V a 22 kV) + 232C1a: +10 mm/kV acima de
# 22 kV fase-terra na tensao maxima; altitude > 1000 m (3300 ft): +3 %/300 m.
# --------------------------------------------------------------------------
FT = 0.3048


def nesc(base_ft, um, alt):
    s = 0.010 * (um / SQ3 - 22.0)
    if alt > 1000.0:
        s *= 1.0 + 0.03 * (alt - 1000.0) / 300.0
    return base_ft * FT + s


# --------------------------------------------------------------------------
# Grupo B: catalogo de itens
#   cada item: codigo, descricao, NBR(PbV ou PbH, kg, tipo V/H),
#   1985 conv (a), 1985 alt (a1, c, k, VL?), EN (base, minimo, 'del'/'dpp'),
#   NESC base em ft
# --------------------------------------------------------------------------
VL69 = SQ2 * 72.5 / SQ3      # linha inferior de 69 kV (premissa de cruzamento)
B_ITEMS = [
    # cod, descricao, nbr(pb, kg, 'V'/'H'), n85(a), n85alt(a1,c,k,vl), en(base,min,kind,ref), nesc_ft, obs
    ("B01", "Locais acessiveis apenas a pedestres (vertical)",
     (4.50, 1.47, "V"), 6.0, (2.8, 1.2, 1.15, 0.0),
     (5.0, 5.6, "del", "Tab. 5.10 solo normal"), 14.5, "EN: solo em geral (veiculo de 5 m)"),
    ("B02", "Locais com maquinas agricolas (vertical)",
     (4.60, 1.18, "V"), 6.5, (4.3, 1.2, 1.15, 0.0),
     (5.0, 5.6, "del", "Tab. 5.10 solo normal"), 18.5, "NESC: other land traversed by vehicles"),
    ("B03", "Rodovias, ruas e avenidas (vertical)",
     (6.00, 1.18, "V"), 8.0, (4.3, 1.2, 1.15, 0.0),
     (6.0, 6.6, "del", "Tab. 5.12 pavimento"), 18.5, "NESC: roads subject to truck traffic"),
    ("B04", "Ferrovias nao eletrificadas (vertical, ao trilho)",
     (7.00, 1.18, "V"), 9.0, (6.7, 1.2, 1.15, 0.0),
     (6.0, 6.6, "del", "Tab. 5.12 topo do trilho"), 26.5, "NESC: track rails"),
    ("B05", "Ferrovias eletrificadas (vertical)",
     (1.90, 1.18, "V"), 12.0, None,
     (2.0, 2.6, "del", "Tab. 5.12 componentes de tracao"), None,
     "1985 mede ao trilho; 2024/EN medem a catenaria (nao comparavel com 1985). kg 1,18 (Em1)"),
    ("B06", "Aguas navegaveis (vertical, acima de H)",
     (4.20, 1.47, "V"), 2.0, (0.8, 1.2, 1.15, 0.0),
     (2.0, 2.6, "del", "Tab. 5.12 gabarito acordado"), None,
     "Valores sem H (altura do maior mastro/gabarito)"),
    ("B07", "Aguas nao navegaveis (vertical)",
     (4.20, 1.47, "V"), 6.0, (4.3, 1.2, 1.15, 0.0),
     None, 17.0, "NESC: water areas not suitable for sail boating"),
    ("B08", "Linha de energia com para-raios (vertical, linha inferior 69 kV)",
     (0.80, 1.45, "V"), 1.2, (0.0, 1.2, 1.40, VL69),
     (0.0, 1.0, "dpp", "Tab. 5.14 Dpp"), None,
     "Premissa: linha inferior 69 kV (Um 72,5) com para-raios; 1985 so com o termo da linha superior"),
    ("B09", "Linhas de telecomunicacoes (vertical)",
     (0.80, 1.45, "V"), 1.8, (0.6, 1.2, 1.40, 0.0),
     (0.0, 1.0, "dpp", "Tab. 5.14 Dpp"), None, ""),
    ("B10", "Vegetacao de preservacao permanente (vertical, acima da copa)",
     (2.10, 1.18, "V"), None, None,
     (0.0, 0.5, "del", "Tab. 5.10 arvores nao escalaveis"), None, "1985 nao tem o item"),
    ("B11", "Cultura agricola permanente (vertical, acima da copa)",
     (2.10, 1.18, "V"), None, None,
     (1.5, 2.1, "del", "Tab. 5.10 arvores escalaveis"), None, "1985 nao tem o item"),
    ("B12", "Instalacoes transportadoras / telefericos (vertical)",
     (1.00, 1.18, "V"), 3.0, None,
     (2.0, 2.6, "del", "Tab. 5.12 cabos de tracao"), None, ""),
    ("B13", "Telhados e terracos nao acessiveis (vertical)",
     None, 4.0, (2.8, 1.2, 1.15, 0.0),
     (4.0, 5.0, "del", "Tab. 5.11 telhado inclinacao <= 15 graus"), None,
     "2024 nao tem distancia vertical a edificacoes (so horizontal, Tab. 7)"),
    ("B14", "Edificacoes / paredes (horizontal)",
     (4.00, 1.28, "H"), 3.0, (1.5, 1.0, 1.15, 0.0),
     (2.0, 3.0, "del", "Tab. 5.11 linha adjacente"), None, "1985: paredes cegas"),
    ("B15", "Veiculos rodoviarios e ferroviarios (horizontal)",
     (1.10, 1.28, "H"), 3.0, None,
     (0.5, 1.5, "del", "Tab. 5.13 borda da pista"), None,
     "EN mede a borda da pista; NBR ao gabarito do veiculo"),
    ("B16", "Vegetacao de preservacao permanente (horizontal)",
     (3.00, 1.28, "H"), None, None,
     (0.0, 0.5, "del", "Tab. 5.10 ao lado, nao escalaveis"), None, ""),
]

REF = {
    SRC85C: "NBR 5422:1985 10.3.1, Tab. 5 (Du = Um)",
    SRC85A: "NBR 5422:1985 10.3.2, Tab. 6 (Du > 169 kV; Pu = Fsfl Un/Um)",
    SRC24: "NBR 5422:2024+Em1 7.2.2.1 (D_Vtip,n) / 7.3.2, Tab. 5-7",
    SRCENT: "EN 50341-1:2012 5.9, Del/Dpp Anexo E (kg 1,30 / 1,60)",
    SRCENE: "EN 50341-1:2012 5.9, Del/Dpp Tab. 5.6",
    SRCNE: "NESC 232C1a, Tab. 232-1 (RUS 1724E-200 Tab. 4-1)",
}


def system_data(un, umax, ufr):
    fs = nb.fsfl_table14(un)
    return dict(Un=un, Um=umax, Ufr=ufr, Fsfl=fs,
                U2=fs * SQ2 / SQ3 * un,          # kV crista, base Un (9.4.1)
                Pu85=fs * un / umax)             # p.u. de crista de Um (1985)


def row(rows, grp, item, desc, src, scen, s, val, ref, obs=""):
    rows.append(dict(grupo=grp, item=item, descricao=desc, fonte=src,
                     cenario=scen, Un_kV=s["Un"], Um_kV=s["Um"],
                     valor_m=None if val is None else round(val, 3),
                     referencia=ref, observacao=obs))


def group_b(rows, scen, alt, atm, s):
    un, um = s["Un"], s["Um"]
    for cod, desc, nbr, a85, alt85, en, nesc_ft, obs in B_ITEMS:
        # NBR 1985 convencional
        if a85 is not None:
            row(rows, "B", cod, desc, SRC85C, scen, s, n85_conv(a85, um, alt),
                REF[SRC85C], obs)
        # NBR 1985 alternativo (Du > 169 kV), piso = convencional com Du = 169
        if alt85 is not None and um > 169.0:
            a1, c, k, vl = alt85
            d = n85_alt(a1, c, k, um, s["Pu85"], alt, vl)
            floor = n85_conv(a85, 169.0, alt)
            note = "piso 10.3.2.1" if d < floor else ""
            row(rows, "B", cod, desc, SRC85A, scen, s, max(d, floor), REF[SRC85A],
                (obs + "; " + note).strip("; "))
        # NBR 2024 + Em1
        if nbr is not None:
            pb, kg, kind = nbr
            if kind == "V":
                v = nbr_vertical(pb, kg, un, atm)
                row(rows, "B", cod, desc, SRC24, scen, s, v["2024_tip_n"], REF[SRC24], obs)
                d2 = desc + " - sobrecorrente"
                row(rows, "B", cod + "s", d2, SRC24, scen, s, v["2024_tip_s"],
                    "NBR 5422:2024+Em1 7.2.3.1 (D_Vtip,s, Kcs 1,35)", obs)
            else:
                p = pe(un, kg, KCS_TIP, atm)
                row(rows, "B", cod, desc, SRC24, scen, s, pb + p, REF[SRC24], obs)
        # EN 50341-1
        if en is not None:
            base, dmin, kind, enref = en
            if kind == "del":
                dt = en_del_theory(um, s["Ufr"], s["U2"], 1.30, alt)
                de, _, n56 = en_t56(um)
            else:
                dt = en_dpp_theory(um, s["Ufr"], s["U2"], 1.60, alt)
                _, de, n56 = en_t56(um)
            row(rows, "B", cod, desc, SRCENT, scen, s, max(base + dt, dmin),
                REF[SRCENT] + "; " + enref, obs)
            row(rows, "B", cod, desc, SRCENE, scen, s, max(base + de, dmin),
                REF[SRCENE] + "; " + enref, (obs + "; " + n56).strip("; "))
        # NESC
        if nesc_ft is not None:
            nn = obs
            if um > 470.0:
                nn = (obs + "; Um > 470 kV: a 232C1a pode nao se aplicar (metodo 232D); "
                      "limite nao conferido no texto da NESC").strip("; ")
            row(rows, "B", cod, desc, SRCNE, scen, s, nesc(nesc_ft, um, alt),
                REF[SRCNE], nn)


def group_a(rows, scen, alt, atm, s):
    un, um, ufr, u2 = s["Un"], s["Um"], s["Ufr"], s["U2"]
    ftmo = um / un
    kg, kgpp, alpha, kcs = 1.25, 1.52, 0.33, 1.20
    items = {
        "A1": "Fase-terra, frequencia industrial (kg 1,25 janela)",
        "A2": "Fase-fase, frequencia industrial",
        "A3": "Fase-terra, frente lenta (kg 1,25 janela)",
        "A4": "Fase-fase, frente lenta",
        "A5": "Fase-terra, frente rapida (Ufr da Tab. 15)",
        "A6": "Fase-fase, frente rapida",
        "A7": "Fase-terra, criterio unico da NBR 1985 (Tab. 4 / 10.2.2.4)",
        "A8": "Fase-fase circuitos diferentes, NBR 1985 Tab. 4 termo a)",
    }
    # NBR 2024 + Em1, Secao 9
    vals = {
        "A1": nb.d_ff_pg(un, ftmo, kg, atm),
        "A2": nb.d_ff_pp(un, ftmo, kgpp, atm),
        "A3": nb.d_fl_pg(un, s["Fsfl"], kcs, kg, atm),
        "A4": nb.d_fl_pp(un, s["Fsfl"], kcs, 1.4, kgpp, alpha, atm)[0],
        "A5": nb.d_fr_pg(ufr, kg, atm)[0],
        "A6": nb.d_fr_pp(ufr, kgpp, atm),
    }
    refs = {"A1": "9.3.2.1", "A2": "9.3.3", "A3": "9.4.1", "A4": "9.4.2.4 (alfa 0,33, kg 1,52)",
            "A5": "9.5.1 (max +/-)", "A6": "9.5.2"}
    for k, v in vals.items():
        row(rows, "A", k, items[k], SRC24, scen, s, v,
            "NBR 5422:2024+Em1 " + refs[k] + (", Kcs 1,20" if k in ("A3", "A4") else ""))
    # EN 50341-1 Anexo E (kg 1,25 janela; 1,60 condutor-condutor; Kcs 1,05)
    row(rows, "A", "A1", items["A1"], SRCENT, scen, s, en_d50_pe(um, kg, alt), "EN 50341-1 Tab. E.5 D50Hz_p_e")
    row(rows, "A", "A2", items["A2"], SRCENT, scen, s, en_d50_pp(um, 1.60, alt), "EN 50341-1 Tab. E.5 D50Hz_p_p")
    row(rows, "A", "A3", items["A3"], SRCENT, scen, s, en_del_sf(u2, kg, alt),
        "EN 50341-1 Tab. E.5 Del frente lenta, Kcs 1,05", "" if um > 245 else "EN so exige frente lenta para Us > 245 kV")
    row(rows, "A", "A4", items["A4"], SRCENT, scen, s, en_dpp_sf(u2, 1.60, alt),
        "EN 50341-1 Tab. E.5 Dpp frente lenta", "" if um > 245 else "EN so exige frente lenta para Us > 245 kV")
    row(rows, "A", "A5", items["A5"], SRCENT, scen, s, en_del_ff(ufr, kg, alt), "EN 50341-1 Tab. E.5 Del frente rapida")
    row(rows, "A", "A6", items["A6"], SRCENT, scen, s, en_dpp_ff(ufr, 1.60, alt), "EN 50341-1 Tab. E.5 Dpp frente rapida")
    de, dp, n56 = en_t56(um)
    row(rows, "A", "A3", items["A3"], SRCENE, scen, s, de, "EN 50341-1 Tab. 5.6 Del (empirico, sem distincao)", n56)
    row(rows, "A", "A4", items["A4"], SRCENE, scen, s, dp, "EN 50341-1 Tab. 5.6 Dpp (empirico, sem distincao)", n56)
    # CIGRE TB 348 / TB 72
    row(rows, "A", "A1", items["A1"], SRCTB, scen, s, tb_pe_pf(um, alt), "TB 348 eq. 3.10 (kgpf 1,25, k_alfa 0,88)")
    row(rows, "A", "A2", items["A2"], SRCTB, scen, s, tb_pp_pf(um, alt), "TB 348 eq. 3.12 (kgpf 1,65)")
    row(rows, "A", "A3", items["A3"], SRCTB, scen, s, tb_pe_sf(u2, kg, alt), "TB 348 eq. 3.2 (Umax_sf = Fsfl crista Un)")
    row(rows, "A", "A4", items["A4"], SRCTB, scen, s, tb_pp_sf(u2, 1.60, alt), "TB 348 eq. 3.5")
    row(rows, "A", "A5", items["A5"], SRCTB, scen, s, tb_pe_ff(ufr, kg, alt), "TB 348 eq. 3.1 (U50 = U90/0,922)")
    row(rows, "A", "A6", items["A6"], SRCTB, scen, s, tb_pp_ff(ufr, 1.60, alt), "TB 348 eq. 3.4")
    # NBR 1985
    row(rows, "A", "A7", items["A7"], SRC85C, scen, s, n85_int_pg_conv(um, alt), "NBR 5422:1985 Tab. 4 (0,03 + 0,005 Du)")
    if um > 169.0:
        d = n85_int_pg_alt(um, s["Pu85"], alt)
        floor = n85_int_pg_conv(169.0, alt)
        row(rows, "A", "A7", items["A7"], SRC85A, scen, s, max(d, floor),
            "NBR 5422:1985 10.2.2.4 (a 1,15 ancoragem, k 1,2, b 1,03)",
            "piso 10.2.2" if d < floor else "")
        row(rows, "A", "A3", items["A3"], SRC85A, scen, s, max(d, floor),
            "NBR 5422:1985 10.2.2.4 (equivalente a frente lenta)", "mesmo valor do A7 alternativo")
    row(rows, "A", "A8", items["A8"], SRC85C, scen, s, n85_int_pp_conv(um, alt), "NBR 5422:1985 Tab. 4 (0,22 + 0,01 Du)",
        "termo b) com a flecha nao calculado")


def group_c(rows, scen, alt, atm, s):
    desc = "Faixa de passagem: termo D de L = 2(b + d + D)"
    row(rows, "C", "C1", desc, SRC85C, scen, s, max(s["Um"] / 150.0, 0.5),
        "NBR 5422:1985 12.2 (D = Du/150, min 0,5 m)", "vento de 10 anos, 30 s (12.2.1)")
    d = pe(s["Un"], 1.28, KCS_TIP, atm)
    row(rows, "C", "C1", desc, SRC24, scen, s, d,
        "NBR 5422:2024+Em1 17.2.2.5.1 (9.4.1, kg 1,28, Kcs 1,35)", "vento de 50 anos, 30 s")


def group_d(rows, scen, alt, atm, s):
    T = nb.osha_default_T(s["Um"])
    pg, pp = nb.mad_ieee516(s["Um"], T, alt)
    Tn = s["Fsfl"] * s["Un"] / s["Um"]
    pg2, pp2 = nb.mad_ieee516(s["Um"], Tn, alt)
    src = "IEEE516_via_NBR5422_7.5"
    ref = "NBR 5422 7.5 -> IEEE 516 / 29 CFR 1910.269 App. B"
    row(rows, "D", "D1", "Linha viva fase-terra, T padrao OSHA", src, scen, s, pg, ref, "T = %.2f" % T)
    row(rows, "D", "D2", "Linha viva fase-fase, T padrao OSHA", src, scen, s, pp, ref, "T = %.2f" % T)
    row(rows, "D", "D3", "Linha viva fase-terra, T da Tab. 14", src, scen, s, pg2, ref, "T = %.2f" % Tn)
    row(rows, "D", "D4", "Linha viva fase-fase, T da Tab. 14", src, scen, s, pp2, ref, "T = %.2f" % Tn)


def pivot(rows, path, srcs):
    keys = []
    table = {}
    desc = {}
    for r in rows:
        k = (r["cenario"], r["item"], r["Un_kV"])
        if k not in table:
            table[k] = {}
            keys.append(k)
        table[k][r["fonte"]] = r["valor_m"]
        desc[r["item"]] = r["descricao"]
        table[k]["Um_kV"] = r["Um_kV"]
    used = [s for s in srcs if any(s in v for v in table.values())]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cenario", "item", "descricao", "Un_kV", "Um_kV"] + used)
        for k in keys:
            v = table[k]
            w.writerow([k[0], k[1], desc[k[1]], k[2], v["Um_kV"]] +
                       ["" if v.get(s) is None else "%.2f" % v[s] for s in used])


def deltas(rows, path):
    """Diferenca de cada fonte em relacao a NBR 5422:2024+Em1 (m e %)."""
    base = {(r["cenario"], r["item"], r["Un_kV"]): r["valor_m"]
            for r in rows if r["fonte"] == SRC24}
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["grupo", "cenario", "item", "descricao", "Un_kV", "fonte",
                    "valor_m", "NBR2024_m", "delta_m", "delta_pct"])
        for r in rows:
            k = (r["cenario"], r["item"], r["Un_kV"])
            if r["fonte"] == SRC24 or k not in base or r["valor_m"] is None:
                continue
            b = base[k]
            w.writerow([r["grupo"], r["cenario"], r["item"], r["descricao"],
                        r["Un_kV"], r["fonte"], "%.2f" % r["valor_m"], "%.2f" % b,
                        "%+.2f" % (r["valor_m"] - b),
                        "%+.1f" % (100.0 * (r["valor_m"] - b) / b)])


def main():
    out = os.path.join(HERE, "resultados")
    os.makedirs(out, exist_ok=True)
    rows = []
    for scen, sc in SCEN.items():
        for un, umax, ufr in nb.SYSTEMS:
            s = system_data(un, umax, ufr)
            group_a(rows, scen, sc["alt"], sc["atm"], s)
            group_b(rows, scen, sc["alt"], sc["atm"], s)
            group_c(rows, scen, sc["alt"], sc["atm"], s)
            group_d(rows, scen, sc["alt"], sc["atm"], s)
    order = {"A": 0, "B": 1, "C": 2, "D": 3}
    rows.sort(key=lambda r: (order[r["grupo"]], r["cenario"] != "std", r["item"],
                             r["Un_kV"], SOURCES.index(r["fonte"]) if r["fonte"] in SOURCES else 99))
    cols = ["grupo", "item", "descricao", "fonte", "cenario", "Un_kV", "Um_kV",
            "valor_m", "referencia", "observacao"]
    with open(os.path.join(out, "distancias_longo.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    for g, name in (("A", "A_internas.csv"), ("B", "B_externas.csv"),
                    ("C", "C_faixa.csv"), ("D", "D_linha_viva.csv")):
        pivot([r for r in rows if r["grupo"] == g], os.path.join(out, name),
              SOURCES + ["IEEE516_via_NBR5422_7.5"])
    deltas([r for r in rows if r["grupo"] in "ABC"], os.path.join(out, "delta_vs_NBR2024.csv"))
    print("%d linhas; atmosfera alt1000: delta = %.4f, Hc = %.4f"
          % (len(rows), SCEN["alt1000"]["atm"].delta, SCEN["alt1000"]["atm"].hc))


if __name__ == "__main__":
    main()
