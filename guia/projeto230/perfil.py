"""
Plotação do projeto exemplo LT 230 kV num trecho de perfil HIPOTÉTICO e
estimativa de quantitativos para os 120 km (cap. 18 do Guia de Aplicação).

Tudo aqui é didático: o perfil do terreno, os obstáculos, as extensões de
corpo da torre e o custo relativo das extensões são inventados. Os dados de
cabos, temperaturas e distâncias vêm de lt230.py (resultados.json).

Método
------
1. Terreno: z(x) = 800 m + morro + vale com córrego e mata ciliar + ondulações;
   uma rodovia cruza o trecho. Cada ponto recebe a "natureza do obstáculo" da
   Tabela 5 (máquinas agrícolas por padrão; rodovia; águas não navegáveis;
   vegetação de preservação permanente, com a altura das árvores).
2. Para cada vão, a curva do condutor é a catenária exata entre os pontos de
   fixação, com H do vão regulador do tramo (CIGRE TB 324), em quatro pares
   (temperatura de projeto, distância vertical DV) de 6.3.5 e 7.2. A curva
   fria (0 °C, condição inicial, 11.2.2) serve para o vão gravante e o
   arrancamento.
3. Locação "gulosa" das torres: a partir de cada torre, procura-se a posição
   e a extensão de corpo que maximizam vão/custo relativo, com as restrições
   - DV atendida nos quatro pares, em todos os pontos do vão;
   - vão <= VAO_MAX e vão de vento da torre de suspensão <= 450 m (premissa da torre S);
   - vão gravante entre 200 m (0 °C) e 675 m (premissas da torre S);
   - razão vão gravante/vão de vento >= 0,70 (premissa do cálculo de balanço, 8.9.1);
   - sem torre na faixa de domínio da rodovia, no córrego ou na mata ciliar.
4. O vão regulador do tramo, Lr = sqrt(sum L^3 / sum L), muda as trações;
   repete-se a locação até Lr estabilizar.

Saídas (em ../resultados/):
  exemplo230_terreno.csv, exemplo230_torres.csv, exemplo230_cabos.csv,
  exemplo230_perfil.json (resumo + quantitativos).

Uso: python3 perfil.py   (depois de lt230.py; requer numpy)
"""
import csv
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lt230 as lt                                     # noqa: E402
from premissas import CONDUTOR, OPGW, EHS, PARA_RAIOS, CLIMA, VAO, TORRE, ISOLADOR, SISTEMA  # noqa: E402

OUT = os.path.join(HERE, "..", "resultados")
R = json.load(open(os.path.join(HERE, "resultados.json"), encoding="utf-8"))

# ------------------------------------------------------------- premissas do trecho
X_FIM = 6000.0            # m, comprimento do trecho plotado (ancoragem a ancoragem)
DX = 1.0                  # m, passo do perfil
PASSO_LOC = 5.0           # m, passo das posições candidatas de torre
VAO_MIN, VAO_MAX = 200.0, 560.0
LV_MAX = VAO["medio"]     # 450 m, vão de vento da torre S
LP_MIN, LP_MAX = VAO["peso_min"], VAO["peso_max"]
LP_LV_MIN = VAO["Lp_sobre_Lm_balanco"]
EXTENSOES = [-6.0, -3.0, 0.0, 3.0, 6.0, 9.0]     # m, extensões de corpo (premissa)
CUSTO_EXT = 0.035         # custo relativo da torre por metro de extensão (premissa)
H_ARVORE = 18.0           # m, altura máxima prevista da mata ciliar (premissa)

Li = R["isolamento"]["Li"]
H_FIX0 = R["geometria"]["h_fix"]          # 27,56 m: fixação do cabo na torre S básica
H_MIS0 = R["geometria"]["h_misula"]       # 30,5 m

TEMPS = R["termico"]["projeto"]           # quatro temperaturas de projeto (°C)
CONDS = list(TEMPS.keys())
W = lt.peso(CONDUTOR)


