#!/usr/bin/env python3
"""
Typical minimum air clearances per ABNT NBR 5422:2024 (Section 9, Annex C)
plus live-line working distances (IEEE Std 516 via 29 CFR 1910.269 App. B,
and NR-10 Annex II radii), for Un = 69 ... 765 kV.

Pure Python 3, no third-party packages.  Usage:
    python3 nbr5422_clearances.py              # prints tables, writes CSVs
    python3 nbr5422_clearances.py --alt 1000 --lat -20 --lon -45

Clause numbers below refer to ABNT NBR 5422:2024 unless stated otherwise.
"""
import argparse
import csv
import math
import os

SQ2, SQ3 = math.sqrt(2.0), math.sqrt(3.0)

# --------------------------------------------------------------------------
# System data
#   Un   : nominal voltage (kV)                         -> US in NBR 5422
#   Umax : maximum operating voltage (kV), Brazilian practice (ONS
#          Procedimentos de Rede, Submódulo 2.3); Ftmo = Umax/Un (9.3.2.1)
#   Ufr  : minimum fast-front withstand of the string, U90 (kV), Table 15
#          (765 kV uses the "800" row)
# --------------------------------------------------------------------------
SYSTEMS = [
    # Un,  Umax,  Ufr
    (69,   72.5,   500),
    (138,  145.0,  820),
    (230,  242.0, 1070),
    (345,  362.0, 1605),
    (440,  460.0, 1870),
    (500,  550.0, 2015),
    (765,  800.0, 2950),
]


def fsfl_table14(un):
    """Table 14: minimum slow-front p-g overvoltage factor (2 % value),
    referred to sqrt(2/3)*US.  Ranges read as US<=362; 362<US<=550;
    550<US<=800; US>800 (the printed inequalities are reversed)."""
    if un <= 362:
        return 3.00
    if un <= 550:
        return 2.40
    if un <= 800:
        return 2.00
    return 1.80


# --------------------------------------------------------------------------
# Atmospheric correction (4.5.3, 4.6.3, 4.8)
# --------------------------------------------------------------------------
def delta_mean(alt, lat, lon):
    """4.5.3 mean relative air density."""
    return (0.984 - 0.836e-4 * alt + 0.141e-5 * lat * alt
            - 0.788e-6 * lon * alt)


def h_mean(alt, lat):
    """4.6.3 mean absolute humidity (g/m3)."""
    return 21.559 - 0.00509 * alt - 0.228 * lat - 3.85e-5 * lat * alt


def m2_exponent(d):
    """4.8.4.2 exponent m2 for slow-front impulses, d in m."""
    if d <= 3.5:
        g0 = 1080.0 / (500.0 * d) * math.log(0.46 * d + 1.0)
    else:
        g0 = 3400.0 / (500.0 * d + 4000.0)
    return 1.25 * g0 * (g0 - 0.2)


class Atmosphere:
    def __init__(self, delta=1.0, hc=1.0, wet=True, m1=1.0, m3=1.0):
        self.delta, self.hc, self.wet, self.m1, self.m3 = delta, hc, wet, m1, m3

    @classmethod
    def site(cls, alt, lat, lon, wet=True):
        d = delta_mean(alt, lat, lon)
        h = h_mean(alt, lat)
        hc = 1.0 + 0.012 * (h / d - 11.0)          # 4.8.2.2, AC
        return cls(delta=d, hc=hc, wet=wet)

    def k_ff(self):                                 # 4.8.3.1
        return self.delta ** self.m1

    def k_fl(self, d):                              # 4.8.4.1 / 4.8.4.2
        m2 = m2_exponent(d)
        if self.wet:
            return self.delta ** m2
        return self.delta ** m2 * self.hc ** m2

    def k_fr(self):                                 # 4.8.5.1
        return self.delta ** self.m3


