# Padrões de API de microsserviços e corretude em tarefas de compreensão — reanálise de um experimento publicado

Repositório da equipe para o Projeto Final de **12576 – Métodos de Computação Experimental e Quantitativa** (PUC-Campinas, Engenharia de Software, 2º semestre de 2026).

**Equipe:** Augusto Fidélis dos Santos Custódio (RA 24024320) · João Pedro Pires de Andrade (RA 23025141) · Lucca Schroelder Scovini (RA 24011609)

[Relatório em Word para revisão da equipe](docs/Relatorio_Final_MCEQ.docx)

**Vídeo (YouTube, não listado):** https://youtu.be/yUtKE1zqWEs

---

## 1. Pergunta e hipóteses

> APIs que utilizam padrões de projeto para microsserviços (P) produzem corretude diferente em tarefas de compreensão quando comparadas a APIs equivalentes sem esses padrões (N)?

| | |
|---|---|
| **H0** | μP = μN — a corretude média por participante é igual com e sem padrão |
| **H1** (bilateral) | μP ≠ μN |
| **α** | 0,05, fixado no protocolo (03/11/2026), antes da análise |
| **VI** | condição da API: P (com padrão) × N (sem padrão) |
| **VD** | proporção de respostas corretas por participante em cada condição (%) |
| **Tipo de estudo** | reanálise de **experimento publicado** (atribuição aleatória feita pelos autores originais) |
| **Desenho** | 2 tratamentos **pareados** (crossover, 2 sequências contrabalanceadas); unidade = participante, n = 65 pares |
| **Teste principal** | *t* pareado bilateral; **alternativo:** Wilcoxon dos postos sinalizados |
| **Efeito e IC** | diferença média (p.p.) com IC 95%, *d*<sub>z</sub> com IC (t não central e bootstrap), r bisserial de postos |

A Ficha de Hipótese da Semana 4 (Overlap × TextRank) foi substituída antes da análise porque não havia base pública com essas variáveis; a mudança está registrada no protocolo ([docs/marcos/Parte2_Protocolo_Pesquisa.md](docs/marcos/Parte2_Protocolo_Pesquisa.md)).

## 2. Origem dos dados