def terreno(x):
    """Cota do terreno (m) - perfil hipotético."""
    z = (800.0
         + 42.0 * np.exp(-((x - 1350.0) / 380.0) ** 2)       # morro
         - 38.0 * np.exp(-((x - 2950.0) / 330.0) ** 2)       # vale do córrego
         + 30.0 / (1.0 + np.exp(-(x - 5000.0) / 300.0))     # subida final
         + 3.0 * np.sin(2 * np.pi * x / 610.0) + 1.5 * np.sin(2 * np.pi * x / 233.0))
    return z


# Obstáculos: (nome, x_ini, x_fim, linha da Tabela 5, altura do obstáculo, proíbe torre)
OBSTACULOS = [
    ("Córrego", 2945.0, 2955.0, "Águas não navegáveis", 0.0, True),
    ("Mata ciliar (APP)", 2880.0, 3020.0, "Vegetação de preservação permanente (sobre a copa)", H_ARVORE, True),
    ("Rodovia", 4140.0, 4160.0, "Rodovias, ruas e avenidas", 0.0, False),
    ("Faixa de domínio", 4110.0, 4190.0, None, 0.0, True),
]

# Tabela 5: águas não navegáveis tem kg = 1,47 e PbV = 4,20 m, igual à linha de pedestres
DVS = {d["obstaculo"]: d for d in R["DV"]}
DVS["Águas não navegáveis"] = DVS["Locais acessíveis apenas a pedestres"]
PADRAO = "Locais onde circulam máquinas agrícolas"


def malha():
    x = np.arange(0.0, X_FIM + DX / 2, DX)
    z = terreno(x)
    hob = np.zeros_like(x)
    cat = np.array([PADRAO] * len(x), dtype=object)
    proib = np.zeros(len(x), dtype=bool)
    for nome, a, b, linha, h, p in OBSTACULOS:
        m = (x >= a) & (x <= b)
        if linha:
            # vale o obstáculo mais exigente; a mata cobre o córrego
            cat[m] = linha
            hob[m] = np.maximum(hob[m], h)
        proib |= m if p else False
    # DV por ponto e por condição
    dv = {k: np.array([DVS[c][k] for c in cat]) for k in CONDS}
    return x, z, hob, cat, proib, dv


X, Z, HOB, CAT, PROIB, DVP = malha()


def zt(x):
    return float(np.interp(x, X, Z))


# ------------------------------------------------------------- catenária
def catenaria(x1, y1, x2, y2, a):
    """Catenária y = a cosh((x-x0)/a) + k pelos pontos (x1,y1), (x2,y2); a = H/w.
    Devolve (x0, k): x0 é a abscissa do ponto mais baixo (pode cair fora do vão)."""
    L, h = x2 - x1, y2 - y1
    x0 = 0.5 * (x1 + x2) - a * math.asinh(h / (2.0 * a * math.sinh(L / (2.0 * a))))
    k = y1 - a * math.cosh((x1 - x0) / a)
    return x0, k


def curva(x1, y1, x2, y2, a, xs):
    x0, k = catenaria(x1, y1, x2, y2, a)
    return a * np.cosh((xs - x0) / a) + k


def tracoes(Lr):
    """H (N) por condição para o vão regulador Lr: EDS H/p = 1500 m a 10 °C inicial."""
    cab = lt.Cabo(CONDUTOR, CONDUTOR["Hp_eds"] * W, CLIMA["t_med_min_frio"], Lr, 18.0)
    H = {k: cab.H(t, final=True) for k, t in TEMPS.items()}
    H["frio"] = cab.H(CLIMA["t_min"], final=False)          # 0 °C, inicial (11.2.2)
    H["media"] = cab.H(CLIMA["t_med"], final=True)          # 21 °C, final (maior duração)
    return H


