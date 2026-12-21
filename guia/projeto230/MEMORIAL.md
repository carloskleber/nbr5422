# Projeto exemplo: LT 230 kV SE Alfa – SE Beta C1 pela ABNT NBR 5422:2024

**Natureza:** exemplo didático e **hipotético**. Traçado, clima, série meteorológica, correntes de edital e dados de catálogo são inventados ou típicos. Nada aqui substitui um projeto executivo.
**Reprodução:** `python3 lt230.py` (Python 3 + numpy, cerca de 30 s). Grava [resultados.md](resultados.md) e [resultados.json](resultados.json). Premissas em [premissas.py](premissas.py). As distâncias da Seção 9 vêm do script [../clearances/nbr5422_clearances.py](../clearances/nbr5422_clearances.py), com as mesmas premissas do estudo de distâncias típicas.
**Convenção:** "NBR 5422" significa ABNT NBR 5422:2024 com a Emenda 1:2024. Os números entre colchetes remetem à Seção 18 (Referências).

---

## 1. Resumo do resultado

| Item | Valor adotado | Onde se decide |
|---|---|---|
| Tensão nominal / máxima operativa | 230 kV / 242 kV, 60 Hz, circuito simples, 120 km | Edital ANEEL e ONS [30][31] |
| Correntes do edital (premissa) | 800 A em regime nominal, 1 000 A em sobrecorrente | Edital; NBR 5422 Seção 5 |
| Condutor | 1 × CAA 1113 kcmil Bluejay 45/7 por fase | §5 |
| Temperaturas de projeto (típ./lim.) | nominal 51,7 / 67,6 °C; sobrecorrente 73,3 / 83,5 °C | §5 (Seção 6) |
| Para-raios | 1 OPGW 14 mm, num mastro sobre o eixo da torre | §7, §11 |
| Isolamento | cadeia I com 16 discos de vidro U120B, Li = 2,94 m | §6 (9.3.1) |
| Cabeça da torre S | delta (A e C de um lado do tronco, B do outro a meia altura); fases a 3,80 m do eixo, e = 3,00 m, Δz entre braços de A e C = 6,30 m | §6 (8.9, 9.6) |
| Tração de governo | H/p = 1 500 m a 10 °C, condição inicial (20,5 % da carga de ruptura), com amortecedores | §7 (11.2, 11.3) |
| Vão regulador / altura da mísula | 450 m / 30,5 m na fase C, a mais baixa (cabos a 27,56, 30,71 e 33,86 m; para-raios a 41,8 m) | §8 (Seção 7) |
| Faixa de passagem | 52 m (calculado 50,0 m) | §9 (Seção 17) |
| Campos a 1,5 m | E máx. 4,38 kV/m, B máx. 26,6 µT; na borda 0,33 kV/m e 2,7 µT | §10 (Seção 10) |
| Descargas atmosféricas | R0 ≤ 8 Ω por torre, total ≈ 1,6 desligamento/100 km/ano (1,48 retorno + 0,12 falha de blindagem) | §11 |
| Período de retorno estrutural | T = 150 anos (IEC 60826 nível 2) | §4, §12 |

---

## 2. O empreendimento e o arcabouço normativo

### 2.1 Premissas do empreendimento

- **Instalação de Rede Básica**, licitada pela ANEEL. O vencedor recebe um edital com **Anexo Técnico**, que traz os requisitos específicos da LT: correntes de longa e curta duração, desempenho a descargas, limites de RI, RA e campos, e a obrigação de seguir a NBR 5422 e os Procedimentos de Rede.
- **Procedimentos de Rede do ONS** [31]. O Módulo 2 traz os critérios e requisitos mínimos de instalações de transmissão. Daqui vêm a tensão máxima operativa de 242 kV, a obrigação de estudos de transitórios eletromagnéticos e os requisitos de desempenho. **Atenção:** a numeração dos submódulos mudou na revisão de 2020/2021. Confira o submódulo de requisitos de linhas de transmissão na versão vigente no site do ONS.
- Traçado hipotético de 120 km em Minas Gerais: altitude média de 800 m, lat. −20°, lon. −45°, terreno categoria B (descampado com poucos obstáculos), região Sudeste.
- Valores usuais em Anexos Técnicos, adotados aqui como **alvos de projeto** (confirmar no edital real): até 2 desligamentos/100 km/ano por descargas; relação sinal/ruído de RI ≥ 24 dB na borda da faixa; ruído audível ≤ 58 dB(A) na borda da faixa sob chuva fina; sem corona visível em tempo bom (este último é também exigência da NBR 5422 10.5).

### 2.2 O que a NBR 5422:2024 mudou em relação à edição de 1985 (e por que isso guia o roteiro)

1. **Temperatura do condutor por método estatístico** (Seções 5, 6 e 21). O cabo deixa de ter "uma temperatura de projeto". Passa a ter quatro: típica e limite, em regime nominal e em sobrecorrente. Cada uma está associada a um risco térmico (Tabela 4) e a uma distância de segurança diferente. A base é uma série meteorológica horária de pelo menos 10 anos (6.4.3).
2. **Distâncias de segurança com parcela elétrica probabilística** (7.2). A distância vertical é PbV + Ps + Pe, e Pe vem da suportabilidade a manobra (9.4.1) com fator de espaçamento kg e fator estatístico Kcs (Tabelas 5 e 6). A fórmula empírica de 1985, D = a + 0,01(Du/√3 − 50), deixa de existir.
3. **Vento à moda IEC 60826, ajustado ao Brasil**: fator de turbulência Ktur (Tabela 8), vento de 3 s para microexplosões (8.2.3) e ângulo de balanço estatístico (8.9).
4. **Coordenação de isolamento explícita** (Seção 9, Anexo C), com correção atmosférica (4.8).
5. **Hipóteses de carregamento e coeficientes de ponderação** em estado-limite (Seção 12, Tabela 17).
6. **Faixa de passagem com zoneamento de uso** (Seções 17 e 18) e capítulos de vegetação, travessias e meio ambiente.

### 2.3 Fluxo de projeto adotado

```
 Dados de clima (Sec. 4, Anexo A) ──┬─> vento VR(T) ──> Vp 10 min, 30 s, 3 s (Sec. 8)
                                    └─> série horária ──> temperaturas do condutor (Sec. 5, 6)
 Correntes do edital ───────────────────────────────────┘          │
                                                                   v
 Seleção do condutor (térmico + corona) ──> cálculo mecânico (Sec. 11) ──> flechas
 Isolamento (Sec. 9) + balanço (8.9) ──> cabeça da torre                    │
 Distâncias de segurança (Sec. 7) ─────────────────────────────> altura da torre e vão
 Faixa (Sec. 17) <── balanço T=50 anos + DH (7.3)  ;  campos, corona, RI, RA (Sec. 10)
 Descargas / aterramento (Sec. 15 + edital)  ;  cargas na torre (Sec. 12) ──> fundações (Sec. 13)
```

---

## 3. Dados atmosféricos (Seção 4)

Sem medições locais, usam-se as regressões da norma (4.2.2):

