#!/usr/bin/env python3
"""Dados informativos de cabos condutores típicos (Guia de Aplicação da NBR 5422).

Não é um catálogo completo: são alguns cabos usuais de CAA (ACSR), CA (AAC)
e CAL (AAAC 6201), para ilustrar a ordem de grandeza das propriedades e
alimentar os exemplos de flecha e de faixa de passagem do guia.

Fontes (dados de catálogo convertidos para o SI; consultadas em 2026-12-18):
  [SW80100] Southwire, SPEC 80100 - ACSR, ASTM B232.
            https://cabletechsupport.southwire.com/tile/23/spec/80100/?country=US
  [SW80120] Southwire, SPEC 80120 - AAC, ASTM B231.
            https://cabletechsupport.southwire.com/tile/3/spec/80120/?country=US
  [PRYAAAC] Prysmian, TransPowr AAAC Bare Overhead Conductor (US), ASTM B399.
            https://na.prysmian.com/sites/na.prysmian.com/files/media/documents/
            TransPowr%C2%AE%20AAAC%20Bare%20Overhead%20Conductor%20%28US%29.pdf
  [ALF]     alfanar, Overhead Conductors (catálogo): módulo final e coeficiente
            de dilatação por formação (CAA 26/7: 74 200 MPa e 18,9e-6/°C;
            CA/CAL 19 fios: 61 200 MPa; 37 fios: 58 900 MPa; 23,0e-6/°C).
            https://media.alfanar.com/catalogs/cables_wires/Overhead_Conductors.pdf
  [MIST]    Para CAA 45/7, que não consta de [ALF], E e alfa são estimados pela
            regra da mistura, E = (Ea Aa + Es As)/A e
            alfa = (alfa_a Ea Aa + alfa_s Es As)/(Ea Aa + Es As), com
            Ea = 55 GPa, Es = 190 GPa, alfa_a = 23,0e-6 e alfa_s = 11,5e-6/°C.
            Conferência: para o Grosbeak 26/7 a regra dá 73,9 GPa e 18,9e-6/°C,
            contra 74,2 GPa e 18,9e-6/°C de [ALF].

Uso: python3 cabos.py  -> resultados/cabos.csv
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
G = 9.80665

IN2_MM2 = 645.16
IN_MM = 25.4
LBKFT_KGKM = 1.488164     # lb/1000 ft -> kg/km
LB_KN = 4.448222e-3       # lbf -> kN
OHMMI_OHMKM = 1 / 1.609344
OHMKFT_OHMKM = 3.280840

EA, ES, ALA, ALS = 55e3, 190e3, 23.0e-6, 11.5e-6   # MPa, 1/°C  [MIST]


def mistura(a_al, a_st):
    ea, es = EA * a_al, ES * a_st
    return (ea + es) / (a_al + a_st), (ALA * ea + ALS * es) / (ea + es)


def _caa(nome, kcmil, form, al_in2, tot_in2, d_in, w_lb, rbs_lb, r_ohmmi, E=None, alfa=None, fonte_E="[ALF]"):
    a_al, a_tot = al_in2 * IN2_MM2, tot_in2 * IN2_MM2
    if E is None:
        E, alfa = mistura(a_al, a_tot - a_al)
        fonte_E = "[MIST]"
    return dict(material="CAA", nome=nome, kcmil=kcmil, formacao=form,
                A_al_mm2=a_al, A_mm2=a_tot, d_mm=d_in * IN_MM,
                m_kgkm=w_lb * LBKFT_KGKM, RTS_kN=rbs_lb * LB_KN,
                Rcc20_ohmkm=r_ohmmi * OHMMI_OHMKM, E_MPa=E, alfa=alfa,
                fonte="[SW80100]; E, alfa " + fonte_E)


def _al(material, nome, kcmil, form, a_in2, d_in, w_lb, rbs_lb, r_ohmkft, fonte):
    nfios = int(form)
    E = 61200.0 if nfios == 19 else 58900.0
    a = a_in2 * IN2_MM2
    return dict(material=material, nome=nome, kcmil=kcmil, formacao=form,
                A_al_mm2=a, A_mm2=a, d_mm=d_in * IN_MM,
                m_kgkm=w_lb * LBKFT_KGKM, RTS_kN=rbs_lb * LB_KN,
                Rcc20_ohmkm=r_ohmkft * OHMKFT_OHMKM, E_MPa=E, alfa=23.0e-6,
                fonte=fonte + "; E, alfa [ALF]")


CABOS = [
    # CAA (ACSR), ASTM B232 [SW80100]
    _caa("Linnet",   336.4, "26/7", 0.2640, 0.3070, 0.720, 462.2, 14100, 0.2670, 74200.0, 18.9e-6),
    _caa("Grosbeak", 636.0, "26/7", 0.4995, 0.5808, 0.990, 874.2, 25200, 0.1411, 74200.0, 18.9e-6),
    _caa("Drake",    795.0, "26/7", 0.6247, 0.7264, 1.108, 1094.0, 31500, 0.1129, 74200.0, 18.9e-6),
    _caa("Rail",     954.0, "45/7", 0.7492, 0.8010, 1.165, 1074.0, 25900, 0.0953),
    _caa("Bluejay", 1113.0, "45/7", 0.8745, 0.9350, 1.259, 1254.0, 29800, 0.0816),
    # CA (AAC 1350), ASTM B231 [SW80120]
    _al("CA", "Tulip",    336.4, "19", 0.2644, 0.665, 315.0, 6150, 0.0514, "[SW80120]"),
    _al("CA", "Arbutus",  795.0, "37", 0.6245, 1.026, 745.0, 13900, 0.0217, "[SW80120]"),
    # CAL (AAAC 6201), ASTM B399 [PRYAAAC]
    _al("CAL", "Canton",  394.5, "19", 0.3099, 0.720, 366.9, 13300, 0.0509, "[PRYAAAC]"),
    _al("CAL", "Flint",   740.8, "37", 0.5818, 0.990, 691.2, 24400, 0.0272, "[PRYAAAC]"),
    _al("CAL", "Greeley", 927.2, "37", 0.7282, 1.108, 865.1, 30500, 0.0217, "[PRYAAAC]"),
]

for c in CABOS:
    c["p_Nm"] = c["m_kgkm"] * G / 1000.0          # peso linear (N/m)
    c["EA_kN"] = c["E_MPa"] * c["A_mm2"] / 1000.0  # rigidez axial (kN)


def por_nome(nome):
    for c in CABOS:
        if c["nome"].lower() == nome.lower():
            return c
    raise KeyError(nome)


def main():
    out = os.path.join(HERE, "resultados")
    os.makedirs(out, exist_ok=True)
    cols = ["material", "nome", "kcmil", "formacao", "A_al_mm2", "A_mm2", "d_mm",
            "m_kgkm", "p_Nm", "RTS_kN", "Rcc20_ohmkm", "E_MPa", "alfa", "EA_kN", "fonte"]
    with open(os.path.join(out, "cabos.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for c in CABOS:
            row = []
            for k in cols:
                v = c[k]
                if k == "alfa":
                    row.append("%.2e" % v)
                elif isinstance(v, float):
                    row.append("%.4g" % v if k in ("Rcc20_ohmkm",) else "%.1f" % v)
                else:
                    row.append(v)
            w.writerow(row)
    for c in CABOS:
        print("%-4s %-9s %6.1f mm2 %5.2f mm %6.0f kg/km %6.1f kN E=%5.0f MPa a=%.1fe-6"
              % (c["material"], c["nome"], c["A_mm2"], c["d_mm"], c["m_kgkm"],
                 c["RTS_kN"], c["E_MPa"], c["alfa"] * 1e6))


if __name__ == "__main__":
    main()