# ------------------------------------------------------------- verificações de um vão
def folga_vao(x1, y1, x2, y2, H):
    """Menor folga (m) entre o cabo e (terreno + obstáculo + DV) no vão, nos quatro
    pares; devolve (folga, condição governante, x da folga mínima)."""
    i1, i2 = int(round(x1 / DX)), int(round(x2 / DX))
    xs = X[i1:i2 + 1]
    base = Z[i1:i2 + 1] + HOB[i1:i2 + 1]
    pior = (1e9, None, None)
    for k in CONDS:
        y = curva(x1, y1, x2, y2, H[k] / W, xs)
        f = y - base - DVP[k][i1:i2 + 1]
        j = int(np.argmin(f))
        if f[j] < pior[0]:
            pior = (float(f[j]), k, float(xs[j]))
    return pior


def meio_gravante(x1, y1, x2, y2, H, lado):
    """Parcela do vão gravante de um vão para a torre em x1 (lado='ini') ou x2 ('fim')."""
    x0, _ = catenaria(x1, y1, x2, y2, H / W)
    return (x0 - x1) if lado == "ini" else (x2 - x0)


def cota_fix(x, ext):
    return zt(x) + H_FIX0 + ext


# ------------------------------------------------------------- locação
def candidatos(torres, H):
    """Posições viáveis para a próxima torre, da melhor para a pior (vão/custo)."""
    ti = torres[-1]
    xi, yi = ti["x"], cota_fix(ti["x"], ti["ext"])
    prev = torres[-2] if len(torres) > 1 else None
    lista = []
    cand = np.arange(xi + VAO_MIN, min(xi + VAO_MAX, X_FIM) + 0.1, PASSO_LOC)
    if X_FIM - xi <= VAO_MAX and X_FIM not in cand:
        cand = np.append(cand, X_FIM)
    for xj in cand:
        xj = float(xj)
        fim = abs(xj - X_FIM) < 1e-6
        if not fim and 0 < X_FIM - xj < VAO_MIN:
            continue                                  # não deixa vão curto no fim
        if PROIB[int(round(xj / DX))]:
            continue
        Lv = None
        if prev is not None and ti["tipo"] == "S":
            Lv = 0.5 * ((xi - prev["x"]) + (xj - xi))
            if Lv > LV_MAX:
                continue
        for ext in EXTENSOES:
            yj = cota_fix(xj, ext)
            if folga_vao(xi, yi, xj, yj, H)[0] < 0:
                continue
            if prev is not None and ti["tipo"] == "S":
                yp = cota_fix(prev["x"], prev["ext"])
                lp = {k: meio_gravante(prev["x"], yp, xi, yi, H[k], "fim")
                      + meio_gravante(xi, yi, xj, yj, H[k], "ini") for k in CONDS + ["frio", "media"]}
                if (lp["frio"] < LP_MIN or max(lp.values()) > LP_MAX
                        or lp["media"] / Lv < LP_LV_MIN):
                    continue
            score = (xj - xi) / (1.0 + CUSTO_EXT * max(ext, 0.0))
            if fim:
                score += 1e6                          # fecha o tramo quando possível
            lista.append((score, xj, ext))
            break                                     # menor extensão que atende
    lista.sort(reverse=True)
    return lista


def locar(H, largura=6):
    """Locação gulosa com retrocesso: tenta as `largura` melhores posições de cada
    torre e volta atrás quando a seguinte fica sem posição viável (por exemplo,
    arrancamento numa torre de fundo de vale)."""
    def busca(torres):
        if torres[-1]["x"] >= X_FIM:
            return torres
        for _, xj, ext in candidatos(torres, H)[:largura]:
            t = dict(x=xj, ext=ext, tipo="A" if abs(xj - X_FIM) < 1e-6 else "S")
            r = busca(torres + [t])
            if r is not None:
                return r
        return None
    r = busca([dict(x=0.0, ext=0.0, tipo="A")])
    if r is None:
        raise RuntimeError("sem locação viável")
    return r