| Grandeza | Expressão | Valor |
|---|---|---|
| Densidade relativa média δ | 4.5.3 | 0,9229 |
| Umidade absoluta média H | 4.6.3 | 22,66 g/m³ |
| Fator de umidade Hc | 4.8.2.2 | 1,163 |
| Massa específica do ar µ (média das mínimas, 15 °C) | 4.7 | 1,113 kg/m³ |

Temperaturas do ar (premissas): mínima 0 °C; média das mínimas diárias do mês mais frio 10 °C; média das mínimas 15 °C; média 21 °C; média das máximas anuais 34 °C.

**Decisão.** Para as distâncias de manobra usa-se a condição **sob chuva**, com fator kafl = δ^m2 (4.8.4). É a mesma escolha do estudo `clearances/`. A correção de umidade em tempo seco daria Hc > 1 e distâncias menores, ou seja, a chuva é a condição mais severa aqui.

---

## 4. Vento (4.9, 8.2 e Anexo A)

**Série de máximos anuais** (hipotética, 10 min, 10 m, categoria B): n = 25 anos, média 17,5 m/s, desvio-padrão 3,2 m/s. Os parâmetros de Gumbel pelo método de A.2.2 são C1 = 1,09145 e C2 = 0,53086, que conferem com a Tabela A.1 para n = 25.

| T (anos) | VR (m/s) | Vp 10 min = Ktur·VR | Vp 30 s = 1,22·Vp | Vp 3 s = 1,15·1,41·Vp | Uso |
|---|---|---|---|---|---|
| 2 | 17,02 | 19,06 | 23,25 | 30,91 | balanço para frente lenta (9.6.2.1 b) |
| 10 | 22,54 | 25,25 | 30,80 | 40,94 | balanço para frequência fundamental (9.6.2.1 a) |
| 50 | 27,38 | 30,67 | 37,42 | 49,73 | distâncias com balanço (7.1.8.2), DH (7.3.1.1), faixa (17.2.2.2) |
| 150 | 30,62 | 34,30 | 41,85 | 55,62 | cargas estruturais e trações máximas |

Ktur = 1,12 (Sudeste, Tabela 8); Kint(30 s) = 1,22 (Tabela 9); Kint(3 s) = 1,41 (Tabela 2).

**Decisão: período de retorno estrutural T = 150 anos.** A NBR 5422 não fixa T para as cargas de vento: 12.3.3.2 diz apenas que a confiabilidade "é considerada na escolha do período de retorno". A IEC 60826 [5] propõe os níveis 1, 2 e 3, com T = 50, 150 e 500 anos (Tabela 1 da IEC). Adotou-se o nível 2, comum em editais de 230 kV da Rede Básica. Um exemplo é o Anexo 6.B das LTs 230 kV Itá–Pinhalzinho 2 e Itá–Xanxerê (Leilão ANEEL 004/2018, Lote 5), que usa T = 150 anos [32]. Para 500 kV há editais com T = 250 anos [33].

**Decisão: considerar o vento de 3 s.** 8.2.3.3 deixa a hipótese a critério do proprietário. Ela foi mantida porque microexplosões respondem por cerca de 80 % das quedas de torres (8.2.3.1). Usou-se o valor mínimo GL3s = 0,3 (8.5.4.2).

---

## 5. Seleção do condutor e temperaturas de projeto (Seções 5, 6 e 21)

### 5.1 Método

1. **Série meteorológica horária de 10 anos** (6.4.3): temperatura, vento a 10 m (4.9.2.2), direção relativa ao eixo da LT e radiação global. Aqui a série é **sintética**, gerada com semente fixa: ciclos sazonal e diário, AR(1) na temperatura, vento Weibull com k = 1,9 e radiação de céu claro vezes índice de nebulosidade diário. Média da temperatura 21,0 °C, vento médio 2,3 m/s, 10 % das horas com vento abaixo de 0,74 m/s. Num projeto real a série vem de estação do INMET ou de reanálise (ERA5, por exemplo) validada.
2. **Modelo térmico em regime permanente** (6.2.1 remete à "legislação vigente" [1], a REN ANEEL 906/2020). Implementou-se o balanço da CIGRE TB 601 [10]: P_J + P_S = P_C + P_R, com convecção forçada de Morgan corrigida pelo ângulo de ataque, convecção natural, radiação e absortividade e emissividade de fim de vida, α = 0,9 e ε = 0,8 (6.3.1). A equação é resolvida por bissecção, vetorizada para as 87 600 horas.
3. **Quatro períodos climáticos** (6.2.2): verão (outubro a março) e inverno, cada um dividido em dia (6 h às 18 h) e noite. A partição formal é a da REN 906/2020; esta é uma premissa do exemplo.
4. **Temperaturas pelos riscos da Tabela 4**: percentis 85 % (nominal, típica), 99 % (nominal, limite), 95 % (sobrecorrente, típica) e 99 % (sobrecorrente, limite). Para cada uma vale o **maior valor entre os períodos** (6.3.4).

### 5.2 Triagem de condutores (Inom = 800 A, Isob = 1 000 A)

| Condutor | d (mm) | t típ.,n | t lim.,n | t típ.,s | t lim.,s | Perdas Joule a Inom (kW/km) | t lim.,s ≤ 90 °C? |
|---|---|---|---|---|---|---|---|
| CAA 636 Grosbeak | 25,15 | 73,7 | 99,0 | 119,9 | 133,3 | 213,9 | não |
| CAA 795 Drake | 28,14 | 62,2 | 82,8 | 95,8 | 107,9 | 164,6 | não |
| CAA 954 Rail | 29,59 | 56,1 | 74,1 | 82,9 | 94,0 | 133,9 | não |
| **CAA 1113 Bluejay** | **31,98** | **51,7** | **67,6** | **73,3** | **83,5** | **113,1** | **sim** |

**Decisão: Bluejay.** O critério eliminatório foi 11.2.8: acima de 90 °C a NBR 5422 exige estudo específico do comportamento mecânico do cabo e das conexões. O Rail ficou 4 °C acima. Um condutor termorresistente (CAL, CAA/RA) também resolveria. O Bluejay tem a vantagem adicional de reduzir as perdas, o que conta no custo de ciclo de vida. Num projeto real esta triagem também incluiria o custo das perdas, a alternativa de feixe duplo e o gradiente superficial (§10).

### 5.3 Temperaturas do Bluejay por período

| Período | nom. típica (15 %) | nom. limite (1 %) | sobr. típica (5 %) | sobr. limite (1 %) |
|---|---|---|---|---|
| verão-dia | **51,7** | **67,6** | **73,3** | **83,5** |
| verão-noite | 43,0 | 53,6 | 64,4 | 70,2 |
| inverno-dia | 46,9 | 63,8 | 68,6 | 79,9 |
| inverno-noite | 38,6 | 49,6 | 60,1 | 66,1 |

O verão-dia governa as quatro temperaturas de projeto.

### 5.4 Correntes admissíveis por período (Seção 21)

Para cada período, procura-se por iteração a corrente cuja distribuição de temperaturas tem o risco da Tabela 4 na temperatura típica de projeto e, separadamente, na temperatura limite. Fica a menor das duas (21.4).

