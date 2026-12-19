# Resultados numéricos - LT 230 kV exemplo (gerado por lt230.py)

## Clima e vento

δ = 0.9229; H = 22.66 g/m³; Hc = 1.1627; μ = 1.1129 kg/m³; C1 = 1.09145; C2 = 0.53086; Ktur = 1.12

| T (anos) | VR (m/s) | Vp 10 min | Vp 30 s | Vp 3 s |
|---|---|---|---|---|
| 2 | 17.02 | 19.06 | 23.25 | 30.91 |
| 10 | 22.54 | 25.25 | 30.80 | 40.94 |
| 50 | 27.38 | 30.67 | 37.42 | 49.73 |
| 150 | 30.62 | 34.30 | 41.85 | 55.62 |

## Seleção do condutor (Inom/Isob do edital)

| Condutor | d (mm) | t tip,n | t lim,n | t tip,s | t lim,s | perdas Joule (kW/km, Inom) | t lim,s ≤ 90 °C |
|---|---|---|---|---|---|---|---|
| CAA 636 kcmil Grosbeak 26/7 | 25.15 | 73.7 | 99.0 | 119.9 | 133.3 | 213.9 | não |
| CAA 795 kcmil Drake 26/7 | 28.14 | 62.2 | 82.8 | 95.8 | 107.9 | 164.6 | não |
| CAA 954 kcmil Rail 45/7 | 29.59 | 56.1 | 74.1 | 82.9 | 94.0 | 133.9 | não |
| CAA 1113 kcmil Bluejay 45/7 | 31.98 | 51.7 | 67.6 | 73.3 | 83.5 | 113.1 | sim |

## Temperaturas do condutor (°C) por período climático

| Período | nom. típica (15 %) | nom. limite (1 %) | sobr. típica (5 %) | sobr. limite (1 %) |
|---|---|---|---|---|
| verão-dia | 51.7 | 67.6 | 73.3 | 83.5 |
| verão-noite | 43.0 | 53.6 | 64.4 | 70.2 |
| inverno-dia | 46.9 | 63.8 | 68.6 | 79.9 |
| inverno-noite | 38.6 | 49.6 | 60.1 | 66.1 |
| **Projeto (máx.)** | **51.7** | **67.6** | **73.3** | **83.5** |

Correntes admissíveis por período (Seção 21), A:

| Período | nominal | sobrecorrente |
|---|---|---|
| verão-dia | 800 | 1000 |
| verão-noite | 942 | 1093 |
| inverno-dia | 853 | 1039 |
| inverno-noite | 1006 | 1136 |

Resumo da série sintética: {'ta_media': 20.959676265565335, 'ta_p99': 30.845707520623233, 'v_media': 2.3103649773059045, 'v_p10': 0.7403491266326223, 'g_max': 950.384018663439}

## Isolamento

USCD = 34.7 mm/kV; escoamento mínimo = 4848 mm; n = 16 isoladores; Li = 2.94 m; arco ≈ 2.34 m

| Distância | valor (m) |
|---|---|
| ff_pg | 0.458 |
| ff_pp | 0.707 |
| fl_pg | 1.652 |
| fl_pp | 1.983 |
| fr_pg | 2.137 |
| fr_pp | 2.406 |

balanco_ff: T = 10 anos, h = 21.6 m, Kalt = 1.131, V30 = 34.84 m/s, q0 = 675.3 Pa, K = 0.3126, β = 27.76°, σ = 2.24°, βmax = 32.24°, βmin = 23.29°

balanco_fl: T = 2 anos, h = 21.6 m, Kalt = 1.131, V30 = 26.30 m/s, q0 = 384.9 Pa, K = 0.3506, β = 18.60°, σ = 2.14°, βmax = 22.88°, βmin = 14.32°

| Requisito de afastamento à face do tronco | e (m) |
|---|---|
| frequência fundamental (β máx, T=10 anos) | 2.17 |
| frente lenta (β máx, T=2 anos) | 2.94 |
| frente rápida (sem vento) | 2.29 |

e adotado = 3.00 m; afastamento das fases ao eixo = 3.80 m; distância vertical entre braços do mesmo lado = 6.30 m (d vertical = 2.29 m)

