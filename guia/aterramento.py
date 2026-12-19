"""Exemplo didático de aterramento de suporte de LT (Guia de Aplicação, cap. 15).

Calcula a resistência de aterramento em baixa frequência de n contrapesos radiais
(fio de aço enterrado) em solo homogêneo, por dois caminhos:

1. Fórmula de Sunde para um fio horizontal enterrado (comprimento L, raio a,
   profundidade h, h << L):  R1 = rho/(pi L) [ln(2L/sqrt(2 a h)) - 1]
   E. D. Sunde, Earth Conduction Effects in Transmission Systems, Dover, 1968.
2. Método do potencial médio (cada fio dividido em segmentos com corrente
   uniforme; potencial de um segmento linear calculado analiticamente;
   imagem no plano do solo; todos os segmentos no mesmo potencial).

Também calcula a elevação de potencial (GPR) para uma corrente injetada no
aterramento e o efeito da ligação pelos cabos para-raios (escada infinita).

Dependências: numpy.  Uso: python3 aterramento.py
Todos os valores de entrada são hipotéticos (exemplo didático).
"""
import math
import numpy as np

RHO = 1000.0     # resistividade do solo, ohm.m
A = 4.5e-3       # raio do contrapeso (fio de aço de 9 mm), m
H = 0.5          # profundidade, m


def sunde(L, rho=RHO, a=A, h=H):
    """Resistência de um fio horizontal enterrado (Sunde)."""
    return rho / (math.pi * L) * (math.log(2 * L / math.sqrt(2 * a * h)) - 1)


def _pot_segmento(p, s0, s1):
    """Potencial em p (por unidade de rho*I/(4 pi l)) de um segmento s0-s1
    com corrente uniforme: ln[(r1 + r2 + l)/(r1 + r2 - l)]."""
    l = np.linalg.norm(s1 - s0)
    r1 = np.linalg.norm(p - s0)
    r2 = np.linalg.norm(p - s1)
    return math.log((r1 + r2 + l) / (r1 + r2 - l)) / l


def radiais(n, L, rho=RHO, a=A, h=H, nseg=20, r0=0.0):
    """Resistência de n contrapesos radiais de comprimento L que partem de um
    círculo de raio r0 (r0 = 0: todos do mesmo ponto), por potencial médio."""
    segs = []
    for k in range(n):
        ang = 2 * math.pi * k / n
        u = np.array([math.cos(ang), math.sin(ang), 0.0])
        o = np.array([r0 * u[0], r0 * u[1], -h])
        for i in range(nseg):
            segs.append((o + u * L * i / nseg, o + u * L * (i + 1) / nseg, u))
    N = len(segs)
    M = np.zeros((N, N))
    for i, (a0, a1, u) in enumerate(segs):
        mid = 0.5 * (a0 + a1)
        # ponto de observação na superfície do fio (deslocado de a na vertical)
        p = mid + np.array([0.0, 0.0, a])
        for j, (b0, b1, _) in enumerate(segs):
            img0 = b0 * np.array([1, 1, -1])
            img1 = b1 * np.array([1, 1, -1])
            M[i, j] = (_pot_segmento(p, b0, b1) + _pot_segmento(p, img0, img1)) * rho / (4 * math.pi)
    I = np.linalg.solve(M, np.ones(N))      # correntes para V = 1 V
    return 1.0 / I.sum()


def escada_infinita(R, Zs):
    """Impedância de entrada de uma escada infinita (vãos de para-raios Zs,
    aterramentos R): Z = Zs/2 + sqrt(Zs R + Zs^2/4)."""
    return Zs / 2 + np.sqrt(Zs * R + Zs ** 2 / 4)


if __name__ == "__main__":
    print("Validação: 1 fio, Sunde x potencial médio")
    for L in (20, 40, 80):
        print(f"  L = {L:3d} m: Sunde = {sunde(L):6.1f} ohm; potencial médio = {radiais(1, L):6.1f} ohm")

    print("\nQuatro contrapesos radiais (ρ = 1000 ohm.m), saindo dos pés de uma torre com base 8 m x 8 m")
    print("  L (m)   R4 (ohm)   R1/4 (ohm)   R4/(R1/4)")
    for L in (20, 30, 40, 60, 80, 100):
        R4 = radiais(4, L, r0=4 * math.sqrt(2))
        R1 = sunde(L)
        print(f"  {L:5d}   {R4:8.1f}   {R1 / 4:10.1f}   {R4 / (R1 / 4):9.2f}")

    # GPR para uma corrente de 1 kA injetada na torre
    L = 60
    R4 = radiais(4, L, r0=4 * math.sqrt(2))
    Ig = 1000.0
    print(f"\nGPR com L = {L} m, R = {R4:.1f} ohm, Ig = {Ig:.0f} A (torre isolada): {R4 * Ig / 1e3:.1f} kV")
    # para-raios: impedância própria por vão (hipotética, ordem de grandeza de um aço 3/8" EHS a 60 Hz)
    vao = 0.45   # km
    for nome, z in (("aço 3/8\" EHS (hipotético 4+j0,8 ohm/km)", 4.0 + 0.8j),
                    ("OPGW (hipotético 0,4+j0,7 ohm/km)", 0.4 + 0.7j)):
        Zs = z * vao
        Zinf = escada_infinita(R4, Zs)
        Zeq = 1 / (1 / R4 + 2 / Zinf)          # torre em paralelo com as duas escadas
        print(f"  com para-raios {nome}: |Z| escada = {abs(Zinf):.2f} ohm; |Zeq| = {abs(Zeq):.2f} ohm; "
              f"GPR = {abs(Zeq) * Ig / 1e3:.2f} kV; corrente no aterramento da torre = {abs(Zeq * Ig / R4):.0f} A")