| Período | nominal (A) | sobrecorrente (A) |
|---|---|---|
| verão-dia | 800 | 1 000 |
| verão-noite | 942 | 1 093 |
| inverno-dia | 853 | 1 039 |
| inverno-noite | 1 006 | 1 136 |

**Leitura.** O período que define a plotação devolve exatamente as correntes do edital, como deveria. Nos demais, a mesma LT admite de 4 % a 26 % a mais. Essas são as capacidades sazonais a declarar ao ONS e à ANEEL (6.3.6).

---

## 6. Isolamento e cabeça da torre (Seção 9, 8.9 e 9.6)

### 6.1 Número de isoladores (9.3.1, IEC TS 60815)

Classe de poluição c (média), USCD = 34,7 mm/kV referida a Um/√3 [6]:

L_esc ≥ 34,7 × 242/√3 = 4 848 mm. Com discos U120B de 320 mm de escoamento, n = ⌈4 848/320⌉ = **16 discos**. A cadeia em I tem Li = 16 × 0,146 + 0,60 (ferragens) = **2,94 m** e distância de arco de cerca de 2,34 m.

### 6.2 Distâncias mínimas (Seção 9; 800 m de altitude, chuva)

Premissas iguais às de `clearances/`: kg = 1,25 (condutor–janela), kg,pp = 1,52, Kcs = 1,20, Fsfl = 3,0 (Tabela 14), Ufr = 1 070 kV (Tabela 15).

| Solicitação | fase-terra (m) | fase-fase (m) | Cláusula |
|---|---|---|---|
| Frequência fundamental | 0,46 | 0,71 | 9.3.2, 9.3.3 |
| Frente lenta (manobra) | 1,65 | 1,98 | 9.4.1, 9.4.2 |
| Frente rápida (atmosférica) | 2,14 | 2,41 | 9.5.1, 9.5.2 |

Como d_fr (2,14 m) é maior que d_ff, 9.5.3.3 exige o **estudo de desempenho a descargas** (§11). A distância de arco da cadeia (2,34 m) cobre d_fr, e por isso a cadeia não é o elo fraco.

### 6.3 Ângulos de balanço (8.9), com Lp/Lm = 0,70

| Vento | V30 (m/s) | q0 (Pa) | K | β médio | σβ | βmáx | βmín |
|---|---|---|---|---|---|---|---|
| T = 10 anos (freq. fundamental) | 34,84 | 675,3 | 0,313 | 27,8° | 2,24° | **32,2°** | 23,3° |
| T = 2 anos (frente lenta) | 26,30 | 384,9 | 0,351 | 18,6° | 2,14° | **22,9°** | 14,3° |
| T = 50 anos (faixa) | 44,78 | 1 115,6 | 0,302 | 40,1° | 2,25° | 44,6° | 35,6° |

**Emenda 1 (8.2.2.1):** V30 = Kint · Kalt · Krug · VP, com Kalt = (h/10)^0,16 e Krug = 1,00 (categoria B). Para a janela, h é a altura média da fase mais alta (A) no vão, 33,86 − ⅔ · 18,41 = 21,6 m, Kalt = 1,131. Para a faixa, h é a média das alturas de fixação das três fases, 30,71 m (17.2.2.2 b), Kalt = 1,197. Sem Kalt (h = 10 m) os ângulos seriam 27,6°, 20,1° e 35,4°.

O fator K (Figura 22) cai de 1 para cerca de 0,32 em ventos altos. É o que separa a NBR 5422 do cálculo "estático" antigo, que daria ângulos muito maiores.

### 6.4 Dimensões da janela (9.6.2, 9.6.3)

Afastamento horizontal do ponto de suspensão até a face do tronco: e = d + folga de ferragens (0,15 m) + Li·sen βmáx.

| Critério | e requerido (m) |
|---|---|
| Frequência fundamental, βmáx (T = 10 anos) | 2,17 |
| **Frente lenta, βmáx (T = 2 anos)** | **2,94** (governa) |
| Frente rápida, sem vento | 2,29 |

Adotado **e = 3,00 m**. Com tronco de 1,60 m na cabeça, cada fase fica a **b = 0,80 + 3,00 = 3,80 m** do eixo.

**Distância vertical entre os braços de A e C** (mesmo lado do tronco): o condutor de A, sem vento, deve afastar-se do braço de C de d_v = max(d_ff, d_fl, d_fr) = 2,14 m mais 0,15 m de ferragens. Com braço de 1,00 m de altura: Δz = Li + 1,00 + 2,14 + 0,15 = 6,23 m → **6,30 m**. B fica a Δz/2 acima de C, no outro lado.

**Verificações entre fases:**
- Na torre (9.6.3), uma cadeia em βmáx e a vizinha em βmín, todos os pares: 5,80 m ≥ 0,71 m (freq. fundamental) e 5,87 m ≥ 1,98 m (frente lenta).
- No meio do vão (9.6.4), com flecha final de 18,41 m a 21 °C: 4,92 m ≥ 0,71 m (freq. fundamental) e 5,06 m ≥ 1,98 m (frente lenta).
- Complemento sugerido pela NOTA de 9.6.4, CIGRE TB 348 [12] e EN 50341-1 5.4.3 [13]: D = 0,65·√(f + Li) + 0,75·d_pp = 3,53 m ≤ 6,30 m (menor distância entre braços).

**Sensibilidade.** Com estudo de manobra (ATP/EMTP) e mitigação (resistor de pré-inserção ou para-raios de linha), Fsfl cairia de 3,0 para cerca de 2,5. Então d_fl,pg passa de 1,65 para 1,32 m e Pe (kg = 1,18) de 2,08 para 1,64 m. A janela encolhe cerca de 0,3 m e a torre fica cerca de 0,45 m mais baixa. Os Procedimentos de Rede exigem esses estudos de qualquer forma. O valor da Tabela 14 vale apenas "na ausência de estudo específico".

### 6.5 Croqui da torre S (fora de escala)

```
                     o OPGW                      z = 41,8 m  (x = 0, mastro)
                    / \
                   /   \
                  /     \
   ───────────────┤      │                         braço A   z = 36,8 m
   ┆ cadeia I     │      │                         cabo A    z = 33,86 m
   o fase A       │      ├───────────────          braço B   z = 33,65 m
                  │      │              ┆          
   ───────────────┤      │              o fase B   cabo B    z = 30,71 m
   ┆              │      │                         braço C   z = 30,5 m
   o fase C       │      │                         cabo C    z = 27,56 m
  x = −3,80       │<1,60>│            x = +3,80
       e = 3,00 m (até a face do tronco)
                 tronco treliçado autoportante
```

Ângulos de blindagem com alturas médias no vão: 22,5° na fase A e 17,2° na B (25,6° e 19° na torre) (§11). Figuras em escala: `artigos/guiaAplicacao5422/scripts/variantes_torre.py` (guia).

---

## 7. Cálculo mecânico dos cabos (Seção 11)

### 7.1 Método

