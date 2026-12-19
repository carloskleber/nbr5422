#!/usr/bin/env python3
"""Travessias: distancias verticais por tipo de obstaculo e versao da norma,
cruzamento entre linhas e abaixamento por rompimento no vao adjacente.

Usado no cap. 17 do Guia de Aplicacao da NBR 5422 (Secoes 7 e 20).

Fontes
  NB-182:1972 (reimpressao 1977) 4.2.3 a 4.2.10, 4.1.4: D = a + 0,01 (Du - 69),
      Du = tensao nominal (kV); abaixamento por rompimento 0,02 b
  NBR 5422:1985 10.3.1 (Tab. 5), 10.3.1.5, 11.1.8: metodo convencional, Du = Um
  NBR 5422:2024 + Emenda 1:2024 7.2.2, 7.2.3, 7.2.5 (Tab. 5 e 6), 20.2, 20.3
  EN 50341-1:2012 5.9.4 (Tab. 5.12) e 5.9.6 (Tab. 5.14), Del/Dpp do Anexo E
  NESC (IEEE C2) Regra 232, via RUS Bulletin 1724E-200 (ver distancias.py)

Saidas (resultados/)
  travessias_vertical.csv    distancia vertical por obstaculo, tensao e fonte
  travessias_linhas.csv      cruzamento entre linhas (linha inferior com e sem para-raios)
  travessias_rompimento.csv  abaixamento no vao de travessia por rompimento do
                             condutor no vao adjacente (exemplo LT 230 kV)
  travessias_perfil.csv      perfil do vao antes e depois do rompimento (figura)

Premissas do modelo de rompimento (ver docstring de rompimento()):
  vao de travessia em nivel, catenaria aproximada por parabola; um extremo em
  suspensao (cadeia I de comprimento Li, peso Wi), o outro fixo; o trecho rompido
  cai livre (nao carrega a cadeia); suportes rigidos, sem escorregamento no grampo;
  comprimento do cabo conservado, com alongamento elastico.  Dados do condutor e
  da cadeia: projeto exemplo LT 230 kV (projeto230/premissas.py).

Somente Python 3, sem pacotes externos.
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nbr5422_clearances as nb  # noqa: E402
import distancias as di          # noqa: E402

SQ3 = math.sqrt(3.0)
ATM = nb.Atmosphere(delta=1.0, hc=1.0)    # atmosfera padrao

# --------------------------------------------------------------------------
# Catalogo de travessias
#   cod (= item de distancias.py), descricao, NB-182 a (m) ou None,
#   NBR 2024 (PbV, kg) da Tabela 5 (Emenda 1)
# --------------------------------------------------------------------------
TIPOS = [
    ("B03", "Rodovias, ruas e avenidas", 8.0, (6.00, 1.18)),
    ("B04", "Ferrovias nao eletrificadas (ao trilho)", 9.0, (7.00, 1.18)),
    ("B05", "Ferrovias eletrificadas", 12.0, (1.90, 1.18)),
    ("B06", "Aguas navegaveis (acima de H)", 2.0, (4.20, 1.47)),
    ("B07", "Aguas nao navegaveis", 6.0, (4.20, 1.47)),
    ("B08", "Linha de energia com para-raios", 1.7, (0.80, 1.45)),
    ("B09", "Linhas de telecomunicacoes", 1.7, (0.80, 1.45)),
    ("B10", "Vegetacao de preservacao permanente", None, (2.10, 1.18)),
    ("B12", "Instalacoes transportadoras (telefericos)", 3.0, (1.00, 1.18)),
]
NB182_RUAS = 7.5          # NB-182 4.2.3.1: ruas e avenidas (rodovias = 8,0)


def nb182(a, un):
    """NB-182:1972 4.2.3 a 4.2.9: D = a + 0,01 (Du - 69), Du = Un; minimo a."""
    return a + max(0.0, 0.01 * (un - 69.0))


def pe(un, kg, kcs):
    return nb.d_fl_pg(un, nb.fsfl_table14(un), kcs, kg, ATM)


def tabela_vertical():
    rows = []
    for un, um, ufr in nb.SYSTEMS:
        s = di.system_data(un, um, ufr)
        tmp = []
        di.group_b(tmp, "std", 0.0, ATM, s)
        val = {(r["item"], r["fonte"]): r["valor_m"] for r in tmp}
        for cod, desc, a72, (pbv, kg) in TIPOS:
            v = di.nbr_vertical(pbv, kg, un, ATM)
            rows.append(dict(
                item=cod, obstaculo=desc, Un_kV=un, Um_kV=um,
                NB182_1972=None if a72 is None else round(nb182(a72, un), 2),
                NBR1985_conv=val.get((cod, di.SRC85C)),
                NBR2024_DVtip_n=round(v["2024_tip_n"], 2),
                NBR2024_DVlim_n=round(v["2024_lim_n"], 2),
                NBR2024_DVtip_s=round(v["2024_tip_s"], 2),
                NBR2024_DVlim_s=round(v["2024_lim_s"], 2),
                EN50341_AnexoE=val.get((cod, di.SRCENT)),
                NESC_232=val.get((cod, di.SRCNE)),
            ))
            if cod == "B03":
                rows[-1]["obs"] = "NB-182: ruas e avenidas a = 7,5 -> %.2f m" % nb182(NB182_RUAS, un)
    return rows


# --------------------------------------------------------------------------
# Cruzamento entre linhas
# --------------------------------------------------------------------------
UM = {13.8: 15.0, 34.5: 36.2, 69: 72.5, 138: 145.0, 230: 242.0, 345: 362.0,
      440: 460.0, 500: 550.0, 765: 800.0}
UFR = {un: ufr for un, _, ufr in nb.SYSTEMS}
PARES = [(138, 13.8), (138, 69), (230, 13.8), (230, 69), (230, 138),
         (345, 138), (500, 13.8), (500, 138), (500, 230), (765, 500)]


def cruzamento(usup, uinf):
    """Distancia vertical entre o condutor da linha superior e os cabos da
    inferior (Tab. 5: PbV 0,80, kg 1,45).
    2024: com para-raios na inferior so a parcela da superior (7.2.5.1);
          sem para-raios, soma das parcelas das duas linhas (7.2.5.2).
    1985: a = 1,2 + 0,01 (Du/sqrt3 - 50) com Du da maior; se ambas > 87 kV,
          soma o termo das duas (10.3.1.5).
    1972: a = 1,7 + 0,01 (Du - 69), Du da maior (4.2.6, nota 2).
    EN:   Dpp da maior tensao, minimo 1,0 m (Tab. 5.14)."""
    pbv, kg = 0.80, 1.45
    r = dict(Un_sup=usup, Un_inf=uinf)
    for cond, kcs, ps in (("tip_n", 1.35, 0.90), ("lim_s", 1.25, 0.0)):
        p_sup = pe(usup, kg, kcs)
        p_inf = pe(uinf, kg, kcs)
        if cond == "tip_n":
            dlim = pbv + 0.60 + pe(usup, kg, 1.25)
            dlim_sem = pbv + 0.60 + pe(usup, kg, 1.25) + pe(uinf, kg, 1.25)
            r["NBR2024_tip_n_com_PR"] = max(pbv + ps + p_sup, dlim + 0.90)
            r["NBR2024_tip_n_sem_PR"] = max(pbv + ps + p_sup + p_inf, dlim_sem + 0.90)
        else:
            r["NBR2024_lim_s_com_PR"] = pbv + p_sup
            r["NBR2024_lim_s_sem_PR"] = pbv + p_sup + p_inf
    um_s, um_i = UM[usup], UM[uinf]
    d85 = 1.2
    if um_s > 87.0:
        d85 += 0.01 * (um_s / SQ3 - 50.0)
    if um_s > 87.0 and um_i > 87.0:
        d85 += 0.01 * (um_i / SQ3 - 50.0)
    r["NBR1985_conv"] = d85
    r["NB182_1972"] = nb182(1.7, usup)
    s = di.system_data(usup, um_s, UFR[usup])
    r["EN50341_AnexoE"] = max(di.en_dpp_theory(um_s, s["Ufr"], s["U2"], 1.60, 0.0), 1.0)
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()}


# --------------------------------------------------------------------------
# Rompimento do condutor no vao adjacente (20.2.3)
# --------------------------------------------------------------------------
G = 9.80665
CABO = dict(nome="CAA 1113 kcmil Bluejay 45/7", w=1.868 * G, EA=61.0e9 * 603.0e-6)
CADEIA = dict(Li=2.94, Wi=(16 * 4.0 + 15.0) * G)    # 16 x U120B + ferragens
H_TMED = 25.25e3      # N, temperatura media 21 C, final (projeto230/resultados.md)
ESTADOS = [            # (rotulo, t C, H N, coluna DV) - projeto230/resultados.md
    ("tip_n", 51.7, 23.70e3, "NBR2024_DVtip_n"),
    ("lim_n", 67.6, 23.00e3, "NBR2024_DVlim_n"),
    ("tip_s", 73.3, 22.76e3, "NBR2024_DVtip_s"),
    ("lim_s", 83.5, 22.35e3, "NBR2024_DVlim_s"),
]


def rompimento(a, H0, w=CABO["w"], EA=CABO["EA"], Li=CADEIA["Li"], Wi=CADEIA["Wi"]):
    """Novo equilibrio do vao de travessia (A em suspensao, B fixo) apos o
    rompimento do condutor no vao adjacente a A.

    Parabola: S = c + w^2 a'^3 / (24 H^2), c = sqrt(a'^2 + v^2);
    elasticidade: S = S0 [1 + (H - H0)/EA];
    grampo: u = Li sen(phi), v = Li (1 - cos(phi)), a' = a - u;
    cadeia: tg(phi) = H / (V_A + Wi/2), V_A = w a'/2 - H v/a'.
    Retorna H, phi (graus), u, v."""
    S0 = a + w * w * a ** 3 / (24.0 * H0 * H0)

    def phi_of(H):
        ph = 0.5
        for _ in range(200):
            u, v = Li * math.sin(ph), Li * (1.0 - math.cos(ph))
            ap = a - u
            va = w * ap / 2.0 - H * v / ap
            ph_new = math.atan2(H, va + Wi / 2.0)
            if abs(ph_new - ph) < 1e-12:
                break
            ph = 0.5 * (ph + ph_new)
        return ph

    def resid(H):
        ph = phi_of(H)
        u, v = Li * math.sin(ph), Li * (1.0 - math.cos(ph))
        ap = a - u
        s_geo = math.hypot(ap, v) + w * w * ap ** 3 / (24.0 * H * H)
        return s_geo - S0 * (1.0 + (H - H0) / EA)

    lo, hi = 1.0, H0          # resid(lo) > 0 (cabo curto demais), resid(H0) < 0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if resid(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    H = 0.5 * (lo + hi)
    ph = phi_of(H)
    return dict(H=H, phi=math.degrees(ph), u=Li * math.sin(ph), v=Li * (1.0 - math.cos(ph)))


def flecha_original(x, a, H, w=CABO["w"]):
    """Flecha abaixo da corda horizontal, vao em nivel."""
    return w * x * (a - x) / (2.0 * H)


def flecha_rompido(x, a, r, w=CABO["w"]):
    """Profundidade do cabo abaixo da corda ORIGINAL (cota 0 nos dois apoios)."""
    if x <= r["u"]:
        return float("nan")
    ap = a - r["u"]
    ya = -r["v"] + (r["v"]) * (x - r["u"]) / ap          # corda nova (A' -> B)
    return -(ya - w * (x - r["u"]) * (a - x) / (2.0 * r["H"]))


def tabela_rompimento(dv230):
    """Vaos de 300, 450 e 600 m com a cadeia do exemplo (Li 2,94 m) e,
    para 450 m, sensibilidade ao comprimento da cadeia."""
    casos = [(a, CADEIA["Li"]) for a in (300.0, 450.0, 600.0)]
    casos += [(450.0, li) for li in (0.8, 1.5, 2.2, 3.6, 4.5)]
    rows = []
    for a, li in casos:
        r = rompimento(a, H_TMED, Li=li)
        bs = (20.0, 40.0, 60.0, 100.0, 150.0, a / 2.0) if li == CADEIA["Li"] else (60.0, a / 2.0)
        bs = sorted(set(bs))
        for b in bs:
            if b > a / 2.0:
                continue
            f0 = flecha_original(b, a, H_TMED)
            fr = flecha_rompido(b, a, r)
            row = dict(vao_m=a, Li_m=li, b_m=b, H0_kN=round(H_TMED / 1e3, 2), H_rompido_kN=round(r["H"] / 1e3, 2),
                       phi_graus=round(r["phi"], 1), u_m=round(r["u"], 2), v_m=round(r["v"], 2),
                       flecha_21C_m=round(f0, 2), flecha_rompido_m=round(fr, 2),
                       abaixamento_m=round(fr - f0, 2), abaixamento_002b_m=round(0.02 * b, 2))
            # cota de corda exigida (acima da rodovia) por condicao: DV + flecha(x)
            req = {}
            for lab, _t, H, col in ESTADOS:
                req[lab] = dv230[col] + flecha_original(b, a, H)
            req["rompimento"] = dv230["NBR2024_DVlim_s"] + fr
            gov = max(req, key=req.get)
            for k, v in req.items():
                row["corda_" + k + "_m"] = round(v, 2)
            row["governa"] = gov
            rows.append(row)
    return rows


def perfil(a=450.0, n=91):
    r = rompimento(a, H_TMED)
    out = []
    for i in range(n):
        x = a * i / (n - 1)
        out.append(dict(x_m=round(x, 2),
                        y_original_m=round(-flecha_original(x, a, H_TMED), 3),
                        y_rompido_m=(None if x <= r["u"] else round(-flecha_rompido(x, a, r), 3))))
    return out, r


def grava(path, rows):
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main():
    out = os.path.join(HERE, "resultados")
    os.makedirs(out, exist_ok=True)
    vert = tabela_vertical()
    grava(os.path.join(out, "travessias_vertical.csv"), vert)
    grava(os.path.join(out, "travessias_linhas.csv"), [cruzamento(s, i) for s, i in PARES])
    dv230 = next(r for r in vert if r["item"] == "B03" and r["Un_kV"] == 230)
    rp = tabela_rompimento(dv230)
    grava(os.path.join(out, "travessias_rompimento.csv"), rp)
    pf, r = perfil()
    grava(os.path.join(out, "travessias_perfil.csv"), pf)
    print("vao 450 m: H %.2f -> %.2f kN, phi %.1f graus, u %.2f m, v %.2f m"
          % (H_TMED / 1e3, r["H"] / 1e3, r["phi"], r["u"], r["v"]))
    for x in rp:
        if x["vao_m"] == 450.0 and x["Li_m"] == CADEIA["Li"]:
            print("b = %5.1f m: abaixamento %.2f m (0,02b = %.2f m); governa %s"
                  % (x["b_m"], x["abaixamento_m"], x["abaixamento_002b_m"], x["governa"]))


if __name__ == "__main__":
    main()