def fixed_point(f, d0=1.0, tol=1e-6, itmax=200):
    """Solve d = f(d) (the atmospheric factor depends on d via m2)."""
    d = d0
    for _ in range(itmax):
        dn = f(d)
        if abs(dn - d) < tol:
            return dn
        d = dn
    raise RuntimeError("fixed point did not converge")


# --------------------------------------------------------------------------
# NBR 5422:2024 Section 9
# --------------------------------------------------------------------------
Z_FF, Z_FL, Z_FR = 0.03, 0.06, 0.03                 # 9.3.2.1, 9.4.1, 9.5.1.3
KZ_FF = 1.0 - 3.0 * Z_FF                            # 0.91
KZ_FL = 1.0 - 1.3 * Z_FL                            # 0.922
KZ_FR = 1.0 - 1.3 * Z_FR                            # 0.961


def kg_ff(kg):                                      # 9.3.2.1
    return 1.35 * kg - 0.35 * kg ** 2


def d_ff_pg(un, ftmo, kg, atm):                     # 9.3.2.1
    x = (un / SQ3 * ftmo) / (750.0 * atm.k_ff() * KZ_FF * kg_ff(kg))
    return 1.642 * (math.exp(x) - 1.0) ** 0.83


def d_ff_pp(un, ftmo, kg_pp, atm):                  # 9.3.3
    x = (un * ftmo) / (750.0 * atm.k_ff() * KZ_FF * kg_ff(kg_pp))
    return 1.642 * (math.exp(x) - 1.0) ** 0.83


def d_fl_pg(un, fsfl, kcs, kg, atm):                # 9.4.1 (d <= 25 m)
    u90 = kcs * SQ2 / SQ3 * un * fsfl
    return fixed_point(lambda d: 2.174 * (math.exp(
        u90 / (1080.0 * atm.k_fl(d) * KZ_FL * kg)) - 1.0))


def d_fl_pp(un, fsfl, kcs, rs, kg_pp, alpha, atm):  # 9.4.2.4
    v = kcs * SQ2 / SQ3 * un * rs * fsfl            # U90 phase-phase (kV)

    def low(d):                                     # 1 < d <= 4 m
        return 2.174 * (math.exp(v / (1080.0 * atm.k_fl(d) * KZ_FL * kg_pp))
                        - 1.0)

    def high(d):                                    # 4 < d < 10 m (EPRI)
        u50 = v / (atm.k_fl(d) * KZ_FL)
        disc = (54.3115 * alpha ** 2 + 212.6589 * alpha - 0.1019 * u50
                + 286.0043)
        if disc < 0:
            raise ValueError("U50 outside EPRI formula range (d >= 10 m)")
        return 15.3726 + 7.0846 * alpha - math.sqrt(disc)

    d = fixed_point(low)
    branch = "C"                                    # CRIEPI / 2.174 form
    if d > 4.0:
        d = fixed_point(high, d0=5.0)
        branch = "E"                                # EPRI form
    return d, branch


def d_fr_pg(ufr, kg, atm):                          # 9.5.1.1 - 9.5.1.5
    kp = 0.74 + 0.26 * kg
    kn = 1.5 - 0.5 * kg if kg <= 1.44 else 0.78
    dpos = ufr / (530.0 * atm.k_fr() * KZ_FR * kp)
    dneg = ufr / (700.0 * atm.k_fr() * KZ_FR * kn)
    return max(dpos, dneg), dpos, dneg


def d_fr_pp(ufr, kg_pp, atm):                       # 9.5.2
    kp = 0.74 + 0.26 * kg_pp
    return 1.2 * ufr / (530.0 * atm.k_fr() * KZ_FR * kp)


# --------------------------------------------------------------------------
# Live-line work (NBR 5422 7.5 -> IEC 61472 / IEEE Std 516)
#   IEEE 516 equation as codified in 29 CFR 1910.269 Appendix B:
#   MAD = 0.3048 (C + a) V_LG T A + M     (72.6 kV < Um <= 800 kV)
# --------------------------------------------------------------------------
def osha_default_T(umax):
    """29 CFR 1910.269 Table V-8 (assumed max transient overvoltage, p.u.)."""
    if umax <= 420.0:
        return 3.5
    if umax <= 550.0:
        return 3.0
    return 2.5