A NBR 5422 define as hipóteses e os limites, mas não o método de mudança de estado nem a fluência (11.2.1.2). Usou-se:
- Equação de mudança de estado parabólica no vão regulador de 450 m e flechas pela catenária (CIGRE TB 324 [11]).
- Condição "final" (fluência de 10 anos, 11.2.5) representada por uma **temperatura equivalente de fluência** de +25 °C para o CAA 45/7. É uma premissa; o valor real sai de ensaio do fabricante ou do método de Harvey e Larson descrito na TB 324.
- E = 61 GPa, α = 20,9×10⁻⁶ /°C. Peso: 18,32 N/m. Diâmetro: 31,98 mm. Carga de ruptura: 134,3 kN.
- Vento nos cabos pela 8.5.2 (Cx = 1,0; GC na altura média de cerca de 18 m; GL(450 m) = 0,929) e pela 8.5.4 para o vento de 3 s.

### 7.2 Estudo de alternativas: tração × vão × altura da torre

| H/p (m) | Vão (m) | % carga de ruptura (EDS) | % carga de ruptura (vento 10 min) | Flecha final a 21 °C (m) | Mísula (m) | Torres/km | Amortecedor? |
|---|---|---|---|---|---|---|---|
| 1 100 | 450 | 15,0 | 34,9 | 24,27 | 35,95 | 2,22 | não (Tabela 16) |
| 1 300 | 450 | 17,7 | 39,9 | 20,87 | 32,73 | 2,22 | sim |
| **1 500** | **450** | **20,5** | **44,5** | **18,41** | **30,44** | **2,22** | **sim** |
| 1 700 | 450 | 23,2 | 48,6 | 16,54 | 28,73 | 2,22 | sim |
| 1 500 | 400 | 20,5 | 43,8 | 14,81 | 26,77 | 2,50 | sim |
| 1 500 | 500 | 20,5 | 44,9 | 22,42 | 34,52 | 2,00 | sim |

A tabela completa está em [resultados.md](resultados.md).

**Decisão: H/p = 1 500 m e vão regulador de 450 m.**
- Respeitar o limite da Tabela 16 (H/p ≤ 1 125 m para CAA, categoria B, cabo sem proteção) exigiria torres cerca de 5,5 m mais altas.
- Amortecedores Stockbridge custam pouco perto disso. Mas, ao instalá-los, 11.3.2 obriga a um **estudo específico de vibração eólica** (CIGRE TB 273 [14], ensaio de eficiência do amortecedor). Esse estudo vira item do projeto executivo.
- H/p = 1 700 m baixaria a torre em 1,7 m, mas levaria a tração de vento a cerca de 49 % da carga de ruptura e a tração de maior duração para perto de 21 %. Isso fica mais perto de limites de editais (alguns limitam o vento de projeto a 50 %) e aumenta as cargas longitudinais. 1 500 m é um compromisso típico.

### 7.3 Verificação das hipóteses de 11.2 (Bluejay, H/p = 1 500 m)

| Hipótese | t (°C) | Estado | T máx (kN) | % carga de ruptura | Limite | Flecha (m) |
|---|---|---|---|---|---|---|
| Temperatura mínima (11.2.2) | 0 | inicial | 28,50 | 21,2 | 40 % ✔ | 16,47 |
| EDS, média das mínimas do mês mais frio (11.2.3) | 10 | inicial | 27,79 | 20,7 | estudo 11.3.2 | 16,91 |
| Vento 10 min, T = 150 anos (11.2.4.1) | 15 | inicial | 59,71 | 44,5 | 70 % ✔ | – |
| Vento 3 s, T = 150 anos (11.2.4.2) | 15 | inicial | 35,93 | 26,8 | 70 % ✔ | – |
| Maior duração, temperatura média | 21 | final | 25,59 | 19,1 | – | 18,41 |
| Típica nominal (11.2.5) | 51,7 | final | 24,06 | 17,9 | – | 19,61 |
| Limite nominal | 67,6 | final | 23,37 | 17,4 | – | 20,22 |
| Típica sobrecorrente | 73,3 | final | 23,13 | 17,2 | – | 20,43 |
| Limite sobrecorrente | 83,5 | final | 22,73 | 16,9 | – | 20,81 |

### 7.4 Para-raios

Critério: flecha final a 21 °C ≤ 90 % da flecha do condutor (16,57 m contra 18,41 m). É prática de projeto e de editais [32]. Garante afastamento entre condutor e para-raios no meio do vão, que é o que protege a blindagem.

| Cabo | H EDS (kN) | % carga de ruptura EDS | % carga de ruptura vento 10 min | % carga de ruptura a 0 °C |
|---|---|---|---|---|
| OPGW 14 mm | 8,58 | 10,7 | 37,5 | 11,0 |
| Aço EHS 3/8" | 6,24 | 9,1 | 30,8 | 9,3 |

**Decisão (Ck, 2026-12-19): um só para-raios, o OPGW, num mastro sobre o eixo.** O OPGW atende à telecomunicação e à teleproteção exigidas pelo ONS. O preço é a blindagem: as fases A e B ficam expostas (§11) e o aterramento fica mais exigente. A linha do aço EHS fica na tabela só como referência da alternativa com dois cabos.

---

## 8. Distâncias de segurança e altura da torre (Seção 7)

### 8.1 Distâncias verticais (7.2, Tabelas 5 e 6)

Pe = d_ft,fl calculado pela 9.4.1, com o kg da Tabela 5 e Kcs = 1,35 (típica) ou 1,25 (limite).

- DV típ.,n = máx(PbV + 0,90 + Pe,típ ; DV lim.,n + 0,90)
- DV lim.,n = PbV + 0,60 + Pe,lim
- DV típ.,s = PbV + 0,60 + Pe,típ
- DV lim.,s = PbV + Pe,lim

| Obstáculo | kg | PbV | Pe típ. | Pe lim. | DV típ.,n | DV lim.,n | DV típ.,s | DV lim.,s | NBR 5422:1985 |
|---|---|---|---|---|---|---|---|---|---|
| Só pedestres | 1,47 | 4,20 | 1,56 | 1,42 | **7,12** | 6,22 | 6,36 | 5,62 | 6,90 |
| Máquinas agrícolas | 1,18 | 4,40 | 2,08 | 1,88 | **7,78** | 6,88 | 7,08 | 6,28 | 7,40 |
| Rodovias, ruas | 1,18 | 5,90 | 2,08 | 1,88 | **9,28** | 8,38 | 8,58 | 7,78 | 8,90 |
| Ferrovias não eletrificadas | 1,18 | 6,90 | 2,08 | 1,88 | **10,28** | 9,38 | 9,58 | 8,78 | 9,90 |
| Ferrovias eletrificadas | 1,40 | 10,20 | 1,66 | 1,51 | 13,21 | 12,31 | 12,46 | 11,71 | – |
| LT com para-raios (acima do PR) | 1,45 | 0,80 | 1,59 | 1,44 | 3,74 | 2,84 | 2,99 | 2,24 | – |
| Vegetação de preservação (acima da copa) | 1,18 | 2,10 | 2,08 | 1,88 | 5,48 | 4,58 | 4,78 | 3,98 | – |

A coluna de 1985 usa D = a + 0,01(Du/√3 − 50), com Du = 242 kV e a = 6,0, 6,5, 8,0 e 9,0 m [3].