| Campo | Valor |
|---|---|
| Base | *Artifacts of a Controlled Experiment About the Impact of Microservice API Patterns on Understandability* |
| Autores | Justus Bogner, Pawel Wójcik, Olaf Zimmermann |
| Artigo associado | *How Do Microservice API Patterns Impact Understandability? A Controlled Experiment*, IEEE 21st International Conference on Software Architecture (ICSA 2024), p. 158–169, DOI [10.1109/ICSA59870.2024.00023](https://doi.org/10.1109/ICSA59870.2024.00023) |
| DOI / link | [10.5281/zenodo.10814369](https://doi.org/10.5281/zenodo.10814369) — versão 2 (13/03/2024) |
| Data de acesso | 29/10/2026 |
| Licença | CC BY 4.0 (permite redistribuição com atribuição; texto em [`dados/brutos/LICENSE.md`](dados/brutos/LICENSE.md)) |
| Arquivo usado | `dados/brutos/results-03-final.csv` (65 participantes; 35 na sequência 1 e 30 na sequência 2) |

Os arquivos em `dados/brutos/` são cópias **sem edição** do pacote do Zenodo (`experiment-artifacts.zip`, MD5 `43486d360c80146e1080a91f336e48f8`). A pasta `dados/brutos/experiment-artifacts/` é o zip descompactado, com os notebooks originais dos autores.

**Limpeza:** nenhuma limpeza nova na análise principal (decisão do protocolo). Usamos o arquivo final dos autores, que já removeu o participante 54. Há 4 respostas ausentes (IDs 63 e 65 em WL1P, 89 em ME2P, 80 em AG1N); a corretude desses participantes usa 5 tarefas na condição afetada. As 8 respostas com duração < 10 s foram mantidas; excluí-las é uma análise de sensibilidade.

## 3. Como reexecutar

Requisitos: Python 3.12 (testado) e as bibliotecas de [`requirements.txt`](requirements.txt).

```bash
git clone https://github.com/juao1234/mceq-projeto-final.git
cd mceq-projeto-final
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python analise.py
```

O script roda em poucos segundos, imprime todos os números do artigo e grava:

| Saída | Conteúdo |
|---|---|
| `dados/limpos/corretude_por_participante.csv` | corretude em P e em N, diferença P − N e nº de tarefas válidas por participante |
| `resultados/descritiva.csv` | Tabela 1 do artigo |
| `resultados/testes_confirmatorios.csv` | *t* pareado e Wilcoxon (estatística, p-valor, efeito, IC, decisão) |
| `resultados/exploratorias_por_padrao.csv` | McNemar exato por padrão com correção de Holm |
| `resultados/resultados.txt` | log completo com todos os números citados no artigo |
| `figuras/figura1_corretude_pareada.png` / `.pdf` | Figura 1 do artigo |

Alternativa: abrir [`analise.ipynb`](analise.ipynb) no Jupyter ou no Google Colab (com o repositório como diretório de trabalho) e executar todas as células. O notebook chama o mesmo `analise.py` e já vem salvo com as saídas.

O bootstrap usa `numpy.random.default_rng(2026)` e B = 10 000, então os ICs bootstrap se repetem exatamente.

## 4. Resultados principais (confirmatório)

| Condição | n | Média (%) | DP | Mediana | IIQ |
|---|---|---|---|---|---|
| P (com padrão) | 65 | 79,9 | 20,2 | 83,3 | 66,7–100,0 |
| N (sem padrão) | 65 | 69,8 | 21,1 | 66,7 | 50,0–83,3 |
| Diferença P − N (p.p.) | 65 | +10,1 | 16,9 | 0,0 | 0,0–16,7 |

- ***t* pareado:** t(64) = 4,83; p = 8,9 × 10⁻⁶ → **rejeita H0**. Diferença média +10,1 p.p., IC 95% [5,9; 14,3] (bootstrap [6,2; 14,3]); *d*<sub>z</sub> = 0,60, IC 95% [0,33; 0,86].
- **Wilcoxon bilateral (alternativo).** Com 39 diferenças não nulas, T = 105, z = −4,15 e p = 3,34 × 10⁻⁵. A aproximação normal usa ajuste para empates e dispensa a correção de continuidade. As proporções usam cinco ou seis tarefas válidas por condição. Para preservar os empates, o script ordena as diferenças em unidades inteiras de 1/30. Os sete participantes com diferença negativa têm o mesmo posto médio (15), cuja soma é 105. O efeito bisserial é 0,57 na amostra completa (n = 65, IC 95% bootstrap de 0,36 a 0,75) e 0,73 ao excluir as 26 diferenças nulas. Os dois testes levam à rejeição de H0.
- 32 participantes acertaram mais com padrão, 26 empataram e 7 acertaram mais sem padrão.

**Análises exploratórias.** Foram realizados 12 testes: quatro sobre sequências, dois com o filtro de duração e seis por padrão. O estimador balanceado entre sequências foi de +9,8 p.p. (IC 95% de 5,7 a 13,9). Com o filtro de 10–400 s, o teste t produziu t(64) = 4,97 e p = 5,2 × 10⁻⁶, e o Wilcoxon produziu p = 2,84 × 10⁻⁵. Entre os padrões, só *Parameter Tree* continua significativo depois de Holm (84,6% × 55,4%, p<sub>Holm</sub> = 0,020).

Interpretação: neste experimento, com estas tarefas e estes participantes, as versões com padrão estão associadas a uma corretude cerca de 10 p.p. maior (efeito moderado). A mediana da diferença é zero: o ganho não é universal. Os resultados não se generalizam a todas as APIs de microsserviços.

## 5. Estrutura do repositório

```
├── README.md
├── requirements.txt
├── analise.py                  # dados brutos -> dados limpos, tabelas, testes e figura
├── analise.ipynb               # executa analise.py e mostra as saídas
├── dados/
│   ├── brutos/                 # pacote do Zenodo, sem edição manual
│   └── limpos/                 # gerado por analise.py
├── resultados/                 # gerado por analise.py
├── figuras/                    # gerado por analise.py
└── docs/marcos/                # entregas intermediárias (protocolo, ficha, Marco 1 e Marco 3)
```

### Entregas intermediárias (`docs/marcos/`)

- [Parte1_Registro_Base_Dados.md](docs/marcos/Parte1_Registro_Base_Dados.md) — registro da base e critérios da Seção 3.2 do roteiro
- [Parte2_Protocolo_Pesquisa.md](docs/marcos/Parte2_Protocolo_Pesquisa.md) / [.pdf](docs/marcos/Parte2_Protocolo_Pesquisa.pdf) — protocolo de 1 página (registro prévio da análise confirmatória)
- [Parte3_Lista_Variaveis.md](docs/marcos/Parte3_Lista_Variaveis.md) — dicionário das variáveis e de como foram medidas
- [Marco2_Ficha_Proveniencia.docx](docs/marcos/Marco2_Ficha_Proveniencia.docx) — ficha de proveniência e medição
- [Marco3_Analise.pdf](docs/marcos/Marco3_Analise.pdf) — escolha do teste e resultados preliminares
- [Metodo_e_Ameacas.md](docs/marcos/Metodo_e_Ameacas.md) — rascunho das seções Método e Ameaças à validade

**Erratas das entregas intermediárias** (conferidas com `analise.py`; os documentos originais foram mantidos como entregues):

- Marco 2 (ficha): onde se lê "o CSV final contém 67", o correto é **65** participantes (66 linhas contando o cabeçalho). Onde se lê que 5 dos 8 tempos abaixo de 10 s são "do participante 26", o correto é **ID 84** (5), mais IDs 86, 153 e 158 (1 cada).
- Marco 3 (PDF histórico): a correção dos empates atualiza a tabela da Seção 3.2, a verificação de robustez e o resumo do Wilcoxon. O resultado corrigido é **T = 105, z = −4,15, p = 3,34 × 10⁻⁵**. Os efeitos e o IC corrigidos estão na seção 4 deste README. Para a sensibilidade com filtro de duração (Seção 3.4 do marco), o Wilcoxon corrigido tem **p = 2,84 × 10⁻⁵**.

## 6. Licença e citação

Os dados são de Bogner, Wójcik e Zimmermann (2024), CC BY 4.0. Ao reutilizar, cite o pacote no Zenodo (DOI acima) e o artigo original.