Fases na torre (ff): distância = 5.80 m ≥ 0.71 m

Fases na torre (fl): distância = 5.87 m ≥ 1.98 m

Linha viva (IEEE 516, T OSHA): p-t = 2.01 m; p-p = 3.08 m; NR-10 Rr/Rc = (1.8, 3.8)

## Cálculo mecânico do condutor (vão regulador 450 m)

H/p adotado = 1500 m (limite Tabela 16 = 1125 m); H_EDS = 27.48 kN; w = 18.32 N/m; w(10 min) = 43.98 N/m; w(3 s) = 24.66 N/m

| Hipótese | t (°C) | H (kN) | T máx (kN) | %RTS | limite | flecha (m) | ref. |
|---|---|---|---|---|---|---|---|
| Temperatura mínima (0 °C), inicial | 0.0 | 28.20 | 28.50 | 21.2 | 40 % | 16.47 | 11.2.2 |
| EDS: média mín. mês frio, inicial | 10.0 | 27.48 | 27.79 | 20.7 | - | 16.91 | 11.2.3/11.3.1 |
| Vento 10 min T=150 anos, inicial | 15.0 | 58.88 | 59.71 | 44.5 | 70 % | 18.95 | 11.2.4.1 |
| Vento 3 s T=150 anos, inicial | 15.0 | 35.50 | 35.93 | 26.8 | 70 % | 17.62 | 11.2.4.2 |
| Maior duração: temperatura média, final | 21.0 | 25.25 | 25.59 | 19.1 | - | 18.41 | 12.3.6 |
| Condutor nominal tipica (51.7 °C), final | 51.7 | 23.70 | 24.06 | 17.9 | - | 19.61 | 11.2.5 |
| Condutor nominal limite (67.6 °C), final | 67.6 | 23.00 | 23.37 | 17.4 | - | 20.22 | 11.2.5 |
| Condutor sobrecorrente tipica (73.3 °C), final | 73.3 | 22.76 | 23.13 | 17.2 | - | 20.43 | 11.2.5 |
| Condutor sobrecorrente limite (83.5 °C), final | 83.5 | 22.35 | 22.73 | 16.9 | - | 20.81 | 11.2.5 |

## Para-raios

- OPGW 14,0 mm (24 FO): H_EDS = 8.58 kN (10.7 % RTS); flecha final 21 °C = 16.57 m; vento 10 min 37.5 % RTS; t mín 11.0 % RTS
- Aço EHS 3/8": H_EDS = 6.24 kN (9.1 % RTS); flecha final 21 °C = 16.57 m; vento 10 min 30.8 % RTS; t mín 9.3 % RTS
- flecha final do condutor a 21 °C = 18.41 m

## Distâncias verticais de segurança (m)

| Obstáculo | kg | PbV | Pe tip | Pe lim | DV tip,n | DV lim,n | DV tip,s | DV lim,s |
|---|---|---|---|---|---|---|---|---|
| Locais acessíveis apenas a pedestres | 1.47 | 4.20 | 1.56 | 1.42 | 7.12 | 6.22 | 6.36 | 5.62 |
| Locais onde circulam máquinas agrícolas | 1.18 | 4.40 | 2.08 | 1.88 | 7.78 | 6.88 | 7.08 | 6.28 |
| Rodovias, ruas e avenidas | 1.18 | 5.90 | 2.08 | 1.88 | 9.28 | 8.38 | 8.58 | 7.78 |
| Ferrovias não eletrificadas | 1.18 | 6.90 | 2.08 | 1.88 | 10.28 | 9.38 | 9.58 | 8.78 |
| Ferrovias eletrificadas | 1.4 | 10.20 | 1.66 | 1.51 | 13.21 | 12.31 | 12.46 | 11.71 |
| Linha de energia c/ para-raios (sobre o PR) | 1.45 | 0.80 | 1.59 | 1.44 | 3.74 | 2.84 | 2.99 | 2.24 |
| Vegetação de preservação permanente (sobre a copa) | 1.18 | 2.10 | 2.08 | 1.88 | 5.48 | 4.58 | 4.78 | 3.98 |

## Distâncias horizontais (m)