**Observações.**
1. Em todas as linhas governa o segundo critério de 7.2.2.1 (DV lim.,n + 0,90). Com Fsfl = 3,0, a margem estatística ditada pela condição limite é mais exigente que a soma direta da condição típica.
2. As distâncias novas ficam de 0,2 a 0,4 m acima das de 1985. A diferença real, porém, está na **temperatura a que se associam**: em 1985 havia uma só temperatura de projeto. Agora são quatro pares (temperatura, distância), verificados ao mesmo tempo (6.3.5).

### 8.2 Altura da torre (6.3.5) em terreno plano, vão regulador de 450 m

| Obstáculo | Condição | t (°C) | Flecha (m) | DV (m) | DV + f (m) |
|---|---|---|---|---|---|
| Máquinas agrícolas | típica nominal | 51,7 | 19,61 | 7,78 | 27,39 |
| Máquinas agrícolas | limite nominal | 67,6 | 20,22 | 6,88 | 27,09 |
| **Máquinas agrícolas** | **típica sobrecorrente** | **73,3** | **20,43** | **7,08** | **27,51** |
| Máquinas agrícolas | limite sobrecorrente | 83,5 | 20,81 | 6,28 | 27,08 |

**Governa a condição típica em sobrecorrente.** Na NBR de 1985 o engenheiro olharia só a temperatura máxima, aqui 83,5 °C, e erraria o caso crítico. Fixação do cabo a 27,51 m, que somada a Li = 2,94 m dá a **mísula padronizada de 30,5 m**. Vão máximo dessa torre em terreno plano: 451 m.

**Decisão: o trecho rural todo é tratado como "máquinas agrícolas".** Em áreas de agricultura mecanizada o projetista não controla onde passam as máquinas. A distância para pedestres continua sendo o piso absoluto (7.2.4.3).

### 8.3 Exemplo de travessia de rodovia (7.2, 20.4)

Vão de 380 m, rodovia a 120 m da torre, terreno plano. Altura do cabo sobre a pista: 15,48, 15,11, 14,98 e 14,75 m nas quatro condições, contra DV de 9,28, 8,38, 8,58 e 7,78 m. Atende com folga. A verificação deve repetir-se com o cabo abaixado por manutenção em linha viva (20.2.2). O projeto de travessia é apresentado conforme 20.9 e a instrução do DNIT [29].

### 8.4 Distâncias horizontais (7.3)

DH = PbH + Pe,típ.,n, com Kg = 1,28 (Tabela 7), vento de T = 50 anos (30 s) e cabo na temperatura média das máximas:

| Obstáculo | PbH | Pe | DH (m) |
|---|---|---|---|
| Edificações | 4,00 | 1,86 | 5,86 |
| Veículos rodoviários e ferroviários | 1,10 | 1,86 | 2,96 |
| Vegetação de preservação | 3,00 | 1,86 | 4,86 |

---

## 9. Faixa de passagem e uso do solo (Seções 17, 18, 19 e 20)

Pela 17.2.2.5.1, para fases simétricas, L = 2(b + d + D):
- b = 3,80 m (fases externas, os dois lados à mesma distância do eixo)
- d = (f + Li)·sen βmáx = (18,93 + 2,94)·sen 44,6° = 15,35 m, com flecha final a 34 °C e vento de T = 50 anos com Kalt na altura média de fixação, 30,71 m (17.2.2.2)
- D = DH para edificações = 5,86 m

L = 50,0 m, e **adota-se 52 m**. Sem Kalt seriam 44,7 m (46 m adotados): a Emenda 1 anula o ganho de largura do delta sobre o circuito horizontal. Os critérios de campos, RI e RA (17.2.3, 17.2.4) foram verificados na §10 e não ampliam a faixa.

**Zoneamento** (18.1):
- **Zona A**: em volta de cada torre, até o limite da superfície de arrancamento das fundações.
- **Zona B**: entre as projeções das fases externas em repouso, ±3,8 m.
- **Zona C**: o restante, até ±26 m.
- **Zona C′**: dentro da zona C, a projeção dos cabos em balanço máximo, ±19,2 m. Fica excluída do compartilhamento com vias.

Restrições de uso (18.3, 18.4): sem edificações; culturas permanentes só respeitando 5,48 m acima da copa; cercas seccionadas e aterradas (18.5). Manejo de vegetação conforme 19.2, e acessos permanentes avaliados conforme 19.2.6.

---

## 10. Campos, corona, RI e RA (Seção 10)

Cálculo 2D: carga equivalente por coeficientes de potencial de Maxwell com imagens e para-raios aterrados; campo magnético por Biot-Savart. Umax = 242 kV, Isob = 1 000 A. Pior altura: meio do vão na condição limite em sobrecorrente, fase C a 6,76 m (A e B 6,3 m e 3,15 m acima). Na borda, vale a pior das duas. Ponto de cálculo a 1,5 m do solo (10.1.4.1).

| Grandeza | Máximo na faixa | Na borda (±26 m) | Limite, ocupacional / público (REN 915/2021 [16]) |
|---|---|---|---|
| Campo elétrico | 4,38 kV/m | 0,33 kV/m | 8,33 / 4,17 kV/m ✔ |
| Campo magnético | 26,6 µT | 2,7 µT | 1 000 / 200 µT ✔ |

O máximo dentro da faixa (4,38 kV/m, sob o lado de A e C) passa do limite para o público, mas cumpre o ocupacional, que é o exigido no interior da faixa (10.2). **Nas travessias de vias e áreas de circulação vale o limite para o público.** Ali o cabo está a 14,7 m ou mais (§8.3), e o campo cai bem abaixo de 4,17 kV/m. Isso precisa ser verificado caso a caso no perfil.

**Corona.** Gradiente superficial na altura média: 14,4, 14,0 e 14,5 kV/cm eficaz (A, B, C). O gradiente de início de corona visual de Peek, com m = 0,82 e δ = 0,923, é Ev = 20,0 kV/cm. A razão de 0,73 está bem abaixo de 1, sem corona visível em tempo bom (10.5) ✔. Este resultado também confirma que um condutor simples basta em 230 kV: o feixe seria exigido pelo gradiente só a partir de cerca de 345 kV.

**RI** (fórmula CIGRE [20], 0,5 MHz, tempo bom): 34,2 dBµV/m na borda. Com sinal mínimo de 66 dBµV/m (premissa), SNR = 31,8 dB ≥ 24 dB ✔. O limite legal é o da ANATEL [21].

**RA** (fórmula BPA [21], chuva, L50): 38,6 dB(A) na borda, abaixo do alvo de 58 dB(A) ✔. A referência legal é a Resolução CONAMA 01/1990 e a ABNT NBR 10151 [22].

**Interferências complementares:** a RIV das cadeias e ferragens é verificada pela ABNT NBR 15121 (10.9). Paralelismo com dutos deve ser avaliado pela série ABNT NBR 16563 (10.10), se houver gasoduto no traçado.

---

## 11. Descargas atmosféricas e aterramento (9.5.3.3, Seção 15 e edital)