def sat_a_pg(vpk):
    if vpk <= 635.0:
        return 0.0
    if vpk <= 915.0:
        return (vpk - 635.0) / 140000.0
    if vpk <= 1050.0:
        return (vpk - 645.0) / 135000.0
    return (vpk - 675.0) / 125000.0


def sat_a_pp(vpk):
    if vpk <= 630.0:
        return 0.0
    if vpk <= 848.0:
        return (vpk - 630.0) / 155000.0
    if vpk <= 1131.0:
        return (vpk - 633.6) / 152207.0
    if vpk <= 1485.0:
        return (vpk - 628.0) / 153846.0
    return (vpk - 350.5) / 203666.0


ALT_A = [(900, 1.00), (1200, 1.02), (1500, 1.05), (1800, 1.08),
         (2100, 1.11), (2400, 1.14), (2700, 1.17), (3000, 1.20),
         (3600, 1.25), (4200, 1.30), (4800, 1.35), (5400, 1.39),
         (6000, 1.44)]                              # Table V-4


def alt_factor(alt):
    for hmax, a in ALT_A:
        if alt <= hmax:
            return a
    return ALT_A[-1][1]


def mad_ieee516(umax, T, alt=0.0, C=0.011, Cpp=0.01, M=0.31):
    """C = 0.011 p-g (tool or object in gap); Cpp = 0.01 p-p (air only),
    as used in the OSHA MAD tables."""
    vlg = umax / SQ3
    A = alt_factor(alt)
    a_pg = sat_a_pg(T * vlg * SQ2)
    Tpp = 1.35 * T + 0.45
    a_pp = sat_a_pp(Tpp * vlg * SQ2)
    pg = 0.3048 * (C + a_pg) * vlg * T * A + M
    pp = 0.3048 * (Cpp + a_pp) * vlg * Tpp * A + M
    return pg, pp


NR10 = [  # NR-10 Annex II: (lower kV incl., upper kV excl., Rr, Rc) in m
    (60, 70, 0.90, 1.90), (70, 110, 1.00, 2.00), (110, 132, 1.10, 3.10),
    (132, 150, 1.20, 3.20), (150, 220, 1.60, 3.60), (220, 275, 1.80, 3.80),
    (275, 380, 2.50, 4.50), (380, 480, 3.20, 5.20), (480, 700, 5.20, 7.20)]


def nr10(un):
    for lo, hi, rr, rc in NR10:
        if lo <= un < hi:
            return rr, rc
    return None, None


