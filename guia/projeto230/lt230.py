#!/usr/bin/env python3
"""
Projeto exemplo (hipotético, didático) de LT CA 230 kV pela ABNT NBR 5422:2024.

    python3 lt230.py            # executa todas as etapas, imprime e grava
                                # resultados.json e resultados.md

Requisitos: Python 3.8+ e numpy. Reaproveita ../nbr5422_clearances.py
(Seção 9 e Anexo C da NBR 5422:2024).

Cada função cita a cláusula da NBR 5422:2024 (ou a referência externa) que
implementa. Os números entre colchetes [..] nos comentários referem-se à lista
de referências do memorial (MEMORIAL.md).
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import nbr5422_clearances as nc  # noqa: E402
from premissas import (CANDIDATOS, SISTEMA, LOCAL, CLIMA, T_ESTRUTURAL, CONDUTOR, OPGW,  # noqa: E402
                       EHS, PARA_RAIOS, G, ISOLADOR, USCD_classe, FERRAGENS_L, FERRAGENS_M,
                       VAO, TORRE, TRONCOS)

R = {}          # resultados
SQ2, SQ3 = math.sqrt(2), math.sqrt(3)


# =========================================================================
# 1. Clima (Seção 4, Anexo A, 8.2)
# =========================================================================
KTUR = {"Sul": 1.08, "Sudeste": 1.12, "Centro-Oeste": 1.12, "Norte": 1.16,
        "Nordeste": 1.16}                                   # Tabela 8
KINT_30S = {"A": 1.17, "B": 1.22, "C": 1.30, "D": 1.48}     # Tabela 9
KINT_3S = {"A": 1.31, "B": 1.41, "C": 1.58, "D": 1.88}      # Tabela 2
GC_COEF = {"A": (0.2914, 1.0468), "B": (0.3733, 0.9762),
           "C": (0.4936, 0.9124), "D": (0.6153, 0.8144)}    # Tabela 10
GT_COEF = {"A": (0.0232, 1.4661), "B": (0.0274, 1.6820),
           "C": (0.0298, 2.2744), "D": (0.0384, 2.9284)}    # Tabela 11


def gumbel_c1c2(n):
    """A.2.2.1: C1 = desvio-padrão, C2 = média de z_i = -ln(-ln(i/(n+1)))."""
    z = [-math.log(-math.log(i / (n + 1.0))) for i in range(1, n + 1)]
    zm = sum(z) / n
    s2 = sum(v * v for v in z) / n - zm * zm
    return math.sqrt(s2), zm


def v_retorno(T):
    """A.2.1.4 / A.2.2: velocidade de referência VR (10 min, 10 m, cat. B)."""
    c1, c2 = gumbel_c1c2(CLIMA["vento_n"])
    a = c1 / CLIMA["vento_desvio"]
    b = CLIMA["vento_media"] - c2 / a
    return b - math.log(-math.log(1.0 - 1.0 / T)) / a


def mu_ar(t):
    """4.7 massa específica do ar (kg/m3)."""
    return 1.225 * 288.15 / (t + 273.15) * math.exp(-1.2e-4 * LOCAL["alt"])


def vp10(T):
    return KTUR[LOCAL["regiao"]] * v_retorno(T)              # 8.2.1.1


KRUG = {"A": 1.08, "B": 1.00, "C": 0.85, "D": 0.67}         # Tabela 1 (4.9.4.2)
ALFA_ALT = {"A": 0.110, "B": 0.160, "C": 0.220, "D": 0.280}  # Tabela 3 (4.9.4.4)


def k_alt(h):
    """4.9.4.4: Kalt = (z/10)^alfa."""
    return (h / 10.0) ** ALFA_ALT[LOCAL["terreno"]]


def vp30(T, h=10.0):
    """8.2.2.1 (Emenda 1): VP30s = Kint x Kalt x Krug x VP, com Kalt na altura média do cabo h."""
    ter = LOCAL["terreno"]
    return KINT_30S[ter] * k_alt(h) * KRUG[ter] * vp10(T)


def vp3(T):
    return 1.15 * KINT_3S[LOCAL["terreno"]] * vp10(T)        # 8.2.3.4


def q0(v, t=None):
    t = CLIMA["t_med_min"] if t is None else t               # 4.7: média das mínimas
    return 0.5 * mu_ar(t) * v * v                            # 8.4.2


def GC(h):
    a, b = GC_COEF[LOCAL["terreno"]]
    return a * math.log(max(h, 10.0)) + b                    # Tabela 10, 8.5.2.3.1


def GT(h):
    a, b = GT_COEF[LOCAL["terreno"]]
    h = max(h, 10.0)
    return -0.0002 * h * h + a * h + b                       # Tabela 11


def GL(L):
    if L < 200:
        return 1.0
    if L >= 800:
        return 0.858
    return 1.693e-10 * L**3 - 1.093e-7 * L**2 - 0.0002686 * L + 1.057   # 8.5.2.4


def Cx_cabo(d):
    return 1.0 if d >= 15e-3 else 1.2                        # 8.5.2.2


def clima():
    c1, c2 = gumbel_c1c2(CLIMA["vento_n"])
    atm = nc.Atmosphere.site(LOCAL["alt"], LOCAL["lat"], LOCAL["lon"], wet=True)
    out = dict(C1=c1, C2=c2, delta=atm.delta, Hc=atm.hc,
               H=nc.h_mean(LOCAL["alt"], LOCAL["lat"]),
               mu=mu_ar(CLIMA["t_med_min"]), Ktur=KTUR[LOCAL["regiao"]])
    out["ventos"] = {T: dict(VR=v_retorno(T), Vp10=vp10(T), Vp30=vp30(T),
                             Vp3=vp3(T)) for T in (2, 10, 50, T_ESTRUTURAL)}
    R["clima"] = out
    return atm


# =========================================================================
# 2. Temperaturas do condutor - método estatístico (Seções 5, 6 e 21)
#    Modelo de equilíbrio térmico: CIGRE TB 601 (2014) [10]
# =========================================================================
def serie_meteorologica(anos=10, seed=5422):
    """Série horária SINTÉTICA (hipotética) de 10 anos (6.4.3): temperatura,
    vento (10 min, 10 m), direção relativa ao eixo da LT e radiação global."""
    rng = np.random.default_rng(seed)
    n = anos * 8760
    hora = np.arange(n) % 24
    dia = (np.arange(n) // 24) % 365
    mes = np.minimum(dia // 30.42, 11).astype(int) + 1
    # temperatura: sazonal + diária + AR(1)
    eps = rng.normal(0.0, 1.0, n)
    ar = np.empty(n)
    ar[0] = 0.0
    for i in range(1, n):
        ar[i] = 0.95 * ar[i - 1] + 0.312 * eps[i]
    ta = (CLIMA["t_med"] + 3.5 * np.cos(2 * np.pi * (dia - 15) / 365)
          + 5.5 * np.sin(2 * np.pi * (hora - 9) / 24) + 1.5 * ar)
    # vento: Weibull k = 1,9, escala maior à tarde
    escala = 2.6 + 0.8 * np.sin(2 * np.pi * (hora - 9) / 24)
    v = escala * rng.weibull(1.9, n)
    ang = rng.uniform(0.0, 90.0, n)              # ângulo vento-eixo da LT (graus)
    # radiação: céu claro x índice de nebulosidade diário
    decl = 23.45 * np.sin(2 * np.pi * (284 + dia) / 365)
    lat = math.radians(LOCAL["lat"])
    hang = np.radians(15.0 * (hora + 0.5 - 12.0))
    sel = (np.sin(lat) * np.sin(np.radians(decl))
           + np.cos(lat) * np.cos(np.radians(decl)) * np.cos(hang))
    sel = np.clip(sel, 0.0, None)
    verao = (mes >= 10) | (mes <= 3)
    kt_dia = np.where(verao[::24], rng.beta(5, 3, n // 24), rng.beta(8, 2, n // 24))
    kt = np.repeat(kt_dia, 24)
    gsol = 1000.0 * sel ** 1.15 * kt
    diurno = (hora >= 6) & (hora < 18)
    return dict(ta=ta, v=v, ang=ang, gsol=gsol, verao=verao, diurno=diurno)


def temp_condutor(I, met, c=CONDUTOR):
    """Resolve P_J + P_S = P_C + P_R (CIGRE TB 601) por bissecção vetorizada."""
    D, ta, v, ang, gs = c["d"], met["ta"], met["v"], met["ang"], met["gsol"]
    rho_r = math.exp(-1.16e-4 * LOCAL["alt"])
    sig = 5.6697e-8
    sin_d = np.sin(np.radians(np.maximum(ang, 1.0)))
    f_ang = np.where(ang <= 24.0, 0.42 + 0.68 * sin_d ** 1.08, 0.42 + 0.58 * sin_d ** 0.90)

    def balanco(T):
        tf = 0.5 * (T + ta)
        lam = 2.368e-2 + 7.23e-5 * tf - 2.763e-8 * tf ** 2
        nu = (1.32e-5 + 9.5e-8 * tf) / rho_r
        re = np.maximum(v, 0.1) * D / nu
        nu90 = np.where(re < 2650, 0.641 * re ** 0.471, 0.048 * re ** 0.800)
        nu_f = nu90 * f_ang
        gr = D ** 3 * np.maximum(T - ta, 1e-6) * G / ((tf + 273.0) * nu ** 2)
        pr = 0.715 - 2.5e-4 * tf
        grpr = gr * pr
        nu_n = np.where(grpr < 1e4, 0.850 * grpr ** 0.188, 0.480 * grpr ** 0.250)
        pc = math.pi * lam * (T - ta) * np.maximum(nu_f, nu_n)
        prad = math.pi * D * sig * c["emiss"] * ((T + 273.0) ** 4 - (ta + 273.0) ** 4)
        pj = I * I * c["kskin"] * c["R20"] * (1.0 + c["aR"] * (T - 20.0))
        ps = c["abs_solar"] * D * gs
        return pj + ps - pc - prad

    lo, hi = ta.copy(), ta + 250.0
    for _ in range(45):
        mid = 0.5 * (lo + hi)
        f = balanco(mid)
        lo = np.where(f > 0, mid, lo)
        hi = np.where(f > 0, hi, mid)
    return 0.5 * (lo + hi)


RISCOS = {  # Tabela 4: risco térmico (prob. de exceder a temperatura)
    ("nominal", "tipica"): 0.15, ("nominal", "limite"): 0.01,
    ("sobrecorrente", "tipica"): 0.05, ("sobrecorrente", "limite"): 0.01}


def periodos(met):
    return {"verão-dia": met["verao"] & met["diurno"],
            "verão-noite": met["verao"] & ~met["diurno"],
            "inverno-dia": ~met["verao"] & met["diurno"],
            "inverno-noite": ~met["verao"] & ~met["diurno"]}


def selecao_condutor(met):
    """Triagem: temperaturas de projeto de cada candidato para Inom/Isob do edital.
    Critérios: t_lim,s <= 90 °C (11.2.8) e corona (Seção 10.5) verificado depois."""
    per = periodos(met)
    out = []
    for cand in CANDIDATOS:
        c = dict(CONDUTOR)
        c.update(cand)
        tp = {}
        for reg, I in (("nominal", SISTEMA["Inom"]), ("sobrecorrente", SISTEMA["Isob"])):
            tc = temp_condutor(I, met, c)
            for cond in ("tipica", "limite"):
                q = 100.0 * (1.0 - RISCOS[(reg, cond)])
                tp[f"{reg}_{cond}"] = max(float(np.percentile(tc[m], q)) for m in per.values())
        perdas = 3 * SISTEMA["Inom"] ** 2 * c["kskin"] * c["R20"] * (1 + c["aR"] * (tp["nominal_tipica"] - 20)) * 1e3
        out.append(dict(nome=c["nome"], d=c["d"], m=c["m"], temps=tp,
                        perdas_kW_km=perdas / 1e3, ok=tp["sobrecorrente_limite"] <= 90.0))
    R["selecao_condutor"] = out


def termico():
    met = serie_meteorologica()
    selecao_condutor(met)
    per = periodos(met)
    out = {"periodos": {}, "projeto": {}}
    for reg, I in (("nominal", SISTEMA["Inom"]), ("sobrecorrente", SISTEMA["Isob"])):
        tc = temp_condutor(I, met)
        for p, msk in per.items():
            d = out["periodos"].setdefault(p, {})
            for cond in ("tipica", "limite"):
                q = 100.0 * (1.0 - RISCOS[(reg, cond)])
                d[f"{reg}_{cond}"] = float(np.percentile(tc[msk], q))
        for cond in ("tipica", "limite"):             # 6.3.4: maior entre períodos
            out["projeto"][f"{reg}_{cond}"] = max(
                out["periodos"][p][f"{reg}_{cond}"] for p in per)
    # Seção 21: correntes admissíveis por período (menor das duas iterações)
    adm = {}
    for reg in ("nominal", "sobrecorrente"):
        for p, msk in per.items():
            sub = {k: v[msk] for k, v in met.items()}
            Ivals = []
            for cond in ("tipica", "limite"):
                talvo = out["projeto"][f"{reg}_{cond}"]
                q = 100.0 * (1.0 - RISCOS[(reg, cond)])
                lo, hi = 100.0, 4000.0
                for _ in range(30):
                    mid = 0.5 * (lo + hi)
                    if np.percentile(temp_condutor(mid, sub), q) > talvo:
                        hi = mid
                    else:
                        lo = mid
                Ivals.append(0.5 * (lo + hi))
            adm.setdefault(p, {})[reg] = min(Ivals)
    out["correntes_admissiveis"] = adm
    out["meteo_resumo"] = dict(ta_media=float(met["ta"].mean()),
                               ta_p99=float(np.percentile(met["ta"], 99)),
                               v_media=float(met["v"].mean()),
                               v_p10=float(np.percentile(met["v"], 10)),
                               g_max=float(met["gsol"].max()))
    R["termico"] = out
    return out["projeto"]


# =========================================================================
# 3. Mudança de estado dos cabos (11.2) - equação de estado (parábola/catenária)
#    Método não fixado pela norma (11.2.1.2); usa-se CIGRE TB 324 [11]
# =========================================================================
def flecha(H, w, L):
    """Catenária: flecha no meio do vão nivelado (m)."""
    return H / w * (math.cosh(w * L / (2.0 * H)) - 1.0)


def mudanca_estado(H1, w1, t1, w2, t2, c, L):
    """Equação de mudança de estado (parabólica, vão regulador L):
       H2 - H1 + EA w2^2 L^2/(24 H2^2) - EA w1^2 L^2/(24 H1^2) + EA a (t2-t1) = 0
       Resolve-se H2 por Newton."""
    EA = c["E"] * c["A"]
    K = H1 - EA * w1 ** 2 * L ** 2 / (24 * H1 ** 2) - EA * c["alpha"] * (t2 - t1)
    H = max(H1, 1000.0)
    for _ in range(100):
        f = H ** 3 - K * H ** 2 - EA * w2 ** 2 * L ** 2 / 24.0
        df = 3 * H ** 2 - 2 * K * H
        Hn = H - f / df
        if abs(Hn - H) < 1e-6:
            return Hn
        H = Hn
    return H


def peso(c):
    return c["m"] * G


def vento_cabo_por_m(c, V, L, h):
    """8.5.2.1 (por metro, Omega = 90°)."""
    return q0(V) * Cx_cabo(c["d"]) * GC(h) * GL(L) * c["d"]


def vento3s_cabo_por_m(c, V, GL3s=0.3):
    return q0(V) * Cx_cabo(c["d"]) * GL3s * c["d"]           # 8.5.4.1


class Cabo:
    """Estados do cabo a partir da condição de governo (EDS, 11.3)."""

    def __init__(self, c, H_eds, t_eds, L, h_med):
        self.c, self.L, self.h = c, L, h_med
        self.w = peso(c)
        self.H0, self.t0 = H_eds, t_eds        # estado inicial de referência

    def H(self, t, w=None, final=False):
        w = self.w if w is None else w
        dt = self.c.get("dT_fluencia", 0.0) if final else 0.0
        return mudanca_estado(self.H0, self.w, self.t0, w, t + dt, self.c, self.L)

    def T_max(self, H, w):
        """Tração máxima (no suporte) na catenária: T = H + w f."""
        return H + w * flecha(H, w, self.L)

    def f(self, t, final=True):
        H = self.H(t, final=final)
        return flecha(H, self.w, self.L)


def mecanico(temps, hmed=18.0):
    c, L = CONDUTOR, VAO["regulador"]
    w = peso(c)
    # Condição de governo: H/p na média das mínimas do mês mais frio, inicial (11.2.3, 11.3.1)
    Hp_lim = c["Hp_tab16"]                           # Tabela 16, cat. B, CAA
    Hp_adot = c["Hp_eds"]
    cab = Cabo(c, Hp_adot * w, CLIMA["t_med_min_frio"], L, hmed)
    V10 = vp10(T_ESTRUTURAL)
    V3 = vp3(T_ESTRUTURAL)
    w10 = math.hypot(w, vento_cabo_por_m(c, V10, L, hmed))
    w3 = math.hypot(w, vento3s_cabo_por_m(c, V3))
    casos = {}

    def caso(nome, t, ww, final, lim, ref):
        H = cab.H(t, ww, final)
        T = cab.T_max(H, ww)
        casos[nome] = dict(t=t, w=ww, H=H, T=T, pct=100 * T / c["RTS"],
                           lim=lim, ref=ref, f=flecha(H, ww, L),
                           ok=(lim is None or 100 * T / c["RTS"] <= lim))

    caso("Temperatura mínima (0 °C), inicial", CLIMA["t_min"], w, False, 40, "11.2.2")
    caso("EDS: média mín. mês frio, inicial", CLIMA["t_med_min_frio"], w, False, None, "11.2.3/11.3.1")
    caso(f"Vento 10 min T={T_ESTRUTURAL} anos, inicial", CLIMA["t_med_min"], w10, False, 70, "11.2.4.1")
    caso(f"Vento 3 s T={T_ESTRUTURAL} anos, inicial", CLIMA["t_med_min"], w3, False, 70, "11.2.4.2")
    caso("Maior duração: temperatura média, final", CLIMA["t_med"], w, True, None, "12.3.6")
    for k, t in temps.items():
        caso(f"Condutor {k.replace('_', ' ')} ({t:.1f} °C), final", t, w, True, None, "11.2.5")
    R["mecanico_condutor"] = dict(Hp_lim=Hp_lim, Hp_adot=Hp_adot, H_eds=Hp_adot * w,
                                  w=w, w10=w10, w3=w3, V10=V10, V3=V3, casos=casos)
    return cab


def para_raios(cab_cond):
    """Tração dos para-raios: flecha final EDS <= 90 % da flecha do condutor
    (prática de editais/projetos; garante afastamento cabo-PR no meio do vão)."""
    L = VAO["regulador"]
    f_cond = cab_cond.f(CLIMA["t_med"], final=True)
    out = {}
    for pr in PARA_RAIOS:
        w = peso(pr)
        lo, hi = 1000.0, 0.6 * pr["RTS"]
        for _ in range(60):                               # bissecção em H_eds inicial
            mid = 0.5 * (lo + hi)
            cb = Cabo(pr, mid, CLIMA["t_med_min_frio"], L, 30.0)
            if cb.f(CLIMA["t_med"], final=True) > 0.9 * f_cond:
                lo = mid
            else:
                hi = mid
        cb = Cabo(pr, hi, CLIMA["t_med_min_frio"], L, 30.0)
        V10 = vp10(T_ESTRUTURAL)
        w10 = math.hypot(w, vento_cabo_por_m(pr, V10, L, 30.0))
        H10 = cb.H(CLIMA["t_med_min"], w10)
        Hmin = cb.H(CLIMA["t_min"])
        out[pr["nome"]] = dict(H_eds=hi, pct_eds=100 * hi / pr["RTS"],
                               f_final_med=cb.f(CLIMA["t_med"]),
                               T_vento10=cb.T_max(H10, w10),
                               pct_vento10=100 * cb.T_max(H10, w10) / pr["RTS"],
                               pct_tmin=100 * cb.T_max(Hmin, w) / pr["RTS"],
                               H_maior_duracao=cb.H(CLIMA["t_med"], final=True),
                               cabo=cb)
    R["para_raios"] = {k: {kk: vv for kk, vv in v.items() if kk != "cabo"}
                       for k, v in out.items()}
    R["para_raios"]["f_condutor_final_med"] = f_cond
    return out


# =========================================================================
# 4. Isolamento (Seção 9) e balanço (8.9)
# =========================================================================
def balanco(T, h=10.0, c=CONDUTOR):
    """8.9.1 a 8.9.5: ângulos médio, máximo e mínimo (graus); h = altura média do cabo
    para Kalt (8.2.2.1, Emenda 1)."""
    V = vp30(T, h)
    K = 1.0 if V < 10 else 0.3 + 3.68 * math.exp(-0.163 * V)
    beta = math.degrees(math.atan(K * q0(V) * c["d"] / (peso(c) * VAO["Lp_sobre_Lm_balanco"])))
    sig = 2.25 * (1.0 - math.exp(-V * V / 230.0))
    return dict(T=T, h=h, Kalt=k_alt(h), V30=V, q0=q0(V), K=K, beta=beta, sigma=sig,
                bmax=beta + 2 * sig, bmin=beta - 2 * sig)


def isolamento(atm, h_bal=20.0):
    """h_bal: altura média da fase mais alta (A), para Kalt no balanço (8.2.2.1)."""
    Un, Umax = SISTEMA["Un"], SISTEMA["Umax"]
    ftmo = Umax / Un
    # 9.3.1: número de isoladores pela distância de escoamento (IEC TS 60815)
    usc = USCD_classe[LOCAL["poluicao"]]
    esc_min = usc * Umax / SQ3                        # mm (USCD referida a Um/sqrt3)
    n_iso = math.ceil(esc_min / (ISOLADOR["escoamento"] * 1000.0))
    Li = n_iso * ISOLADOR["passo"] + FERRAGENS_L
    arco = n_iso * ISOLADOR["passo"]                  # distância de arco ~ altura das unidades
    # distâncias mínimas (Seção 9) - mesmas premissas do estudo clearances/
    kg, kg_pp, alpha, kcs, rs = 1.25, 1.52, 0.33, 1.20, 1.4
    d = dict(
        ff_pg=nc.d_ff_pg(Un, ftmo, kg, atm), ff_pp=nc.d_ff_pp(Un, ftmo, kg_pp, atm),
        fl_pg=nc.d_fl_pg(Un, SISTEMA["Fsfl"], kcs, kg, atm),
        fl_pp=nc.d_fl_pp(Un, SISTEMA["Fsfl"], kcs, rs, kg_pp, alpha, atm)[0],
        fr_pg=nc.d_fr_pg(SISTEMA["Ufr"], kg, atm)[0],
        fr_pp=nc.d_fr_pp(SISTEMA["Ufr"], kg_pp, atm))
    b_ff, b_fl = balanco(10, h_bal), balanco(2, h_bal)   # 9.6.2.1 a) e b)
    folga = TORRE["folga_ferragem"]
    # distância horizontal do ponto de suspensão à face do montante (e) - 9.6.2
    e_req = {
        "frequência fundamental (β máx, T=10 anos)": d["ff_pg"] + folga + Li * math.sin(math.radians(b_ff["bmax"])),
        "frente lenta (β máx, T=2 anos)": d["fl_pg"] + folga + Li * math.sin(math.radians(b_fl["bmax"])),
        "frente rápida (sem vento)": d["fr_pg"] + folga,
    }
    e = math.ceil(max(e_req.values()) * 10) / 10.0
    # Delta: afastamento horizontal da fase ao eixo = meia largura do tronco + e
    S = TORRE["largura_tronco"] / 2.0 + e
    # Distância vertical entre os braços do mesmo lado (A sobre C): o condutor de
    # cima, em repouso, deve ficar a d + folga do banzo superior do braço de baixo
    # (pior caso: frente rápida, sem vento, 9.5.1) -> dz = Li + h_braco + d + folga
    d_vert = max(d["ff_pg"], d["fl_pg"], d["fr_pg"]) + folga
    dz = math.ceil((Li + TORRE["h_braco"] + d_vert) * 10) / 10.0
    # 9.6.3: fases na torre, cadeias em βmax e βmin (mesmo sentido), todos os pares
    dfase = {}
    for nome, b, dmin in (("ff", b_ff, d["ff_pp"]), ("fl", b_fl, d["fl_pp"])):
        dfase[nome] = dict(dist=dist_fases(fases_rel(S, dz), Li, b["bmax"], b["bmin"]) - 2 * folga,
                           req=dmin)
    # live-line (7.5) - IEEE 516 via script
    ll_pg, ll_pp = nc.mad_ieee516(Umax, nc.osha_default_T(Umax), LOCAL["alt"])
    R["isolamento"] = dict(USCD=usc, escoamento_min_mm=esc_min, n_isoladores=n_iso,
                           Li=Li, arco=arco, dist=d, balanco_ff=b_ff, balanco_fl=b_fl,
                           e_req=e_req, e=e, S=S, dz=dz, d_vert=d_vert, fases_torre=dfase,
                           linha_viva=dict(pg=ll_pg, pp=ll_pp,
                                           nr10=nc.nr10(SISTEMA["Un"])))
    return Li, S, d


def fases_rel(S, dz):
    """Posição das fases na torre relativa à fixação da fase mais baixa (C):
    A (esquerda, em cima), B (direita, no meio), C (esquerda, embaixo)."""
    return [(-S, dz), (S, dz / 2.0), (-S, 0.0)]


def dist_fases(fases, L, bmax, bmin):
    """Menor distância entre fases com o pêndulo de comprimento L (cadeia, ou flecha +
    cadeia no meio do vão) de uma fase em bmax e o da outra em bmin, mesmo sentido do
    vento, testando as duas atribuições (9.6.3, 9.6.4)."""
    out = 1e9
    for i in range(3):
        for j in range(3):
            if i == j:
                continue
            (xi, yi), (xj, yj) = fases[i], fases[j]
            for bi, bj in ((bmax, bmin), (bmin, bmax)):
                pi = (xi + L * math.sin(math.radians(bi)), yi - L * math.cos(math.radians(bi)))
                pj = (xj + L * math.sin(math.radians(bj)), yj - L * math.cos(math.radians(bj)))
                out = min(out, math.hypot(pi[0] - pj[0], pi[1] - pj[1]))
    return out


# =========================================================================
# 5. Distâncias de segurança (Seção 7) e altura da torre
# =========================================================================
TAB5 = [  # (obstáculo, kg, PbV) - Tabela 5 (PbV já inclui altura do obstáculo + 0,60)
    ("Locais acessíveis apenas a pedestres", 1.47, 4.20),
    ("Locais onde circulam máquinas agrícolas", 1.18, 4.40),
    ("Rodovias, ruas e avenidas", 1.18, 5.90),
    ("Ferrovias não eletrificadas", 1.18, 6.90),
    ("Ferrovias eletrificadas", 1.40, 10.20),
    ("Linha de energia c/ para-raios (sobre o PR)", 1.45, 0.80),
    ("Vegetação de preservação permanente (sobre a copa)", 1.18, 2.10),
]
KCS_TAB6 = {"tipica": 1.35, "limite": 1.25}


def Pe(kg, kcs, atm):
    """7.2.5.1: Pe = d_ft,fl (9.4.1) com kg da Tabela 5 e Kcs da Tabela 6."""
    return nc.d_fl_pg(SISTEMA["Un"], SISTEMA["Fsfl"], kcs, kg, atm)


def distancias_verticais(atm):
    out = []
    for nome, kg, pbv in TAB5:
        pt, pl = Pe(kg, KCS_TAB6["tipica"], atm), Pe(kg, KCS_TAB6["limite"], atm)
        dv_lim_n = pbv + 0.60 + pl                                  # 7.2.2.2
        dv_tip_n = max(pbv + 0.90 + pt, dv_lim_n + 0.90)            # 7.2.2.1
        dv_tip_s = pbv + 0.60 + pt                                  # 7.2.3.1
        dv_lim_s = pbv + pl                                         # 7.2.3.2
        out.append(dict(obstaculo=nome, kg=kg, PbV=pbv, Pe_tip=pt, Pe_lim=pl,
                        nominal_tipica=dv_tip_n, nominal_limite=dv_lim_n,
                        sobrecorrente_tipica=dv_tip_s, sobrecorrente_limite=dv_lim_s))
    R["DV"] = out
    return out


def distancia_horizontal(atm):
    """7.3.2-7.3.3: DH = PbH + Pe_tip,n, com Kg = 1,28 (Tabela 7)."""
    pt = Pe(1.28, KCS_TAB6["tipica"], atm)
    out = {n: dict(PbH=p, Pe=pt, DH=p + pt) for n, p in
           (("Edificações", 4.00), ("Veículos rodoviários e ferroviários", 1.10),
            ("Vegetação de preservação permanente", 3.00))}
    R["DH"] = out
    return out


def altura_torre(cab, temps, dvs, Li):
    """Altura do ponto de suspensão (mísula) para o vão regulador em terreno plano:
    max_k (DV_k + f_k) + Li, sobre os quatro pares (temperatura, DV) de 6.3.5."""
    L = VAO["regulador"]
    linhas = []
    for dv in dvs[:2]:     # pedestres e máquinas agrícolas (trecho rural)
        for k, t in temps.items():
            f = cab.f(t, final=True)
            linhas.append(dict(obst=dv["obstaculo"], cond=k, t=t, f=f,
                               DV=dv[k], h_cabo=dv[k] + f))
    h_cabo = max(r["h_cabo"] for r in linhas)
    h_misula = math.ceil((h_cabo + Li) * 2) / 2.0           # múltiplo de 0,5 m
    R["altura"] = dict(L=L, tabela=linhas, h_cabo_min=h_cabo, h_misula=h_misula,
                       h_fixacao_cabo=h_misula - Li)
    # vão máximo em terreno plano para essa torre (útil na plotação)
    hc = h_misula - Li
    vmax = {}
    for k, t in temps.items():
        H = cab.H(t, final=True)
        dv = max(d[k] for d in dvs[:2])
        f_adm = hc - dv
        vmax[k] = 2.0 * H / cab.w * math.acosh(1.0 + f_adm * cab.w / H)
    R["altura"]["vao_max_plano"] = vmax
    R["altura"]["vao_max_plano_governante"] = min(vmax.values())
    return h_misula


def travessia_rodovia(cab, temps, dvs, h_misula, Li):
    """Exemplo de travessia de rodovia (20.4) num vão de 380 m com a rodovia a
    120 m da torre mais próxima, terreno plano, ambas as torres com a mesma altura."""
    L, x = 380.0, 120.0
    dv = [d for d in dvs if d["obstaculo"].startswith("Rodovias")][0]
    hc = h_misula - Li
    res = []
    for k, t in temps.items():
        H = cab.H(t, final=True)        # aproximação: H do vão regulador
        a = H / cab.w
        y = a * (math.cosh((x - L / 2) / a) - math.cosh(L / 2 / a))
        res.append(dict(cond=k, t=t, folga_vertical=hc + y, DV=dv[k],
                        ok=hc + y >= dv[k]))
    R["travessia_rodovia"] = dict(L=L, x=x, casos=res)



# =========================================================================
# 5b. Estudo de alternativas: parâmetro H/p x vão regulador -> altura da torre
# =========================================================================
def estudo_alternativas(temps, dvs, Li):
    c = CONDUTOR
    w = peso(c)
    rows = []
    for Hp in (1100.0, 1300.0, 1500.0, 1700.0, 2000.0):
        for L in (400.0, 450.0, 500.0):
            cb = Cabo(c, Hp * w, CLIMA["t_med_min_frio"], L, 18.0)
            hc = max(dv[k] + cb.f(t) for dv in dvs[:2] for k, t in temps.items())
            V10 = vp10(T_ESTRUTURAL)
            w10 = math.hypot(w, vento_cabo_por_m(c, V10, L, 18.0))
            H10 = cb.H(CLIMA["t_med_min"], w10)
            rows.append(dict(Hp=Hp, L=L, h_misula=hc + Li, f_med=cb.f(CLIMA["t_med"]),
                             pct_eds=100 * Hp * w / c["RTS"],
                             pct_v10=100 * cb.T_max(H10, w10) / c["RTS"],
                             torres_km=1000.0 / L,
                             amortecedor=Hp > c["Hp_tab16"]))
    R["alternativas"] = rows


def meio_vao(cab, S, Li, d):
    """9.6.4: fases no meio do vão, uma em βmax e outra em βmin (mesmo vento de
    9.6.2.1); complementado pela fórmula da EN 50341-1 5.4.3 / CIGRE TB 348 [12]:
    D_pp,min = k sqrt(f + lk) + k2 D_pp, com k = 0,65 (βmax entre 40° e 55°... ver
    tabela da EN 50341-2-x) e k2 = 0,75."""
    f = cab.f(CLIMA["t_med"])
    out = {}
    fr = fases_rel(S, R["isolamento"]["dz"])
    dmin_geo = min(math.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(fr) for b in fr[i + 1:])
    for nome, T, dmin in (("ff", 10, d["ff_pp"]), ("fl", 2, d["fl_pp"])):
        b = balanco(T, R["isolamento"]["balanco_ff"]["h"])
        out[nome] = dict(f=f, dist=dist_fases(fr, f + Li, b["bmax"], b["bmin"]), req=dmin)
    out["EN50341"] = dict(req=0.65 * math.sqrt(f + Li) + 0.75 * d["ff_pp"], S=dmin_geo)
    R["meio_vao"] = out


def contrapeso(R0_alvo, rho=None, n=4, a=4.5e-3, prof=0.5, eta=0.70):
    """Comprimento de cada um de n ramais de contrapeso (fio de aço 9 mm) para
    atingir R0 em baixa frequência (fórmula de Sunde para fio enterrado, com
    fator de utilização eta para os n ramais) [24]."""
    rho = LOCAL["rho_solo"] if rho is None else rho

    def Rn(l):
        R1 = rho / (math.pi * l) * (math.log(2 * l / math.sqrt(2 * a * prof)) - 1)
        return R1 / (n * eta)
    lo, hi = 1.0, 2000.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if Rn(mid) > R0_alvo:
            lo = mid
        else:
            hi = mid
    return hi

# =========================================================================
# 6. Faixa de passagem (Seção 17), campos (Seção 10), corona, RI e RA
# =========================================================================
def faixa(cab, S, Li, atm):
    # 17.2.2.2 b) e c): altura média das fases no suporte; vento de 30 s, T = 50 anos
    h_sup = R["altura"]["h_fixacao_cabo"] + R["isolamento"]["dz"] / 2.0
    b = balanco(50, h_sup)
    t = CLIMA["t_max_med"]
    f = cab.f(t, final=True)
    beta = b["bmax"]                                        # 17.2.2.3 -> 8.9 (βmax)
    d = (f + Li) * math.sin(math.radians(beta))             # 17.2.2.5
    D = R["DH"]["Edificações"]["DH"]
    L = 2.0 * (S + d + D)
    Ladot = 2.0 * math.ceil(L / 2.0)                        # arredonda p/ metro par
    R["faixa"] = dict(balanco=b, t=t, f=f, b=S, d=d, D=D, L_calc=L, L_adot=Ladot)
    return Ladot


def h_pr_torre(h_fix):
    """Altura dos para-raios na torre: braço superior + h_pr_acima."""
    return h_fix + R["isolamento"]["dz"] + R["isolamento"]["Li"] + TORRE["h_pr_acima"]


def campos(h_meio, h_pr_meio, S, Ladot):
    """h_meio: altura da fase mais baixa no meio do vão; as outras ficam dz/2 e dz acima."""
    """Campo elétrico (método das imagens, coeficientes de Maxwell) e campo
    magnético (Biot-Savart, sem correntes de retorno no solo) a 1,5 m do solo
    (10.1.4.1). Limites: ANEEL REN 915/2021 [16]."""
    eps0 = 8.854e-12
    c = CONDUTOR
    fr = fases_rel(S, R["isolamento"]["dz"])
    npr = len(PARA_RAIOS)
    xs = [p[0] for p in fr] + list(TORRE["pr_x"])
    ys = [h_meio + p[1] for p in fr] + [h_pr_meio] * npr
    rs = [c["d"] / 2] * 3 + [pr["d"] / 2 for pr in PARA_RAIOS]
    n = 3 + npr
    P = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i == j:
                P[i, j] = math.log(2 * ys[i] / rs[i])
            else:
                P[i, j] = math.log(math.hypot(xs[i] - xs[j], ys[i] + ys[j])
                                   / math.hypot(xs[i] - xs[j], ys[i] - ys[j]))
    P /= 2 * math.pi * eps0
    Vf = SISTEMA["Umax"] * 1e3 / SQ3
    a = np.exp(1j * 2 * np.pi / 3)
    V = np.array([Vf, Vf * a ** 2, Vf * a] + [0] * npr, dtype=complex)
    # fases transpostas não importam no perfil a 1,5 m para circuito simples
    # (ordem ABC): reduz-se o sistema eliminando os PR (potencial nulo)
    q = np.linalg.solve(P, V)
    I = SISTEMA["Isob"]
    Ivec = np.array([I, I * a ** 2, I * a], dtype=complex)
    xg = np.arange(-60.0, 60.01, 0.5)
    y0 = 1.5
    E, B = [], []
    for x in xg:
        ex = ey = 0j
        for k in range(n):
            for sgn, yk in ((1, ys[k]), (-1, -ys[k])):
                dx, dy = x - xs[k], y0 - yk
                r2 = dx * dx + dy * dy
                ex += sgn * q[k] / (2 * math.pi * eps0) * dx / r2
                ey += sgn * q[k] / (2 * math.pi * eps0) * dy / r2
        E.append(math.sqrt(abs(ex) ** 2 + abs(ey) ** 2) / 1e3)      # kV/m (rms)
        bx = by = 0j
        for k in range(3):
            dx, dy = x - xs[k], y0 - ys[k]
            r2 = dx * dx + dy * dy
            bx += 2e-7 * Ivec[k] * (-dy) / r2
            by += 2e-7 * Ivec[k] * dx / r2
        B.append(math.sqrt(abs(bx) ** 2 + abs(by) ** 2) * 1e6)      # µT (rms)
    E, B = np.array(E), np.array(B)
    borda = Ladot / 2.0
    ib = np.argmin(np.abs(np.abs(xg) - borda) + 1e-9 * xg)
    ib2 = int(np.argmin(np.abs(xg + borda)))
    ib = ib if E[ib] >= E[ib2] else ib2                     # borda mais desfavorável
    # gradiente superficial (carga / 2 pi eps0 r), kV/cm rms
    grad = [abs(q[k]) / (2 * math.pi * eps0 * rs[k]) / 1e5 for k in range(3)]
    R["campos"] = dict(h_meio=h_meio, E_max=float(E.max()), B_max=float(B.max()),
                       E_borda=float(E[ib]), B_borda=float(B[ib]), borda=borda,
                       lim=dict(E_ocup=8.33, E_pub=4.17, B_ocup=1000.0, B_pub=200.0),
                       perfil=dict(x=xg[::4].tolist(), E=E[::4].tolist(), B=B[::4].tolist()))
    return grad


def corona_ri_ra(h_med, S, Ladot, atm):
    """Gradiente superficial na altura média; corona visível (Peek) [19];
    RI pela fórmula CIGRE [20]; RA pela fórmula BPA [21]."""
    grad = campos_grad_altura(h_med, S)
    fr = fases_rel(S, R["isolamento"]["dz"])
    r_cm = CONDUTOR["d"] / 2 * 100
    delta = atm.delta
    m = 0.82                                   # fator de superfície (cabo encordoado)
    Ev = 30.0 * m * delta * (1 + 0.301 / math.sqrt(delta * r_cm)) / SQ2   # kV/cm rms
    gmax = max(grad)
    # RI (CIGRE, tempo bom, 0,5 MHz) a D metros da fase mais próxima; soma das fases
    borda = Ladot / 2.0
    xs = [p[0] for p in fr]
    hs = [h_med + p[1] for p in fr]
    ri = []
    for x, h, g in zip(xs, hs, grad):
        D = math.hypot(borda + abs(x) * (1 if x < 0 else -1), h)       # borda do lado de A e C
        ri.append(3.5 * g + 12 * r_cm - 33 * math.log10(D / 20.0) - 30.0)
    ri_tot = max(ri) if max(ri) - sorted(ri)[-2] >= 3 else (max(ri) + sorted(ri)[-2]) / 2 + 1.5
    # RA (BPA, chuva L50): SLA = 120 log g + 55 log d - 11,4 log D + AN0,
    # d em cm, AN0 = -115,4 dBA para n < 3 subcondutores (EPRI Red Book [21])
    d_cm = CONDUTOR["d"] * 100
    ra = [120 * math.log10(g) + 55 * math.log10(d_cm)
          - 11.4 * math.log10(math.hypot(borda + abs(x) * (1 if x < 0 else -1), h - 1.5)) - 115.4
          for x, h, g in zip(xs, hs, grad)]
    ra_tot = 10 * math.log10(sum(10 ** (v / 10) for v in ra))
    # campo de sinal AM mínimo típico 66 dBµV/m (premissa) -> SNR
    R["corona"] = dict(grad=[float(g) for g in grad], gmax=gmax, Ev=Ev, razao=gmax / Ev,
                       RI_borda=ri_tot, SNR=66.0 - ri_tot, RA_borda_chuva=ra_tot)


def campos_grad_altura(h, S):
    eps0 = 8.854e-12
    fr = fases_rel(S, R["isolamento"]["dz"])
    npr = len(PARA_RAIOS)
    xs = [p[0] for p in fr] + list(TORRE["pr_x"])
    hpr = h + R["isolamento"]["dz"] + R["isolamento"]["Li"] + TORRE["h_pr_acima"] - 2.0   # PR com flecha menor
    ys = [h + p[1] for p in fr] + [hpr] * npr
    rs = [CONDUTOR["d"] / 2] * 3 + [pr["d"] / 2 for pr in PARA_RAIOS]
    n = 3 + npr
    P = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            P[i, j] = (math.log(2 * ys[i] / rs[i]) if i == j else
                       math.log(math.hypot(xs[i] - xs[j], ys[i] + ys[j])
                                / math.hypot(xs[i] - xs[j], ys[i] - ys[j])))
    P /= 2 * math.pi * eps0
    Vf = SISTEMA["Umax"] * 1e3 / SQ3
    a = np.exp(1j * 2 * np.pi / 3)
    q = np.linalg.solve(P, np.array([Vf, Vf * a ** 2, Vf * a] + [0] * npr, dtype=complex))
    return [abs(q[k]) / (2 * math.pi * eps0 * rs[k]) / 1e5 for k in range(3)]


# =========================================================================
# 7. Desempenho a descargas atmosféricas (critério ONS/edital) - IEEE 1243 [22],
#    CIGRE TB 63 / Hileman [23]
# =========================================================================
def p_exc(I):
    return 1.0 / (1.0 + (I / 31.0) ** 2.6)          # Anderson-Eriksson (IEEE 1243)


def descargas(h_fix, f_cond, f_pr, S, Li):
    """h_fix: fixação da fase mais baixa. Blindagem: modelo eletrogeométrico 2D com
    todas as fases e para-raios (cada fase só recebe as descargas cujo ponto de
    orientação está mais perto dela); backflashover: fase de menor acoplamento."""
    Ng = LOCAL["Ng"]
    hpr_t = h_pr_torre(h_fix)
    ypr = hpr_t - 2.0 / 3.0 * f_pr                  # alturas médias
    pxs = list(TORRE["pr_x"])
    fr = fases_rel(S, R["isolamento"]["dz"])
    ys_f = [h_fix - 2.0 / 3.0 * f_cond + p[1] for p in fr]
    xs_f = [p[0] for p in fr]
    # --- blindagem: modelo eletrogeométrico 2D (IEEE 1243)
    U50 = SISTEMA["Ufr"] / (1 - 1.3 * 0.03)
    yA = max(ys_f)
    Zc = 60 * math.log(2 * yA / (CONDUTOR["d"] / 2)) * 0.9  # c/ corona aprox.
    Ic = 2 * U50 / Zc

    def Dc(I, k):
        xc, yc = xs_f[k], ys_f[k]
        rc = 10 * I ** 0.65
        beta = 0.36 + 0.168 * math.log(43 - yc) if yc < 40 else 0.22
        rg = beta * rc
        exp = 0.0
        N = 4000
        prev = None
        for m in range(N + 1):
            th = 2 * math.pi * m / N                 # círculo completo
            px, py = xc + rc * math.cos(th), yc + rc * math.sin(th)
            livre = (py > rg
                     and all(math.hypot(px - xp, py - ypr) > rc for xp in pxs)
                     and all(math.hypot(px - xs_f[j], py - ys_f[j]) > rc
                             for j in range(3) if j != k))
            if prev is not None and livre and prev[1]:
                exp += abs(px - prev[0])
            prev = (px, livre)
        return exp
    Is = np.linspace(Ic, 200.0, 400)
    dI = Is[1] - Is[0]
    dens = -(np.array([p_exc(i + 0.01) for i in Is]) - np.array([p_exc(i) for i in Is])) / 0.01
    sffor_f, Imax_f = [], []
    for k in range(3):
        dcs = np.array([Dc(i, k) for i in Is])
        sffor_f.append(0.1 * Ng * float(np.sum(dcs * dens) * dI))   # /100 km/ano
        Imax_f.append(float(Is[np.argmax(dcs <= 1e-6)]) if np.any(dcs <= 1e-6) else None)
    sffor = sum(sffor_f)
    Imax = max([v for v in Imax_f if v is not None], default=None)
    # --- backflashover: método simplificado CIGRE/Hileman, n para-raios
    npr = len(pxs)
    rpr = [pr["d"] / 2 for pr in PARA_RAIOS]
    Zpp = np.array([[60 * math.log(2 * ypr / rpr[i]) if i == j else
                     60 * math.log(math.hypot(pxs[i] - pxs[j], 2 * ypr) / abs(pxs[i] - pxs[j]))
                     for j in range(npr)] for i in range(npr)])
    Zg = float(Zpp.sum()) / npr ** 2              # impedância equivalente dos PR em paralelo
    b = max(pxs) - min(pxs)
    Cs = []
    for x, y in zip(xs_f, ys_f):
        Zjc = [60 * math.log(math.hypot(x - xp, ypr + y) / math.hypot(x - xp, ypr - y)) for xp in pxs]
        Cs.append((sum(Zjc) / npr) / Zg)
    C = min(Cs)                                     # fase de menor acoplamento
    Ts = VAO["regulador"] / (0.9 * 300.0)           # µs
    vpf = 0.7 * SISTEMA["Umax"] * SQ2 / SQ3         # valor médio aproximado (kV)
    NL = Ng * (28 * hpr_t ** 0.6 + b) / 10.0        # descargas/100 km/ano (Eriksson)
    res = {}
    for R0 in (8.0, 10.0, 12.0, 15.0, 20.0, 30.0):
        Ig = 400.0 * LOCAL["rho_solo"] / (2 * math.pi * R0 ** 2)   # kA
        I = 100.0
        for _ in range(100):
            Ri = R0 / math.sqrt(1 + I / Ig)
            Re = Zg * Ri / (Zg + 2 * Ri)
            tau = Zg / Ri * Ts
            CFOns = (0.977 + 2.82 / tau) * U50
            In = (CFOns - vpf) / ((1 - C) * Re)
            if abs(In - I) < 1e-4:
                break
            I = 0.5 * (I + In)
        res[R0] = dict(Ic=I, BFR=0.6 * NL * p_exc(I))
    # R0 máximo para total <= 2 desligamentos/100 km/ano (alvo adotado)
    r0s = sorted(res)
    R0max = None
    for r_a, r_b in zip(r0s[:-1], r0s[1:]):
        fa, fb = res[r_a]["BFR"] + sffor, res[r_b]["BFR"] + sffor
        if fa <= 2.0 < fb:
            R0max = r_a + (2.0 - fa) * (r_b - r_a) / (fb - fa)
    cp = {r: contrapeso(r) for r in (10.0, 15.0, 20.0)}
    R["descargas_extra"] = dict(R0max=R0max, contrapeso_l=cp)
    R["descargas"] = dict(Ng=Ng, NL=NL, U50=U50, Zc=Zc, Ic_blindagem=Ic, Imax_blindagem=Imax,
                          SFFOR=sffor, Zg=Zg, C=C, backflash=res,
                          total_R0=res[TORRE["R0"]]["BFR"] + sffor,
                          SFFOR_fases=sffor_f, Imax_fases=Imax_f,
                          ang_blindagem_fases=[math.degrees(math.atan2(abs(x - min(pxs, key=lambda p: abs(p - x))), ypr - y))
                                               for x, y in zip(xs_f, ys_f)],
                          ang_blindagem=math.degrees(math.atan2(abs(xs_f[0] - min(pxs, key=lambda p: abs(p - xs_f[0]))), ypr - ys_f[0])),
                          ang_blindagem_torre=math.degrees(math.atan2(
                              abs(xs_f[0] - min(pxs, key=lambda p: abs(p - xs_f[0]))), TORRE["h_pr_acima"] + Li)),
                          C_fases=Cs)


# =========================================================================
# 8. Árvore de carregamento da torre S (Seção 12, Tabela 17)
# =========================================================================
def cargas(cab, prs, h_fix, Li):
    c, Lm = CONDUTOR, VAO["medio"]
    phi = math.radians(VAO["deflexao"])
    w = peso(c)
    hmed_c = h_fix - 2.0 / 3.0 * cab.f(CLIMA["t_med_min"], final=False)
    V10, V3 = vp10(T_ESTRUTURAL), vp3(T_ESTRUTURAL)
    n = R["isolamento"]["n_isoladores"]
    W_ins = (n * ISOLADOR["massa"] + FERRAGENS_M) * G
    Si = n * ISOLADOR["passo"] * ISOLADOR["D"]                          # 8.6.2
    h_ins = h_fix + Li / 2.0
    Ai10 = q0(V10) * 1.2 * GT(h_ins) * Si                               # 8.6.1
    Ai3 = q0(V3) * 1.2 * GT(10.0) * Si                                  # 8.6.1.2
    m10 = R["mecanico_condutor"]["casos"]
    T10 = [v for k, v in m10.items() if k.startswith("Vento 10")][0]["T"]
    T3 = [v for k, v in m10.items() if k.startswith("Vento 3")][0]["T"]
    Tmd = cab.H(CLIMA["t_med"], final=True)                             # maior duração
    Tmin = [v for k, v in m10.items() if k.startswith("Temperatura m")][0]["T"]

    def fase(theta=0.0, vento="10", Lp=VAO["peso_max"], fv=1.15):
        th = math.radians(theta)
        if vento == "10":
            Om = math.pi / 2 - th                                       # 8.5.3.2
            Acx = q0(V10) * Cx_cabo(c["d"]) * GC(hmed_c) * GL(Lm) * c["d"] * Lm * math.sin(Om) ** 2
            Aix, Aiy = 0.5 * Ai10 * math.cos(th), 0.5 * Ai10 * math.sin(th)  # 8.6.4
            Tt = T10
        elif vento == "3":
            Acx = q0(V3) * Cx_cabo(c["d"]) * 0.3 * c["d"] * Lm                # 8.5.5.1
            Aix, Aiy = 0.5 * Ai3, 0.0
            Tt = T3
        else:
            Acx = Aix = Aiy = 0.0
            Tt = Tmd
        Vt = fv * w * Lp + 1.15 * W_ins
        Tr = 1.0 * (Acx + Aix) + 1.0 * 2 * Tt * math.sin(phi / 2)
        Lg = 1.0 * Aiy
        return dict(V=Vt, T=Tr, L=Lg)

    H = {}
    H["H1 Vento 10 min transversal, vertical máx. (12.6.1)"] = fase(0, "10")
    H["H2 Vento 10 min transversal, vertical reduzida (12.6.2)"] = fase(0, "10", VAO["peso_min"], 0.87)
    H["H3 Vento 10 min oblíquo 45°, vertical máx. (12.6.3)"] = fase(45, "10")
    H["H4 Vento 3 s transversal (12.6.5)"] = fase(0, "3")
    # contenção de falha do condutor (12.3.6.4, 12.6.14): 60 % da maior duração
    cf = fase(0, None)
    H["H6 Contenção de falha - condutor (12.6.14)"] = dict(
        V=1.15 * 0.7 * w * VAO["peso_max"] + 1.15 * W_ins, T=cf["T"], L=1.0 * 0.60 * Tmd)
    # construção e manutenção (12.3.5, 12.6.15): fator 1,5
    ang = math.atan(0.33)
    Tc = Tmin
    Vc = Tc * math.sin(ang) + 0.6 * w * VAO["peso_max"]
    # 12.3.5 define apenas a componente vertical; na torre de suspensão com
    # roldana a componente longitudinal líquida é desprezível (ver memorial)
    H["H7 Construção e manutenção (12.6.15)"] = dict(
        V=1.5 * (Vc + W_ins + TORRE["sobrecarga_montagem"]),
        T=1.5 * 2 * Tmd * math.sin(phi / 2), L=0.0)
    # para-raios (por cabo): 12.3.6.4 -> 140 % da maior duração
    pr_out = {}
    for nome, d in prs.items():
        pr = [c for c in PARA_RAIOS if c["nome"] == nome][0]
        hp = h_pr_torre(h_fix)
        Acx = q0(V10) * Cx_cabo(pr["d"]) * GC(hp - 2.0) * GL(Lm) * pr["d"] * Lm
        Tmd_pr = d["H_maior_duracao"]
        pr_out[nome] = dict(V=1.15 * peso(pr) * VAO["peso_max"],
                            T_vento10=Acx + 2 * d["T_vento10"] * math.sin(phi / 2),
                            L_contencao=1.40 * Tmd_pr,
                            V_contencao=1.15 * 0.7 * peso(pr) * VAO["peso_max"])
    # vento sobre a torre (8.8.2), theta = 0
    tor = []
    for z0, z1, ST, X in TRONCOS:
        Cx = 4.1727 * X ** 2 - 6.1681 * X + 4.0088                     # 8.8.2.4
        zc = 0.5 * (z0 + z1)
        At10 = q0(V10) * ST * Cx * GT(zc)
        At3 = q0(V3) * ST * Cx * 1.0                                   # 8.8.1.2
        tor.append(dict(tronco=f"{z0}-{z1} m", Cx=Cx, Gt=GT(zc), A10=At10, A3=At3))
    # verificação mecânica da cadeia (14.2)
    Vs = w * VAO["peso_max"] + W_ins
    sem_vento = Vs
    com_vento = math.hypot(Vs, fase(0, "10", fv=1.0)["T"])
    R["cargas"] = dict(W_ins=W_ins, Si=Si, Ai10=Ai10, Ai3=Ai3, T10=T10, T3=T3,
                       Tmd=Tmd, Tmin=Tmin, fase=H, para_raios=pr_out, torre=tor,
                       cadeia=dict(sem_vento=sem_vento, lim40=0.4 * ISOLADOR["carga_ruptura"],
                                   com_vento=com_vento, lim60=0.6 * ISOLADOR["carga_ruptura"]))


# =========================================================================
def main():
    atm = clima()
    temps = termico()                       # 4 temperaturas de projeto
    Li, S, d = isolamento(atm)              # 1.ª passada (Kalt com altura estimada)
    cab = mecanico(temps)
    prs = para_raios(cab)
    dvs = distancias_verticais(atm)
    distancia_horizontal(atm)
    h_mis = altura_torre(cab, temps, dvs, Li)
    h_fix = h_mis - Li
    # 2.ª passada do isolamento com a altura média real da fase A (Kalt, 8.2.2.1)
    h_bal = h_fix + R["isolamento"]["dz"] - 2.0 / 3.0 * cab.f(CLIMA["t_med"])
    Li, S, d = isolamento(atm, h_bal)
    travessia_rodovia(cab, temps, dvs, h_mis, Li)
    Lf = faixa(cab, S, Li, atm)
    # campos: altura mínima no meio do vão regulador na pior condição (lim. sobrecorrente)
    f_pior = max(cab.f(t) for t in temps.values())
    pr0 = prs[OPGW["nome"]]["cabo"]
    f_pr = pr0.f(CLIMA["t_med"])
    campos(h_fix - f_pior, h_pr_torre(h_fix) - f_pr, S, Lf)
    h_med = h_fix - 2.0 / 3.0 * cab.f(CLIMA["t_med"])
    corona_ri_ra(h_med, S, Lf, atm)
    descargas(h_fix, cab.f(CLIMA["t_med"]), f_pr, S, Li)
    cargas(cab, prs, h_fix, Li)
    estudo_alternativas(temps, dvs, Li)
    meio_vao(cab, S, Li, d)
    dz = R["isolamento"]["dz"]
    R["geometria"] = dict(configuracao="delta", S=S, dz=dz, Li=Li, h_misula=h_mis, h_fix=h_fix,
                          fases={n: (x, h_fix + y) for n, (x, y) in zip("ABC", fases_rel(S, dz))},
                          bracos={"A": h_mis + dz, "B": h_mis + dz / 2, "C": h_mis},
                          h_pr=h_pr_torre(h_fix), pr_x=list(TORRE["pr_x"]),
                          pr_nomes=[c["nome"] for c in PARA_RAIOS],
                          largura_tronco=TORRE["largura_tronco"], h_braco=TORRE["h_braco"])
    with open(os.path.join(HERE, "resultados.json"), "w") as fp:
        json.dump(R, fp, indent=1, ensure_ascii=False, default=float)
    escrever_md()


def escrever_md():
    L = []
    p = L.append
    c = R["clima"]
    p("# Resultados numéricos - LT 230 kV exemplo (gerado por lt230.py)\n")
    p("## Clima e vento\n")
    p(f"δ = {c['delta']:.4f}; H = {c['H']:.2f} g/m³; Hc = {c['Hc']:.4f}; μ = {c['mu']:.4f} kg/m³; "
      f"C1 = {c['C1']:.5f}; C2 = {c['C2']:.5f}; Ktur = {c['Ktur']}\n")
    p("| T (anos) | VR (m/s) | Vp 10 min | Vp 30 s | Vp 3 s |\n|---|---|---|---|---|")
    for T, v in c["ventos"].items():
        p(f"| {T} | {v['VR']:.2f} | {v['Vp10']:.2f} | {v['Vp30']:.2f} | {v['Vp3']:.2f} |")
    p("\n## Seleção do condutor (Inom/Isob do edital)\n")
    p("| Condutor | d (mm) | t tip,n | t lim,n | t tip,s | t lim,s | perdas Joule (kW/km, Inom) | t lim,s ≤ 90 °C |\n|---|---|---|---|---|---|---|---|")
    for r in R["selecao_condutor"]:
        tp = r["temps"]
        p(f"| {r['nome']} | {r['d']*1e3:.2f} | {tp['nominal_tipica']:.1f} | {tp['nominal_limite']:.1f} | {tp['sobrecorrente_tipica']:.1f} | {tp['sobrecorrente_limite']:.1f} | {r['perdas_kW_km']:.1f} | {'sim' if r['ok'] else 'não'} |")
    t = R["termico"]
    p("\n## Temperaturas do condutor (°C) por período climático\n")
    p("| Período | nom. típica (15 %) | nom. limite (1 %) | sobr. típica (5 %) | sobr. limite (1 %) |\n|---|---|---|---|---|")
    for per, v in t["periodos"].items():
        p(f"| {per} | {v['nominal_tipica']:.1f} | {v['nominal_limite']:.1f} | "
          f"{v['sobrecorrente_tipica']:.1f} | {v['sobrecorrente_limite']:.1f} |")
    pj = t["projeto"]
    p(f"| **Projeto (máx.)** | **{pj['nominal_tipica']:.1f}** | **{pj['nominal_limite']:.1f}** | "
      f"**{pj['sobrecorrente_tipica']:.1f}** | **{pj['sobrecorrente_limite']:.1f}** |")
    p("\nCorrentes admissíveis por período (Seção 21), A:\n")
    p("| Período | nominal | sobrecorrente |\n|---|---|---|")
    for per, v in t["correntes_admissiveis"].items():
        p(f"| {per} | {v['nominal']:.0f} | {v['sobrecorrente']:.0f} |")
    p(f"\nResumo da série sintética: {t['meteo_resumo']}\n")
    i = R["isolamento"]
    p("## Isolamento\n")
    p(f"USCD = {i['USCD']} mm/kV; escoamento mínimo = {i['escoamento_min_mm']:.0f} mm; "
      f"n = {i['n_isoladores']} isoladores; Li = {i['Li']:.2f} m; arco ≈ {i['arco']:.2f} m\n")
    p("| Distância | valor (m) |\n|---|---|")
    for k, v in i["dist"].items():
        p(f"| {k} | {v:.3f} |")
    for nm in ("balanco_ff", "balanco_fl"):
        b = i[nm]
        p(f"\n{nm}: T = {b['T']} anos, h = {b['h']:.1f} m, Kalt = {b['Kalt']:.3f}, V30 = {b['V30']:.2f} m/s, q0 = {b['q0']:.1f} Pa, K = {b['K']:.4f}, "
          f"β = {b['beta']:.2f}°, σ = {b['sigma']:.2f}°, βmax = {b['bmax']:.2f}°, βmin = {b['bmin']:.2f}°")
    p("\n| Requisito de afastamento à face do tronco | e (m) |\n|---|---|")
    for k, v in i["e_req"].items():
        p(f"| {k} | {v:.2f} |")
    p(f"\ne adotado = {i['e']:.2f} m; afastamento das fases ao eixo = {i['S']:.2f} m; "
      f"distância vertical entre braços do mesmo lado = {i['dz']:.2f} m (d vertical = {i['d_vert']:.2f} m)")
    for k, v in i["fases_torre"].items():
        p(f"\nFases na torre ({k}): distância = {v['dist']:.2f} m ≥ {v['req']:.2f} m")
    ll = i["linha_viva"]
    p(f"\nLinha viva (IEEE 516, T OSHA): p-t = {ll['pg']:.2f} m; p-p = {ll['pp']:.2f} m; NR-10 Rr/Rc = {ll['nr10']}\n")
    m = R["mecanico_condutor"]
    p("## Cálculo mecânico do condutor (vão regulador 450 m)\n")
    p(f"H/p adotado = {m['Hp_adot']:.0f} m (limite Tabela 16 = {m['Hp_lim']:.0f} m); H_EDS = {m['H_eds']/1e3:.2f} kN; "
      f"w = {m['w']:.2f} N/m; w(10 min) = {m['w10']:.2f} N/m; w(3 s) = {m['w3']:.2f} N/m\n")
    p("| Hipótese | t (°C) | H (kN) | T máx (kN) | %RTS | limite | flecha (m) | ref. |\n|---|---|---|---|---|---|---|---|")
    for k, v in m["casos"].items():
        lim = "-" if v["lim"] is None else f"{v['lim']} %"
        p(f"| {k} | {v['t']:.1f} | {v['H']/1e3:.2f} | {v['T']/1e3:.2f} | {v['pct']:.1f} | {lim} | {v['f']:.2f} | {v['ref']} |")
    p("\n## Para-raios\n")
    for k, v in R["para_raios"].items():
        if isinstance(v, dict):
            p(f"- {k}: H_EDS = {v['H_eds']/1e3:.2f} kN ({v['pct_eds']:.1f} % RTS); flecha final 21 °C = {v['f_final_med']:.2f} m; "
              f"vento 10 min {v['pct_vento10']:.1f} % RTS; t mín {v['pct_tmin']:.1f} % RTS")
    p(f"- flecha final do condutor a 21 °C = {R['para_raios']['f_condutor_final_med']:.2f} m")
    p("\n## Distâncias verticais de segurança (m)\n")
    p("| Obstáculo | kg | PbV | Pe tip | Pe lim | DV tip,n | DV lim,n | DV tip,s | DV lim,s |\n|---|---|---|---|---|---|---|---|---|")
    for d in R["DV"]:
        p(f"| {d['obstaculo']} | {d['kg']} | {d['PbV']:.2f} | {d['Pe_tip']:.2f} | {d['Pe_lim']:.2f} | "
          f"{d['nominal_tipica']:.2f} | {d['nominal_limite']:.2f} | {d['sobrecorrente_tipica']:.2f} | {d['sobrecorrente_limite']:.2f} |")
    p("\n## Distâncias horizontais (m)\n")
    for k, v in R["DH"].items():
        p(f"- {k}: PbH = {v['PbH']:.2f}; Pe = {v['Pe']:.2f}; DH = {v['DH']:.2f}")
    a = R["altura"]
    p("\n## Altura da torre\n")
    p("| Obstáculo | Condição | t (°C) | flecha (m) | DV (m) | DV + f (m) |\n|---|---|---|---|---|---|")
    for r in a["tabela"]:
        p(f"| {r['obst']} | {r['cond']} | {r['t']:.1f} | {r['f']:.2f} | {r['DV']:.2f} | {r['h_cabo']:.2f} |")
    p(f"\nAltura mínima do cabo na torre = {a['h_cabo_min']:.2f} m; altura da mísula adotada = {a['h_misula']:.1f} m; "
      f"vão máximo em terreno plano = {a['vao_max_plano_governante']:.0f} m ({ {k: round(v) for k, v in a['vao_max_plano'].items()} })")
    tr = R["travessia_rodovia"]
    p(f"\nTravessia de rodovia (vão {tr['L']:.0f} m, rodovia a {tr['x']:.0f} m da torre):\n")
    for cc in tr["casos"]:
        p(f"- {cc['cond']} ({cc['t']:.1f} °C): altura do cabo = {cc['folga_vertical']:.2f} m vs DV = {cc['DV']:.2f} m -> {'OK' if cc['ok'] else 'NÃO'}")
    f = R["faixa"]
    p("\n## Faixa de passagem\n")
    p(f"V30(50) = {f['balanco']['V30']:.2f} m/s; βmax = {f['balanco']['bmax']:.2f}°; t = {f['t']} °C; flecha = {f['f']:.2f} m; "
      f"b = {f['b']:.2f}; d = {f['d']:.2f}; D = {f['D']:.2f}; L calc = {f['L_calc']:.2f} m; L adot = {f['L_adot']:.0f} m")
    cp = R["campos"]
    p("\n## Campos a 1,5 m (altura mínima no meio do vão)\n")
    p(f"h = {cp['h_meio']:.2f} m; E máx = {cp['E_max']:.2f} kV/m; B máx = {cp['B_max']:.2f} µT; "
      f"na borda (x = {cp['borda']:.1f} m): E = {cp['E_borda']:.3f} kV/m, B = {cp['B_borda']:.2f} µT; limites {cp['lim']}")
    co = R["corona"]
    p(f"\nCorona: gradientes = {[round(g, 2) for g in co['grad']]} kV/cm; Ev (Peek) = {co['Ev']:.2f} kV/cm; "
      f"razão = {co['razao']:.2f}; RI borda = {co['RI_borda']:.1f} dBµV/m; SNR = {co['SNR']:.1f} dB; RA borda (chuva) = {co['RA_borda_chuva']:.1f} dBA")
    ds = R["descargas"]
    p("\n## Descargas atmosféricas\n")
    p(f"Ng = {ds['Ng']}; NL = {ds['NL']:.1f} /100 km/ano; U50 = {ds['U50']:.0f} kV; Zc = {ds['Zc']:.0f} Ω; "
      f"Ic blindagem = {ds['Ic_blindagem']:.2f} kA; Imax = {ds['Imax_blindagem']}; SFFOR = {ds['SFFOR']:.3f}; "
      f"Zg = {ds['Zg']:.0f} Ω; C = {ds['C']:.3f}; ângulo de blindagem = {ds['ang_blindagem']:.1f}°")
    p("\n| R0 (Ω) | Ic (kA) | BFR (/100 km/ano) |\n|---|---|---|")
    for r0, v in ds["backflash"].items():
        p(f"| {r0:.0f} | {v['Ic']:.0f} | {v['BFR']:.2f} |")
    p(f"\nTotal com R0 = {TORRE['R0']} Ω: {ds['total_R0']:.2f} desligamentos/100 km/ano")
    ex = R["descargas_extra"]
    p(f"\nR0 máximo para 2 desl./100 km/ano: {ex['R0max']}; comprimento de cada um de 4 ramais de contrapeso "
      f"(ρ = {LOCAL['rho_solo']} Ω·m): { {k: round(v) for k, v in ex['contrapeso_l'].items()} } m")
    p("\n## Alternativas H/p x vão\n")
    p("| H/p (m) | vão (m) | %RTS EDS | %RTS vento 10 min | flecha 21 °C final (m) | altura mísula (m) | torres/km | amortecedor |\n|---|---|---|---|---|---|---|---|")
    for r in R["alternativas"]:
        p(f"| {r['Hp']:.0f} | {r['L']:.0f} | {r['pct_eds']:.1f} | {r['pct_v10']:.1f} | {r['f_med']:.2f} | {r['h_misula']:.2f} | {r['torres_km']:.2f} | {'sim' if r['amortecedor'] else 'não'} |")
    mv = R["meio_vao"]
    p("\n## Distância entre fases no meio do vão (9.6.4)\n")
    for k in ("ff", "fl"):
        v = mv[k]
        p(f"- {k}: f = {v['f']:.2f} m; menor distância entre fases (βmáx x βmín) = {v['dist']:.2f} m ≥ {v['req']:.2f} m")
    p(f"- EN 50341-1/TB 348: requerido {mv['EN50341']['req']:.2f} m ≤ menor distância geométrica entre fases = {mv['EN50341']['S']:.2f} m")
    cg = R["cargas"]
    p("\n## Cargas na torre S (por fase, valores de projeto já ponderados, kN)\n")
    p(f"W_ins = {cg['W_ins']:.0f} N; Si = {cg['Si']:.3f} m²; Ai10 = {cg['Ai10']:.0f} N; Ai3 = {cg['Ai3']:.0f} N; "
      f"T10 = {cg['T10']/1e3:.2f} kN; T3 = {cg['T3']/1e3:.2f} kN; T maior duração = {cg['Tmd']/1e3:.2f} kN; T tmin = {cg['Tmin']/1e3:.2f} kN\n")
    p("| Hipótese | V | T | L |\n|---|---|---|---|")
    for k, v in cg["fase"].items():
        p(f"| {k} | {v['V']/1e3:.2f} | {v['T']/1e3:.2f} | {v['L']/1e3:.2f} |")
    p("\nPara-raios (por cabo, kN):\n")
    for k, v in cg["para_raios"].items():
        p(f"- {k}: V = {v['V']/1e3:.2f}; T (vento 10 min) = {v['T_vento10']/1e3:.2f}; L contenção = {v['L_contencao']/1e3:.2f}; V contenção = {v['V_contencao']/1e3:.2f}")
    p("\nVento na torre (θ = 0):\n")
    p("| Tronco | Cx | Gt | A 10 min (kN) | A 3 s (kN) |\n|---|---|---|---|---|")
    for v in cg["torre"]:
        p(f"| {v['tronco']} | {v['Cx']:.2f} | {v['Gt']:.2f} | {v['A10']/1e3:.2f} | {v['A3']/1e3:.2f} |")
    cd = cg["cadeia"]
    p(f"\nCadeia: sem vento {cd['sem_vento']/1e3:.2f} kN ≤ {cd['lim40']/1e3:.0f} kN; com vento {cd['com_vento']/1e3:.2f} kN ≤ {cd['lim60']/1e3:.0f} kN")
    with open(os.path.join(HERE, "resultados.md"), "w") as fp:
        fp.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