Densidade de descargas: Ng = 6 /km²/ano, ordem de grandeza para MG, a confirmar no mapa da ABNT NBR 5419-2 ou nos dados do ELAT/INPE. Distribuição de correntes de Anderson–Eriksson, P(I > i) = 1/[1 + (i/31)^2,6] [22]. Em MG a mediana medida é maior, cerca de 45 kA no Morro do Cachimbo [25]. Isso deixa os resultados abaixo do lado conservador.

**Blindagem** (modelo eletrogeométrico 2D, IEEE 1243 [22], com as três fases e o para-raios; cada fase recebe só as descargas cujo ponto de orientação está mais perto dela): U50 = 1 113 kV, Zc ≈ 427 Ω, corrente crítica Ic = 2U50/Zc = 5,2 kA. Com um para-raios sobre o eixo, A (ângulo 22,5°) fica exposta até 13,0 kA e B (17,2°) até 8,6 kA; C é blindada por A. **SFFOR = 0,12/100 km/ano** (A 0,10; B 0,02). Deslocar o mastro 1,5 m para o lado de A daria A 0,02 e B 0,08 (total 0,09). Com dois cabos a ±2,6 m (versão anterior), SFFOR ≈ 0,003.

**Backflashover** (método simplificado CIGRE/Hileman [23]): Zg = 545 Ω (um cabo), fator de acoplamento na fase de menor acoplamento, a mais baixa (C), C = 0,117 (A 0,183, B 0,148), onda de vão de 1,67 µs, ionização do solo com E0 = 400 kV/m, ρ = 1 000 Ω·m. Descargas na linha: NL = 158/100 km/ano (Eriksson).

| R0 (Ω) | 8 | 10 | 12 | 15 | 20 | 30 |
|---|---|---|---|---|---|---|
| Ic (kA) | 152 | 126 | 108 | 90 | 73 | 56 |
| Desligamentos/100 km/ano | 1,48 | 2,42 | 3,55 | 5,51 | 9,20 | 16,6 |

**Decisão: resistência de aterramento máxima de 8 Ω por torre** (R0 máx. calculado 8,8 Ω, somando a falha de blindagem) para atender ao alvo de 2 desligamentos/100 km/ano. Histórico: circuito horizontal com 2 cabos, 12 Ω; delta com 2 cabos, 10 Ω. Contrapeso de 4 ramais de fio de aço revestido (ABNT NBR 16254): em ρ = 1 000 Ω·m são cerca de 99 m por ramal para 8 Ω, 77 m para 10 Ω (fórmula de Sunde [24]). **Os 99 m passam do comprimento efetivo em impulso (~80 m)**: em solo de 1 000 Ω·m a solução real é uma das alternativas abaixo. A NOTA de 15.5 que admite cordoalha de 38 mm² vale só abaixo de 230 kV; em 230 kV usa-se o material da NBR 16254.

Nas torres em solo de alta resistividade, onde os ramais passariam de cerca de 80 m, que é o comprimento efetivo em impulso, ou sairiam da faixa (15.2):
1. contrapeso contínuo entre torres; ou
2. **para-raios de linha (ZnO)** nas fases mais expostas.

A resistência de cada torre é medida após a montagem e antes do lançamento dos para-raios, com instrumento conforme a ABNT NBR 15749 (15.6). Alicates de terra não são aceitos.

**Limitações:** este cálculo é de pré-dimensionamento. O projeto executivo deve recalcular o desempenho com programa de transitórios (ATP/EMTP), com modelo de torre e de ionização do solo e Ng do traçado real.

---

## 12. Cargas nas estruturas, isoladores e fundações (Seções 12, 13 e 14)

### 12.1 Árvore de carregamento da torre S (por fase, valores ponderados pela Tabela 17)

Premissas: vão de vento de 450 m; vão de peso máximo 675 m e mínimo 200 m; deflexão de até 2°; cadeia de 775 N; área da cadeia 0,596 m² (8.6.2).

| Hipótese (NBR 5422) | Vertical (kN) | Transversal (kN) | Longitudinal (kN) |
|---|---|---|---|
| H1: vento de 10 min transversal, vertical máxima (12.6.1) | 15,11 | 20,26 | 0 |
| H2: vento de 10 min transversal, vertical reduzida (12.6.2; ponderação 0,87) | 4,08 | 20,26 | 0 |
| H3: vento de 10 min oblíquo a 45° (12.6.3; também 15° e 30°) | 15,11 | 11,29 | 0,38 |
| H4: vento de 3 s transversal (12.6.5; GL3s = 0,3) | 15,11 | 9,88 | 0 |
| H6: contenção de falha do condutor, 60 % de 25,25 kN (12.3.6.4, 12.6.14) | 10,84 | 0,88 | 15,15 |
| H7: construção e manutenção (12.3.5, 12.6.15; ponderação 1,5) | 28,69 | 1,32 | 0 |

**Para-raios, por cabo** (contenção = 140 % da tração de maior duração, 12.3.6.4):

| Cabo | Vertical | Transversal (vento de 10 min) | Longitudinal (contenção) |
|---|---|---|---|
| OPGW | 4,19 | 11,59 | 11,56 |
| EHS | 3,09 | 7,91 | 8,53 |

**Vento no corpo da torre** (8.8.2, Cx da Figura 19 e Gt da Tabela 11; áreas líquidas hipotéticas por tronco):

| Tronco | 0–10 m | 10–20 m | 20–28 m | 28–36 m |
|---|---|---|---|---|
| Vento de 10 min (kN) | 20,5 | 15,7 | 12,2 | 13,5 |
| Vento de 3 s (kN) | 27,8 | 20,2 | 14,5 | 15,0 |

**Leituras didáticas.**
1. No corpo da torre, o vento de 3 s supera o de 10 min, porque usa Gt = 1 e uma velocidade 1,6 vez maior. Nos cabos ocorre o contrário, porque GL3s = 0,3. O vento de 3 s tende a governar montantes e diagonais da base; o de 10 min governa mísulas e cabeça.
2. A hipótese H7 governa a carga vertical da mísula. O cabo ancorado no solo com inclinação de 0,33 (12.3.5 c) e o fator 1,5 superam o vão de peso máximo com fator 1,15.
3. A norma só define a componente vertical da carga de construção. Numa torre de suspensão com roldana, a componente longitudinal líquida foi tomada como nula. Se o procedimento de montagem previr ancoragem provisória na torre, ela precisa entrar.

Dimensionamento estrutural pela ASCE 10-15 [15] (prática corrente no Brasil) e normas ABNT citadas na Seção 12 da NBR 5422. Ensaio de protótipo pela ABNT NBR 8850 [26].

### 12.2 Cadeias e ferragens (14.2)

- Sem vento (vão de peso de 675 m): 13,1 kN ≤ 40 % × 120 kN = 48 kN ✔
- Com vento de 10 min: 24,2 kN ≤ 60 % × 120 kN = 72 kN ✔

A U120B está superdimensionada mecanicamente. A U70B (70 kN) atenderia nesta torre (13,1 ≤ 28 kN; 24,2 ≤ 42 kN), mas sem folga para H7 (28,7 kN ponderado) e para as torres de ângulo e ancoragem. **Decisão: padronizar a U120B** em toda a LT, por logística e reposição.