- Edificações: PbH = 4.00; Pe = 1.86; DH = 5.86
- Veículos rodoviários e ferroviários: PbH = 1.10; Pe = 1.86; DH = 2.96
- Vegetação de preservação permanente: PbH = 3.00; Pe = 1.86; DH = 4.86

## Altura da torre

| Obstáculo | Condição | t (°C) | flecha (m) | DV (m) | DV + f (m) |
|---|---|---|---|---|---|
| Locais acessíveis apenas a pedestres | nominal_tipica | 51.7 | 19.61 | 7.12 | 26.73 |
| Locais acessíveis apenas a pedestres | nominal_limite | 67.6 | 20.22 | 6.22 | 26.44 |
| Locais acessíveis apenas a pedestres | sobrecorrente_tipica | 73.3 | 20.43 | 6.36 | 26.79 |
| Locais acessíveis apenas a pedestres | sobrecorrente_limite | 83.5 | 20.81 | 5.62 | 26.42 |
| Locais onde circulam máquinas agrícolas | nominal_tipica | 51.7 | 19.61 | 7.78 | 27.39 |
| Locais onde circulam máquinas agrícolas | nominal_limite | 67.6 | 20.22 | 6.88 | 27.09 |
| Locais onde circulam máquinas agrícolas | sobrecorrente_tipica | 73.3 | 20.43 | 7.08 | 27.51 |
| Locais onde circulam máquinas agrícolas | sobrecorrente_limite | 83.5 | 20.81 | 6.28 | 27.08 |

Altura mínima do cabo na torre = 27.51 m; altura da mísula adotada = 30.5 m; vão máximo em terreno plano = 451 m ({'nominal_tipica': 452, 'nominal_limite': 455, 'sobrecorrente_tipica': 451, 'sobrecorrente_limite': 455})

Travessia de rodovia (vão 380 m, rodovia a 120 m da torre):

- nominal_tipica (51.7 °C): altura do cabo = 15.48 m vs DV = 9.28 m -> OK
- nominal_limite (67.6 °C): altura do cabo = 15.11 m vs DV = 8.38 m -> OK
- sobrecorrente_tipica (73.3 °C): altura do cabo = 14.98 m vs DV = 8.58 m -> OK
- sobrecorrente_limite (83.5 °C): altura do cabo = 14.75 m vs DV = 7.78 m -> OK

## Faixa de passagem

V30(50) = 44.78 m/s; βmax = 44.58°; t = 34.0 °C; flecha = 18.93 m; b = 3.80; d = 15.35; D = 5.86; L calc = 50.02 m; L adot = 52 m

## Campos a 1,5 m (altura mínima no meio do vão)

h = 6.76 m; E máx = 4.40 kV/m; B máx = 26.62 µT; na borda (x = 26.0 m): E = 0.313 kV/m, B = 2.72 µT; limites {'E_ocup': 8.33, 'E_pub': 4.17, 'B_ocup': 1000.0, 'B_pub': 200.0}

Corona: gradientes = [14.55, 13.97, 14.48] kV/cm; Ev (Peek) = 20.03 kV/cm; razão = 0.73; RI borda = 34.2 dBµV/m; SNR = 31.8 dB; RA borda (chuva) = 38.7 dBA

## Descargas atmosféricas

Ng = 6.0; NL = 160.9 /100 km/ano; U50 = 1113 kV; Zc = 427 Ω; Ic blindagem = 5.22 kA; Imax = 7.171813891279721; SFFOR = 0.003; Zg = 352 Ω; C = 0.180; ângulo de blindagem = 7.5°

| R0 (Ω) | Ic (kA) | BFR (/100 km/ano) |
|---|---|---|
| 8 | 170 | 1.14 |
| 10 | 141 | 1.83 |
| 12 | 123 | 2.63 |
| 15 | 104 | 3.99 |
| 20 | 85 | 6.45 |
| 30 | 68 | 11.11 |

Total com R0 = 20.0 Ω: 6.45 desligamentos/100 km/ano

R0 máximo para 2 desl./100 km/ano: 10.414692085991963; comprimento de cada um de 4 ramais de contrapeso (ρ = 1000.0 Ω·m): {10.0: 77, 15.0: 47, 20.0: 34} m

## Alternativas H/p x vão