def vao_regulador(torres):
    L = np.diff([t["x"] for t in torres])
    return float(math.sqrt(np.sum(L ** 3) / np.sum(L)))


def plotar():
    Lr = VAO["regulador"]
    for _ in range(6):
        H = tracoes(Lr)
        torres = locar(H)
        Lr_novo = vao_regulador(torres)
        if abs(Lr_novo - Lr) < 1.0:
            Lr = Lr_novo
            break
        Lr = Lr_novo
    H = tracoes(Lr)
    torres = locar(H)
    return torres, H, vao_regulador(torres)


# ------------------------------------------------------------- relatório
def detalhar(torres, H):
    n = len(torres)
    for t in torres:
        t["z"] = zt(t["x"])
        t["h_misula"] = H_MIS0 + t["ext"] if t["tipo"] == "S" else H_FIX0 + t["ext"]
        t["y_fix"] = cota_fix(t["x"], t["ext"])
    vaos = []
    for i in range(n - 1):
        a, b = torres[i], torres[i + 1]
        folga, cond, xf = folga_vao(a["x"], a["y_fix"], b["x"], b["y_fix"], H)
        cat = CAT[int(round(xf / DX))]
        vaos.append(dict(L=b["x"] - a["x"], h=b["y_fix"] - a["y_fix"], folga=folga,
                         cond=cond, x_folga=xf, obst=cat))
    for i, t in enumerate(torres):
        if t["tipo"] != "S":
            continue
        p, q = torres[i - 1], torres[i + 1]
        t["Lv"] = 0.5 * (vaos[i - 1]["L"] + vaos[i]["L"])
        for k, nome in (("frio", "Lp_frio"), ("media", "Lp_media"),
                        ("sobrecorrente_limite", "Lp_quente")):
            t[nome] = (meio_gravante(p["x"], p["y_fix"], t["x"], t["y_fix"], H[k], "fim")
                       + meio_gravante(t["x"], t["y_fix"], q["x"], q["y_fix"], H[k], "ini"))
    return vaos


def travessias(torres, H):
    """Menor altura do cabo sobre cada obstáculo atravessado (acima do topo do
    obstáculo) contra a DV de cada par (temperatura, DV)."""
    out = {}
    for nome, a, b, linha, h, _ in OBSTACULOS:
        if not linha:
            continue
        i = max(j for j, t in enumerate(torres) if t["x"] <= a)
        p, q = torres[i], torres[i + 1]
        xs = X[int(round(a / DX)):int(round(b / DX)) + 1]
        topo = np.interp(xs, X, Z) + h
        casos = {}
        for k in CONDS:
            y = curva(p["x"], p["y_fix"], q["x"], q["y_fix"], H[k] / W, xs)
            casos[k] = dict(t=TEMPS[k], altura=float(np.min(y - topo)), DV=DVS[linha][k])
        out[nome] = dict(vao=i + 1, torres=(i + 1, i + 2), L=q["x"] - p["x"],
                         x=(a, b), linha_tab5=linha, casos=casos)
    return out


