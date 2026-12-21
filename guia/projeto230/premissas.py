"""
Premissas do projeto exemplo LT 230 kV (hipotético, didático).

Todos os dados abaixo são HIPOTÉTICOS. Os dados de cabos e isoladores são
valores típicos de catálogo e devem ser confirmados com o fabricante num
projeto real. Referências de cláusulas: ABNT NBR 5422:2024 (salvo indicação).
"""
import math

# ---------------------------------------------------------------- sistema
SISTEMA = dict(
    nome="LT 230 kV SE Alfa - SE Beta C1 (hipotética)",
    Un=230.0,            # kV, tensão nominal
    Umax=242.0,          # kV, tensão máxima operativa (Rede Básica, ONS)
    f=60.0,              # Hz
    comprimento_km=120.0,
    Inom=800.0,          # A, corrente de longa duração (regime nominal) - premissa de edital
    Isob=1000.0,         # A, corrente de curta duração (regime de sobrecorrente)
    Fsfl=3.0,            # p.u., Tabela 14 (Us <= 362 kV), na ausência de estudo de manobra
    Ufr=1070.0,          # kV, Tabela 15 (230 kV)
)

# ---------------------------------------------------------------- local
LOCAL = dict(
    regiao="Sudeste",    # Tabela 8 -> Ktur = 1,12
    alt=800.0,           # m, altitude média da rota
    lat=-20.0, lon=-45.0,
    terreno="B",         # categoria de rugosidade (Tabela 1)
    Ng=6.0,              # descargas/km2/ano (ordem de grandeza p/ MG, ELAT/INPE; ABNT NBR 5419-2)
    rho_solo=1000.0,     # ohm.m, resistividade típica
    poluicao="c",        # classe SPS IEC TS 60815-1 (média)
)

# ---------------------------------------------------------------- clima (premissas)
CLIMA = dict(
    t_min=0.0,            # °C, temperatura mínima (11.2.2)
    t_med_min_frio=10.0,  # °C, média das mínimas diárias do mês mais frio (11.2.3, EDS)
    t_med_min=15.0,       # °C, média das mínimas diárias (11.2.4, 4.7)
    t_med=21.0,           # °C, temperatura média (EDS final / maior duração)
    t_max_med=34.0,       # °C, média das máximas anuais (7.3.1.1, 17.2.2.2)
    # série de máximos anuais do vento, 10 min, 10 m, cat. B (4.9.3), n anos
    vento_n=25, vento_media=17.5, vento_desvio=3.2,   # m/s
)

# ---------------------------------------------------------------- confiabilidade
# NBR 5422:2024 delega o período de retorno das cargas de vento ao projetista/
# proprietário (12.3.3.2). Adota-se T = 150 anos (IEC 60826 nível 2), prática de
# editais ANEEL para 230 kV.
T_ESTRUTURAL = 150

# ---------------------------------------------------------------- cabos
# Condutor escolhido na triagem (lt230.selecao_condutor):
# CAA 1113 kcmil "Bluejay" 45/7 (ABNT NBR 7270 / ASTM B232) - catálogo típico
CONDUTOR = dict(
    nome="CAA 1113 kcmil Bluejay 45/7",
    d=31.98e-3,           # m
    A=603.0e-6,           # m2 (área total)
    m=1.868,              # kg/m
    RTS=134.3e3,          # N, carga de ruptura nominal
    E=61.0e9,             # Pa, módulo final
    alpha=20.9e-6,        # 1/°C
    R20=0.0512e-3,        # ohm/m CC a 20 °C
    aR=0.00403,           # 1/°C
    kskin=1.02,           # fator CA/CC
    abs_solar=0.9,        # fim de vida (6.3.1)
    emiss=0.8,            # fim de vida (6.3.1)
    dT_fluencia=25.0,     # °C, temperatura equivalente de fluência de 10 anos (CIGRE TB 324)
    Hp_eds=1500.0,        # m, parâmetro H/p adotado na média das mín. do mês mais frio
                          # (com amortecedores Stockbridge -> 11.3.2 exige estudo específico)
    Hp_tab16=1125.0,      # m, limite da Tabela 16 (cat. B) sem proteção
)