| H/p (m) | vão (m) | %RTS EDS | %RTS vento 10 min | flecha 21 °C final (m) | altura mísula (m) | torres/km | amortecedor |
|---|---|---|---|---|---|---|---|
| 1100 | 400 | 15.0 | 34.7 | 19.39 | 31.05 | 2.50 | não |
| 1100 | 450 | 15.0 | 34.9 | 24.27 | 35.95 | 2.22 | não |
| 1100 | 500 | 15.0 | 35.0 | 29.73 | 41.43 | 2.00 | não |
| 1300 | 400 | 17.7 | 39.5 | 16.74 | 28.53 | 2.50 | sim |
| 1300 | 450 | 17.7 | 39.9 | 20.87 | 32.73 | 2.22 | sim |
| 1300 | 500 | 17.7 | 40.2 | 25.49 | 37.39 | 2.00 | sim |
| 1500 | 400 | 20.5 | 43.8 | 14.81 | 26.77 | 2.50 | sim |
| 1500 | 450 | 20.5 | 44.5 | 18.41 | 30.44 | 2.22 | sim |
| 1500 | 500 | 20.5 | 44.9 | 22.42 | 34.52 | 2.00 | sim |
| 1700 | 400 | 23.2 | 47.7 | 13.35 | 25.44 | 2.50 | sim |
| 1700 | 450 | 23.2 | 48.6 | 16.54 | 28.73 | 2.22 | sim |
| 1700 | 500 | 23.2 | 49.2 | 20.09 | 32.37 | 2.00 | sim |
| 2000 | 400 | 27.3 | 52.7 | 11.70 | 23.96 | 2.50 | sim |
| 2000 | 450 | 27.3 | 53.9 | 14.44 | 26.83 | 2.22 | sim |
| 2000 | 500 | 27.3 | 54.9 | 17.49 | 29.98 | 2.00 | sim |

## Distância entre fases no meio do vão (9.6.4)

- ff: f = 18.41 m; menor distância entre fases (βmáx x βmín) = 4.92 m ≥ 0.71 m
- fl: f = 18.41 m; menor distância entre fases (βmáx x βmín) = 5.06 m ≥ 1.98 m
- EN 50341-1/TB 348: requerido 3.53 m ≤ menor distância geométrica entre fases = 6.30 m

## Cargas na torre S (por fase, valores de projeto já ponderados, kN)

W_ins = 775 N; Si = 0.596 m²; Ai10 = 1080 N; Ai3 = 2382 N; T10 = 59.71 kN; T3 = 35.93 kN; T maior duração = 25.25 kN; T tmin = 28.50 kN

| Hipótese | V | T | L |
|---|---|---|---|
| H1 Vento 10 min transversal, vertical máx. (12.6.1) | 15.11 | 20.26 | 0.00 |
| H2 Vento 10 min transversal, vertical reduzida (12.6.2) | 4.08 | 20.26 | 0.00 |
| H3 Vento 10 min oblíquo 45°, vertical máx. (12.6.3) | 15.11 | 11.29 | 0.38 |
| H4 Vento 3 s transversal (12.6.5) | 15.11 | 9.88 | 0.00 |
| H6 Contenção de falha - condutor (12.6.14) | 10.84 | 0.88 | 15.15 |
| H7 Construção e manutenção (12.6.15) | 28.69 | 1.32 | 0.00 |

Para-raios (por cabo, kN):

- OPGW 14,0 mm (24 FO): V = 4.19; T (vento 10 min) = 11.86; L contenção = 11.56; V contenção = 2.93
- Aço EHS 3/8": V = 3.09; T (vento 10 min) = 8.09; L contenção = 8.53; V contenção = 2.16

Vento na torre (θ = 0):

| Tronco | Cx | Gt | A 10 min (kN) | A 3 s (kN) |
|---|---|---|---|---|
| 0-10 m | 3.23 | 1.94 | 20.45 | 27.77 |
| 10-20 m | 3.08 | 2.05 | 15.70 | 20.15 |
| 20-28 m | 2.90 | 2.22 | 12.24 | 14.46 |
| 28-36 m | 2.73 | 2.35 | 13.45 | 15.02 |

Cadeia: sem vento 13.14 kN ≤ 48 kN; com vento 24.15 kN ≤ 72 kN