def quantitativos(torres, vaos, Lr, H):
    """Estimativa para a LT inteira (120 km) a partir do trecho plotado."""
    Lkm = SISTEMA["comprimento_km"]
    Lmed = float(np.mean([v["L"] for v in vaos]))
    n_torres = math.ceil(Lkm * 1000.0 / Lmed) + 1
    ancor_km = 5.0                                     # premissa: 1 ancoragem a cada 5 km
    n_anc = math.ceil(Lkm / ancor_km) + 1
    n_sus = n_torres - n_anc
    # comprimento de cabo: arco da catenária a 21 °C final + 1,5 % (jumpers, perdas, reserva)
    a = H["media"] / W
    arco = sum(2 * a * math.sinh(v["L"] / (2 * a)) * math.sqrt(1 + (v["h"] / v["L"]) ** 2)
               for v in vaos)
    fator_arco = arco / sum(v["L"] for v in vaos)
    reserva = 1.015
    L_cond_km = 3 * Lkm * fator_arco * reserva
    L_pr_km = Lkm * fator_arco * reserva
    disco_anc = 17                                     # premissa: +1 disco na ancoragem
    discos = n_sus * 3 * 16 + n_anc * 3 * 2 * 2 * disco_anc   # ancoragem: 2 lados x cadeia dupla
    from lt230 import contrapeso
    R0_adot = math.floor(R["descargas_extra"]["R0max"])  # R0 que atende 2 desl./100 km/ano
    Lcp12 = contrapeso(float(R0_adot))
    perdas_kW_km = [c for c in R["selecao_condutor"] if c["nome"] == CONDUTOR["nome"]][0]["perdas_kW_km"]
    return dict(
        L_km=Lkm, vao_medio=Lmed, Lr=Lr, n_torres=n_torres, n_ancoragem=n_anc,
        n_suspensao=n_sus, torres_km=n_torres / Lkm, ancoragem_a_cada_km=ancor_km,
        fator_arco=fator_arco, reserva=reserva,
        condutor_km=L_cond_km, condutor_t=L_cond_km * 1e3 * CONDUTOR["m"] / 1e3,
        n_para_raios=len(PARA_RAIOS),
        opgw_km=L_pr_km if OPGW in PARA_RAIOS else 0.0,
        ehs_km=L_pr_km if EHS in PARA_RAIOS else 0.0,
        ehs_t=L_pr_km * EHS["m"] if EHS in PARA_RAIOS else 0.0,
        opgw_t=L_pr_km * OPGW["m"] if OPGW in PARA_RAIOS else 0.0,
        discos=discos, discos_ancoragem=disco_anc,
        cadeias_suspensao=3 * n_sus, cadeias_ancoragem=n_anc * 3 * 2,
        R0_adot=R0_adot, contrapeso_ramal_m=Lcp12, contrapeso_km=n_torres * 4 * Lcp12 / 1e3,
        faixa_ha=Lkm * 1e3 * R["faixa"]["L_adot"] / 1e4,
        perdas_MW=perdas_kW_km * Lkm / 1e3,
        amortecedores=n_torres * 2 * (3 + len(PARA_RAIOS)),   # ordem de grandeza: 1 por cabo em cada lado da torre
    )