### 12.3 Fundações (Seção 13)

Os esforços de projeto vêm das reações da torre nas hipóteses acima. Antes de escolher o tipo de fundação (sapata, tubulão, grelha ou estaca), o projeto exige sondagens SPT, ensaios de laboratório e mapeamento geológico (13.2), com atenção a solos colapsíveis e expansivos (13.2.2.2.2). Geotecnia e estrutura seguem a ABNT NBR 6122 e a ABNT NBR 6118.

---

## 13. Meio ambiente, aeroportos e sinalização (Seções 16, 19 e 22)

- Licenciamento ambiental (IBAMA ou órgão estadual) correndo em paralelo ao projeto: o traçado deve evitar APPs e travessias de vegetação nativa. Quando a travessia for inevitável, a altura da torre é elevada para manter 5,48 m acima da copa (§8.1) e evitar supressão (20.8, 19.2.4).
- Próximo de aeródromos, a LT deve ficar abaixo do gabarito de aproximação. Sinalização diurna e noturna e esferas nos para-raios conforme ABNT NBR 6535, NBR 7276 e NBR 8664 (22.2). A força do vento sobre as esferas usa a 8.7, com Cx = 0,4.

## 14. Manutenção em linha viva (7.5, 9.1.2)

Distância mínima de aproximação pela IEEE 516 [4], com sobretensão T = 3,5 p.u.: 2,01 m fase-terra e 3,08 m fase-fase. Raios da NR-10: zona de risco 1,80 m e zona controlada 3,80 m.

Na janela, e = 2,90 m deixa 0,89 m além da distância mínima de aproximação, suficiente para ferramentas em linha viva a distância. Para trabalho **ao potencial na fase central**, o corpo do eletricista ocupa cerca de 0,9 m ao lado do condutor e restam cerca de 2,0 m até o montante, praticamente igual à distância mínima de 2,01 m. A condição é marginal. As alternativas são aumentar e para 3,0 m (cerca de 0,2 m a mais na largura da cabeça) ou restringir o trabalho ao potencial às fases externas, que ficam na ponta da mísula sem obstáculo lateral. A decisão deve ser tomada com a equipe de manutenção, conforme a IEC 61472 [4].

---

## 15. Desenvolvimento e decisões: visão didática

### 15.1 A lógica em quatro camadas

1. **Requisitos externos**, que não se negociam: edital ANEEL (correntes, desempenho), ONS (242 kV, estudos), legislação (campos REN 915, RA CONAMA, RI ANATEL, NR-10).
2. **Ambiente**: clima (vento por Gumbel, série horária para o térmico), altitude (δ, µ), poluição e descargas (Ng, ρ).
3. **Componentes**: o condutor sai do térmico. O isolamento sai da poluição e da coordenação. A tração sai do compromisso entre vibração e altura da torre.
4. **Geometria e verificação**: a cabeça da torre sai das distâncias com balanço. A altura sai de DV + flecha. A faixa sai do balanço mais DH. Por fim verificam-se campos, corona e descargas, e calculam-se as cargas para as estruturas e fundações.

### 15.2 Registro de decisões

| # | Decisão | Alternativas consideradas | Critério que decidiu | Referência |
|---|---|---|---|---|
| D1 | T = 150 anos para cargas de vento | 50 (IEC nível 1), 250 (editais de 500 kV) | Importância da LT na Rede Básica e prática de 230 kV | IEC 60826 Tab. 1; NBR 5422 12.3.3.2 |
| D2 | Considerar o vento de 3 s, GL3s = 0,3 | omitir (8.2.3.3) | Microexplosões dominam as quedas de torres no Brasil | 8.2.3 |
| D3 | Condutor CAA 1113 Bluejay simples | Drake, Rail; condutor termorresistente; feixe 2 × 636 | t lim.,s ≤ 90 °C sem estudo especial; perdas; corona folgada | 11.2.8; Seções 5, 6 |
| D4 | 16 discos U120B, classe c | 15 discos (classe b); polimérico | Escoamento IEC TS 60815; padronização | 9.3.1; [6] |
| D5 | Fsfl = 3,0 (Tabela 14) no básico | 2,5 a 2,2 com estudo ATP | Sem estudo de manobra disponível; refinar no executivo | 9.4.3; Tab. 14 |
| D6 | Delta, e = 3,00 m, fases a ±3,80 m, Δz = 6,30 m | horizontal, S = 6,60 m, topo 36,0 m (versão anterior) | Frente lenta com βmáx de T = 2 anos governa | 8.9; 9.6.2 |
| D7 | H/p = 1 500 m com amortecedores | 1 100 m sem proteção (torre +5,5 m); 1 700 m | Custo da torre × risco de fadiga × % carga de ruptura | 11.3; TB 273 |
| D8 | Vão regulador de 450 m, mísula de 30,5 m | 400 m / 26,8 m; 500 m / 34,5 m | Número de torres × altura (otimização de plotação) | 6.3.5; Seção 7 |
| D9 | Rural tratado como "máquinas agrícolas" | "pedestres" | Agricultura mecanizada no traçado | Tabela 5; 7.2.4.3 |
| D10 | Faixa de 52 m | 50 m (calculado 50,0) | Arredondamento a favor da segurança | 17.2.2.5.1 |
| D11 | R0 ≤ 8 Ω e contrapeso de 4 ramais (~99 m; ver §11) | R0 de 20 Ω mais para-raios de linha | Alvo de 2 desligamentos/100 km/ano | Seção 15; edital |
| D12 | Um OPGW sobre o eixo, flecha ≤ 90 % | OPGW + EHS a ±2,6 m (R0 ≤ 10 Ω, SFFOR ≈ 0) | Decisão do autor (Ck); telecomunicação do ONS | 11.1.2 |

### 15.3 Onde a NBR 5422:2024 pesou no resultado

- **Temperatura**: o método estatístico eliminou o Rail, que no método determinístico antigo (vento de 1 m/s, 40 °C ambiente) poderia ter passado ou falhado de forma arbitrária. Ele também devolveu correntes sazonais "de graça".
- **Altura**: governou a condição **típica em sobrecorrente**, não a temperatura máxima. É a consequência direta de associar riscos diferentes a cada par (temperatura, distância).
- **Balanço**: o fator K e o σβ estatístico trocaram ângulos "de vento máximo" por ângulos coerentes com o tipo de solicitação: T = 10 anos para frequência fundamental e T = 2 anos para manobra.
- **Isolamento**: as distâncias passaram a depender da altitude e da chuva (δ, m2). A 800 m, d_fl,pg cresce cerca de 5 % em relação à atmosfera padrão.

---

## 16. Limitações e próximos passos de um projeto real

1. Trocar a série meteorológica sintética por dados medidos ou de reanálise validados (4.2, 6.4), e o vento hipotético pela série de máximos anuais de estações próximas (Anexo A).
2. Fazer o estudo de transitórios de manobra (ATP/EMTP) para obter Fsfl real e kg específicos (Anexo C.1.2). Fazer o estudo de desempenho a descargas com o traçado e as resistividades medidas.
3. Plotar em perfil topográfico real (PLS-CADD ou equivalente), com vãos desnivelados, torres de ancoragem e ângulo e cálculo 3D das distâncias (9.6.2.2).
4. Fazer o estudo de vibração eólica e especificar os amortecedores (11.3.2). Usar dados de fluência do fabricante.
5. Fazer o projeto estrutural e o ensaio de protótipo das torres, e o projeto geotécnico das fundações.
6. Definir o plano de transposição para equilibrar a LT de 120 km (desequilíbrio de sequência negativa conforme o ONS) e verificar campos com transposição e em travessias.