# --------------------------------------------------------------------------
def compute(args, atm):
    rows = []
    for un, umax, ufr in SYSTEMS:
        ftmo = umax / un
        fs = fsfl_table14(un)
        r = dict(Un=un, Umax=umax, Ftmo=ftmo, Fsfl=fs, Ufr=ufr)
        r["ff_pg"] = d_ff_pg(un, ftmo, args.kg, atm)
        r["ff_pp"] = d_ff_pp(un, ftmo, args.kg_pp, atm)
        r["fl_pg"] = d_fl_pg(un, fs, args.kcs, args.kg, atm)
        r["fl_pp"], r["fl_pp_branch"] = d_fl_pp(un, fs, args.kcs, args.rs,
                                                args.kg_pp, args.alpha, atm)
        r["fr_pg"], r["fr_pg_pos"], r["fr_pg_neg"] = d_fr_pg(ufr, args.kg, atm)
        r["fr_pp"] = d_fr_pp(ufr, args.kg_pp, atm)
        # live line: (a) OSHA default T; (b) T from NBR Table 14 on Umax basis
        r["T_osha"] = osha_default_T(umax)
        r["ll_pg_osha"], r["ll_pp_osha"] = mad_ieee516(umax, r["T_osha"],
                                                       args.alt)
        r["T_nbr"] = fs / ftmo
        r["ll_pg_nbr"], r["ll_pp_nbr"] = mad_ieee516(umax, r["T_nbr"],
                                                     args.alt)
        r["nr10_Rr"], r["nr10_Rc"] = nr10(un)
        rows.append(r)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--kg", type=float, default=1.25,
                   help="p-g slow-front gap factor (Table C.1; 1.25 window)")
    p.add_argument("--kg-pp", type=float, default=1.52,
                   help="p-p gap factor (Table C.3; 1.52 cond-cond, a=0.33)")
    p.add_argument("--alpha", type=float, default=0.33,
                   help="p-p slow-front alpha (9.4.2.3 NOTE)")
    p.add_argument("--kcs", type=float, default=1.20,
                   help="statistical coordination factor (Fig. C.1)")
    p.add_argument("--rs", type=float, default=1.4,
                   help="p-p / p-g slow-front ratio (9.4.2.4)")
    p.add_argument("--alt", type=float, default=None,
                   help="altitude (m); omit for standard atmosphere")
    p.add_argument("--lat", type=float, default=-20.0)
    p.add_argument("--lon", type=float, default=-45.0)
    p.add_argument("--dry", action="store_true",
                   help="slow-front with humidity correction (default: rain)")
    p.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    args = p.parse_args()

    if args.alt is None:
        atm = Atmosphere(delta=1.0, hc=1.0)
        args.alt = 0.0
        tag = "std"
    else:
        atm = Atmosphere.site(args.alt, args.lat, args.lon, wet=not args.dry)
        tag = "alt%d" % round(args.alt)

    rows = compute(args, atm)

    print("Atmosphere: delta = %.4f, Hc = %.4f, %s; altitude %.0f m"
          % (atm.delta, atm.hc, "rain" if atm.wet else "dry", args.alt))
    print("kg = %.2f, kg_pp = %.2f, alpha = %.2f, Kcs = %.2f, rs = %.2f\n"
          % (args.kg, args.kg_pp, args.alpha, args.kcs, args.rs))
    hdr = ("Un  Umax  Fsfl  Ufr |  PF pg  PF pp |  SF pg  SF pp |"
           "  FF pg  FF pp | LL pg  LL pp (OSHA T) | LL pg  LL pp (NBR T) |"
           " NR10 Rr  Rc")
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print("%3d %5.1f %5.2f %4d | %6.2f %6.2f | %6.2f %5.2f%s |"
              " %6.2f %6.2f | %5.2f %6.2f (T=%.1f)  | %5.2f %6.2f (T=%.2f) |"
              " %s"
              % (r["Un"], r["Umax"], r["Fsfl"], r["Ufr"],
                 r["ff_pg"], r["ff_pp"], r["fl_pg"], r["fl_pp"],
                 r["fl_pp_branch"], r["fr_pg"], r["fr_pp"],
                 r["ll_pg_osha"], r["ll_pp_osha"], r["T_osha"],
                 r["ll_pg_nbr"], r["ll_pp_nbr"], r["T_nbr"],
                 "%.2f  %.2f" % (r["nr10_Rr"], r["nr10_Rc"])
                 if r["nr10_Rr"] else "  n/a"))

    keys = ["Un", "Umax", "Ftmo", "Fsfl", "Ufr", "ff_pg", "ff_pp", "fl_pg",
            "fl_pp", "fl_pp_branch", "fr_pg", "fr_pg_pos", "fr_pg_neg",
            "fr_pp", "T_osha", "ll_pg_osha",
            "ll_pp_osha", "T_nbr", "ll_pg_nbr", "ll_pp_nbr", "nr10_Rr",
            "nr10_Rc"]
    fn = os.path.join(args.out, "clearances_%s.csv" % tag)
    with open(fn, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(keys)
        for r in rows:
            w.writerow([("%.3f" % r[k]) if isinstance(r[k], float) else
                        ("" if r[k] is None else r[k]) for k in keys])
    print("\nwritten:", fn)


if __name__ == "__main__":
    main()