def main():
    torres, H, Lr = plotar()
    vaos = detalhar(torres, H)
    os.makedirs(OUT, exist_ok=True)
    # terreno (a cada 5 m)
    with open(os.path.join(OUT, "exemplo230_terreno.csv"), "w", newline="", encoding="utf-8") as fp:
        wr = csv.writer(fp)
        wr.writerow(["x_m", "z_m", "h_obstaculo_m", "categoria"])
        for i in range(0, len(X), 5):
            wr.writerow([f"{X[i]:.0f}", f"{Z[i]:.2f}", f"{HOB[i]:.1f}", CAT[i]])
    # torres
    campos_t = ["n", "tipo", "x_m", "z_m", "ext_m", "h_misula_m", "y_fix_m", "vao_vante_m",
                "desnivel_m", "Lv_m", "Lp_frio_m", "Lp_media_m", "Lp_quente_m",
                "folga_min_m", "cond_governante", "obst_governante"]
    with open(os.path.join(OUT, "exemplo230_torres.csv"), "w", newline="", encoding="utf-8") as fp:
        wr = csv.writer(fp)
        wr.writerow(campos_t)
        for i, t in enumerate(torres):
            v = vaos[i] if i < len(vaos) else None
            wr.writerow([i + 1, t["tipo"], f"{t['x']:.0f}", f"{t['z']:.2f}", f"{t['ext']:+.0f}",
                         f"{t['h_misula']:.2f}", f"{t['y_fix']:.2f}",
                         f"{v['L']:.0f}" if v else "", f"{v['h']:.2f}" if v else "",
                         f"{t.get('Lv', float('nan')):.0f}" if "Lv" in t else "",
                         f"{t['Lp_frio']:.0f}" if "Lp_frio" in t else "",
                         f"{t['Lp_media']:.0f}" if "Lp_media" in t else "",
                         f"{t['Lp_quente']:.0f}" if "Lp_quente" in t else "",
                         f"{v['folga']:.2f}" if v else "", v["cond"] if v else "",
                         v["obst"] if v else ""])
    # curvas dos cabos (a cada 5 m)
    with open(os.path.join(OUT, "exemplo230_cabos.csv"), "w", newline="", encoding="utf-8") as fp:
        wr = csv.writer(fp)
        wr.writerow(["vao", "x_m"] + [f"y_{k}" for k in CONDS] + ["y_frio", "y_seg_governante"])
        for i in range(len(vaos)):
            a, b = torres[i], torres[i + 1]
            xs = np.arange(a["x"], b["x"] + 0.1, 5.0)
            if xs[-1] < b["x"]:
                xs = np.append(xs, b["x"])
            ys = {k: curva(a["x"], a["y_fix"], b["x"], b["y_fix"], H[k] / W, xs) for k in CONDS + ["frio"]}
            idx = np.clip(np.round(xs / DX).astype(int), 0, len(X) - 1)
            # curva de segurança: menor (cabo - DV) entre os quatro pares, acima do obstáculo
            seg = np.min([ys[k] - DVP[k][idx] for k in CONDS], axis=0)
            for j, x in enumerate(xs):
                wr.writerow([i + 1, f"{x:.1f}"] + [f"{ys[k][j]:.2f}" for k in CONDS]
                            + [f"{ys['frio'][j]:.2f}", f"{seg[j]:.2f}"])
    Q = quantitativos(torres, vaos, Lr, H)
    trav = travessias(torres, H)
    res = dict(
        premissas=dict(X_FIM=X_FIM, EXTENSOES=EXTENSOES, CUSTO_EXT=CUSTO_EXT, H_ARVORE=H_ARVORE,
                       VAO_MIN=VAO_MIN, VAO_MAX=VAO_MAX, LV_MAX=LV_MAX, LP_MIN=LP_MIN,
                       LP_MAX=LP_MAX, LP_LV_MIN=LP_LV_MIN,
                       obstaculos=[o[:5] for o in OBSTACULOS]),
        Lr=Lr, H_kN={k: v / 1e3 for k, v in H.items()},
        C_m={k: v / W for k, v in H.items()},
        temps=TEMPS, n_torres_trecho=len(torres),
        vao_medio_trecho=float(np.mean([v["L"] for v in vaos])),
        folga_min=min(v["folga"] for v in vaos),
        governante={v["cond"]: sum(1 for u in vaos if u["cond"] == v["cond"]) for v in vaos},
        quantitativos=Q, travessias=trav,
    )
    with open(os.path.join(OUT, "exemplo230_perfil.json"), "w", encoding="utf-8") as fp:
        json.dump(res, fp, indent=1, ensure_ascii=False)
    print(f"Lr = {Lr:.1f} m; {len(torres)} torres; vão médio {res['vao_medio_trecho']:.0f} m")
    for i, t in enumerate(torres):
        v = vaos[i] if i < len(vaos) else {}
        print(f"{i+1:2d} {t['tipo']} x={t['x']:6.0f} z={t['z']:6.1f} ext={t['ext']:+3.0f} "
              f"L={v.get('L', 0):4.0f} folga={v.get('folga', 0):5.2f} {v.get('cond', '')} "
              f"Lv={t.get('Lv', 0):4.0f} Lp0={t.get('Lp_frio', 0):4.0f} Lpq={t.get('Lp_quente', 0):4.0f}")
    print(json.dumps(Q, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