# Candidatos para a seleção do condutor (catálogo típico CAA, ABNT NBR 7270 / ASTM B232)
CANDIDATOS = [
    dict(nome="CAA 636 kcmil Grosbeak 26/7", d=25.15e-3, A=374.8e-6, m=1.302, RTS=112.0e3, R20=0.0898e-3),
    dict(nome="CAA 795 kcmil Drake 26/7", d=28.14e-3, A=468.5e-6, m=1.628, RTS=140.0e3, R20=0.0718e-3),
    dict(nome="CAA 954 kcmil Rail 45/7", d=29.59e-3, A=516.8e-6, m=1.600, RTS=115.2e3, R20=0.0597e-3),
    dict(nome="CAA 1113 kcmil Bluejay 45/7", d=31.98e-3, A=603.0e-6, m=1.868, RTS=134.3e3, R20=0.0512e-3),
]

# Para-raios: um único OPGW no topo da torre (x = TORRE["pr_x"]). O EHS fica
# definido para estudos de alternativa com dois cabos.
OPGW = dict(nome="OPGW 14,0 mm (24 FO)", d=14.0e-3, m=0.55, RTS=80.0e3,
            E=120e9, alpha=14.0e-6, A=88e-6, dT_fluencia=10.0)
EHS = dict(nome='Aço EHS 3/8"', d=9.52e-3, m=0.406, RTS=68.5e3,
           E=180e9, alpha=11.5e-6, A=51.1e-6, dT_fluencia=5.0)

G = 9.80665

# ---------------------------------------------------------------- isoladores
ISOLADOR = dict(nome="Vidro U120B (IEC 60305)", passo=0.146, D=0.255,
                escoamento=0.320, carga_ruptura=120e3, massa=4.0)
USCD_classe = {"a": 22.0, "b": 27.8, "c": 34.7, "d": 43.3, "e": 53.7}  # mm/kV, IEC TS 60815-1/-2
FERRAGENS_L = 0.60     # m, comprimento de ferragens da cadeia de suspensão
FERRAGENS_M = 15.0     # kg

# ---------------------------------------------------------------- vãos
VAO = dict(
    regulador=450.0,      # m, vão básico (regulador)
    medio=450.0,          # m, vão de vento de projeto da torre S
    peso_max=675.0,       # m, vão gravante máximo (1,5 x vão médio)
    peso_min=200.0,       # m, vão gravante mínimo (carga vertical reduzida)
    Lp_sobre_Lm_balanco=0.70,   # razão vão gravante/vão de vento p/ balanço (8.9.1)
    deflexao=2.0,         # graus, ângulo máximo da torre de suspensão S
)

# Torre de suspensão "S": autoportante, circuito simples em DELTA (triangular
# assimétrico): duas fases de um lado do tronco (A em cima, C embaixo) e uma do
# outro (B, em altura intermediária). Cadeias em I na ponta de cada braço.
TORRE = dict(
    configuracao="delta",
    largura_tronco=1.60,     # m, largura do tronco na altura dos braços (face a face)
    h_braco=1.00,            # m, altura do braço (banzo inferior ao superior)
    folga_ferragem=0.15,     # m, raio das ferragens/anel em relação ao eixo do condutor
    h_pr_acima=5.0,          # m, altura dos para-raios acima do braço superior
    pr_x=(0.0,),             # m, posição horizontal de cada para-raios (um só, sobre o eixo)
    R0=20.0,                 # ohm, resistência de aterramento de baixa frequência (alvo)
    sobrecarga_montagem=2.0e3,   # N (12.3.5 d)
)
# Troncos para vento na torre (8.8.2): (z_base, z_topo, ST [m2] por face, X índice de área exposta)
TRONCOS = [(0, 10, 5.0, 0.14), (10, 20, 3.8, 0.17), (20, 28, 2.9, 0.21), (28, 36, 3.2, 0.25)]

# cabos para-raios instalados, na ordem de TORRE["pr_x"]
PARA_RAIOS = [OPGW]