---

## 17. Arquivos

| Arquivo | Conteúdo |
|---|---|
| [MEMORIAL.md](MEMORIAL.md) | este memorial |
| [premissas.py](premissas.py) | todas as premissas (sistema, local, clima, cabos, isoladores, torre) |
| [lt230.py](lt230.py) | cálculos, com cada função ligada à cláusula da NBR 5422 |
| [resultados.md](resultados.md) / [resultados.json](resultados.json) | saída completa, incluindo o perfil de campos |
| [../clearances/nbr5422_clearances.py](../clearances/nbr5422_clearances.py) | Seção 9 e Anexo C (reaproveitado) |

---

## 18. Referências

**Normas e documentos regulatórios**

1. ANEEL. Resolução Normativa nº 906, de 8 dez. 2020 (Regras dos Serviços de Transmissão, Módulo 4). Citada pela NBR 5422 [1].
2. ABNT NBR 5422:2024 + Emenda 1:2024. Projeto de linhas aéreas de transmissão de energia elétrica.
3. ABNT NBR 5422:1985. Projeto de linhas aéreas de transmissão de energia elétrica (distâncias de segurança, Seção 10, Tabela 5).
4. IEEE Std 516-2021, Guide for Maintenance Methods on Energized Power Lines; IEC 61472:2013, Live working – Minimum approach distances; NR-10 (Portaria SEPRT 915/2019); 29 CFR 1910.269 Appendix B.
5. IEC 60826:2017, Overhead transmission lines – Design criteria.
6. IEC TS 60815-1:2008 e IEC TS 60815-2:2008 (ABNT IEC/TS 60815), Selection and dimensioning of high-voltage insulators for polluted conditions; IEC 60305 (discos de vidro/porcelana).
7. IEC 60071-1:2019 e IEC 60071-2:2018, Insulation co-ordination; ABNT NBR 6939 e ABNT NBR 8186:2021 (coordenação do isolamento).
8. ABNT NBR IEC 60060-1 (técnicas de ensaio em alta tensão; correção atmosférica).
9. CENELEC EN 50341-1:2012, Overhead electrical lines exceeding AC 1 kV.
10. CIGRE TB 601 (2014), Guide for thermal rating calculations of overhead lines (substitui a TB 207, 2002). Alternativa: IEEE Std 738-2012.
11. CIGRE TB 324 (2007), Sag-tension calculation methods for overhead lines.
12. CIGRE TB 348 (2008), Tower top geometry and mid span clearances (NBR 5422 ref. [17]).
13. EN 50341-1:2012, 5.4.3 (distância entre fases no meio do vão).
14. CIGRE TB 273 (2005), Overhead conductor safe design tension with respect to aeolian vibrations (base da Tabela 16).
15. ASCE MOP 74 (2020), Guidelines for Electrical Transmission Line Structural Loading; ASCE 10-15, Design of Latticed Steel Transmission Structures.
16. ANEEL. Resolução Normativa nº 915/2021 (limites de exposição a campos); Lei nº 11.934/2009; ICNIRP (2010) Guidelines 1 Hz–100 kHz.

**Literatura técnica**

17. Silva Filho, J. I. et al. Esforços devidos ao vento sobre componentes de LTs e fatores de correção normativos compatíveis com a realidade brasileira. XVIII SNPTEE, 2005 (origem do Ktur).
18. Frith, R. H.; Watts, A. M. Dynamic behaviour of transmission line conductors under the influence of wind. Adelaide, 1980 (σβ de 8.9.3).
19. Peek, F. W. Dielectric Phenomena in High-Voltage Engineering. McGraw-Hill, 1929 (gradiente de início de corona).
20. CIGRE. Interferences produced by corona effect of electric systems. TB 61 (1996) (fórmula CIGRE de RI).
21. EPRI. AC Transmission Line Reference Book – 200 kV and Above, 3rd ed., 2005 (fórmulas BPA de RA e de RI). ANATEL, Ato nº 9751/2022 (radiointerferência).
22. IEEE Std 1243-1997, Guide for Improving the Lightning Performance of Transmission Lines; Anderson, R. B.; Eriksson, A. J. Lightning parameters for engineering application. Electra 69, 1980. CONAMA Resolução 01/1990 e ABNT NBR 10151 (ruído).
23. CIGRE TB 63 (1991), Guide to procedures for estimating the lightning performance of transmission lines; Hileman, A. R. Insulation Coordination for Power Systems. CRC Press, 2018 (método simplificado).
24. Sunde, E. D. Earth Conduction Effects in Transmission Systems. Dover, 1968; ABNT NBR 16254 (materiais de aterramento); ABNT NBR 15749 (medição de resistência de aterramento).
25. Visacro, S. et al. Statistical analysis of lightning current parameters: measurements at Morro do Cachimbo station. JGR, v. 109, D01105, 2004.
26. ABNT NBR 8850 (execução de ensaios de protótipo de suportes); ABNT NBR 6122 (fundações); ABNT NBR 6118 (concreto).
27. ABNT NBR 7270 (cabos CAA); ASTM B232; ABNT NBR 14074 (OPGW).
28. ABNT NBR 5419-2 (mapa de densidade de descargas); INPE/ELAT, dados de Ng.
29. DNIT, Instrução de Serviço nº 6, de 19 maio 2008 (travessias de rodovias federais; NBR 5422 ref. [25]).

**Setor elétrico (Rede Básica)**

30. ANEEL. Editais de leilão de transmissão, Anexo Técnico (Anexo 6): requisitos de LTs da Rede Básica. Consulte o edital do lote específico.
31. ONS. Procedimentos de Rede, Módulo 2 (critérios e requisitos), versão vigente em www.ons.org.br.
32. CPFL/ANEEL. Leilão 004/2018, Lote 5: Anexo 6.B, Projeto Básico – Estruturas, LTs 230 kV Itá–Pinhalzinho 2 e Itá–Xanxerê (T = 150 anos, IEC 60826; flecha do para-raios < 90 % da do condutor). https://www2.grupocpfl.com.br/sites/default/files/2021-12/19-lote5-anexos2.pdf
33. Sterlite/IBAMA. LT 500 kV Porto de Sergipe–Olindina–Sapeaçu, Estudo Mecânico SF01818-LT-GNLT-G-RE-0005 (T = 250 anos; limites de tração do edital). https://licenciamento.ibama.gov.br/LinhadeTransmissao/LT%20500%20KV%20Porto%20de%20Sergipe%20-%20Olindina%20Sapea%C3%A7u%20C1%20e%20Substa%C3%A7%C3%B5es%20Associadas/SF01818_LT_GNLT_G_RE_0005_0A_ESTUDO_MECANICO.pdf
