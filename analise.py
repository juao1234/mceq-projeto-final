"""Análise do Projeto Final — MCEQ 12576 (PUC-Campinas, 2º sem. 2026).

Pergunta: APIs com padrões de projeto para microsserviços (P) produzem
corretude diferente em tarefas de compreensão quando comparadas a APIs
sem esses padrões (N)?

    H0: mu_P = mu_N        H1 (bilateral): mu_P != mu_N        alpha = 0,05

Base: Bogner, Wójcik e Zimmermann, "Artifacts of a Controlled Experiment About
the Impact of Microservice API Patterns on Understandability", Zenodo,
DOI 10.5281/zenodo.10814369 (v2), CC BY 4.0, acesso em 29/10/2026.

Executar a partir da raiz do repositório:

    python analise.py

Entradas : dados/brutos/results-03-final.csv (nunca é alterado)
Saídas   : dados/limpos/corretude_por_participante.csv
           resultados/descritiva.csv
           resultados/testes_confirmatorios.csv
           resultados/exploratorias_por_padrao.csv
           resultados/resultados.txt   (todos os números citados no artigo)
           figuras/figura1_corretude_pareada.png / .pdf
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # gera figuras sem precisar de interface gráfica
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq
from statsmodels.stats.multitest import multipletests

# ---------------------------------------------------------------------------
# Parâmetros fixados no protocolo (antes da análise)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
RAW_PATH = ROOT / "dados" / "brutos" / "results-03-final.csv"
CLEAN_DIR = ROOT / "dados" / "limpos"
RESULTS_DIR = ROOT / "resultados"
FIG_DIR = ROOT / "figuras"

ALPHA = 0.05
BOOTSTRAP_REPS = 10_000
SEED = 2026
MIN_TASK_SECONDS = 10   # filtro de duração (somente análise de sensibilidade)
MAX_TASK_SECONDS = 400

PATTERNS = {
    "ER": "Error Report",
    "PT": "Parameter Tree",
    "WL": "Wish List",
    "ME": "Metadata Element",
    "AG": "API Gateway",
    "RB": "Request Bundle",
}
SCENARIOS = (1, 2)
P_COLS = [f"{p}{s}P" for p in PATTERNS for s in SCENARIOS]
N_COLS = [f"{p}{s}N" for p in PATTERNS for s in SCENARIOS]
SCORE_COLS = P_COLS + N_COLS

_report: list[str] = []


def log(text: str = "") -> None:
    """Imprime e guarda a linha para resultados/resultados.txt."""
    print(text)
    _report.append(text)


def br(x: float, spec: str = ".1f") -> str:
    """Número com vírgula decimal (para rótulos da figura em português)."""
    return format(x, spec).replace(".", ",")


def fmt_p(p: float) -> str:
    return f"{p:.2g}" if p >= 1e-3 else f"{p:.1e}"


# ---------------------------------------------------------------------------
# Tamanhos de efeito
# ---------------------------------------------------------------------------
def paired_rank_differences(responses: pd.DataFrame) -> np.ndarray:
    """Diferenças P − N em unidades inteiras do menor denominador comum."""
    p, n = responses[P_COLS], responses[N_COLS]
    count_p, count_n = p.count(axis=1), n.count(axis=1)
    if (count_p.eq(0) | count_n.eq(0)).any():
        raise ValueError("O teste pareado exige respostas nas duas condições.")
    # Na análise principal os denominadores são 5 e 6: um passo equivale a 1/30.
    scale = np.lcm.reduce(np.concatenate([count_p, count_n]))
    score_p = p.sum(axis=1).astype(int) * (scale // count_p)
    score_n = n.sum(axis=1).astype(int) * (scale // count_n)
    return (score_p - score_n).to_numpy()


def rank_biserial(diffs: np.ndarray, keep_zeros: bool) -> float:
    """Correlação bisserial de postos (Kerby, 2014): (R+ - R-) / soma total dos postos.

    keep_zeros=True  -> zeros entram no ranqueamento e no denominador,
                        com contribuição nula para R+ - R-.
    keep_zeros=False -> zeros descartados (convenção "wilcox"; n efetivo).
    """
    diffs = np.asarray(diffs, dtype=float)
    if not keep_zeros:
        diffs = diffs[diffs != 0]
    if len(diffs) == 0:
        return float("nan")
    ranks = stats.rankdata(np.abs(diffs))
    r_plus = ranks[diffs > 0].sum()
    r_minus = ranks[diffs < 0].sum()
    return float((r_plus - r_minus) / ranks.sum())


def dz_noncentral_ci(t_stat: float, n: int, alpha: float = ALPHA) -> tuple[float, float]:
    """IC para d_z invertendo a distribuição t não central."""
    df = n - 1

    def root(target: float) -> float:
        return brentq(lambda ncp: stats.nct.cdf(t_stat, df, ncp) - target, -100, 100)

    return root(1 - alpha / 2) / np.sqrt(n), root(alpha / 2) / np.sqrt(n)


# ---------------------------------------------------------------------------
# 1. Dados brutos -> dados limpos (sem limpeza nova, conforme protocolo)
# ---------------------------------------------------------------------------
def build_clean_data(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    missing = sorted(set(SCORE_COLS) - set(df.columns))
    if missing:
        raise KeyError(f"Colunas de corretude ausentes: {missing}")
    responses = df[SCORE_COLS].apply(pd.to_numeric, errors="coerce")
    clean = pd.DataFrame(
        {
            "id": df["id"],
            "sequencia": df["randnumber"],
            "n_tarefas_P": responses[P_COLS].notna().sum(axis=1),
            "n_tarefas_N": responses[N_COLS].notna().sum(axis=1),
            "corretude_P": responses[P_COLS].mean(axis=1),
            "corretude_N": responses[N_COLS].mean(axis=1),
        }
    )
    clean["diferenca_P_menos_N"] = clean["corretude_P"] - clean["corretude_N"]
    return clean, responses


# ---------------------------------------------------------------------------
# 2. Estatística descritiva
# ---------------------------------------------------------------------------
def describe(clean: pd.DataFrame) -> pd.DataFrame:
    cols = {"corretude_P": "P (com padrão)", "corretude_N": "N (sem padrão)",
            "diferenca_P_menos_N": "Diferença P − N (p.p.)"}
    rows = []
    for col, label in cols.items():
        x = clean[col] * 100
        rows.append({
            "variavel": label, "n": int(x.count()), "media": x.mean(), "dp": x.std(ddof=1),
            "mediana": x.median(), "q1": x.quantile(0.25), "q3": x.quantile(0.75),
            "min": x.min(), "max": x.max(),
        })
    return pd.DataFrame(rows).round(1)


# ---------------------------------------------------------------------------
# 3. Figura 1
# ---------------------------------------------------------------------------
def plot_figure(clean: pd.DataFrame, mean_d: float, ci_d: tuple[float, float]) -> None:
    n = len(clean)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 4.2), gridspec_kw={"width_ratios": [1.3, 1]})

    rng = np.random.default_rng(SEED + 1)  # jitter reprodutível (independente do bootstrap)
    for _, row in clean.iterrows():
        n_val, p_val = row["corretude_N"] * 100, row["corretude_P"] * 100
        color = "#27864b" if p_val > n_val else ("#999999" if p_val == n_val else "#c43c39")
        j = rng.uniform(-0.04, 0.04)
        ax1.plot([0 + j, 1 + j], [n_val, p_val], color=color, alpha=0.45, linewidth=0.8)
    means = clean[["corretude_N", "corretude_P"]].mean() * 100
    sems = clean[["corretude_N", "corretude_P"]].sem() * 100
    crit = stats.t.ppf(1 - ALPHA / 2, n - 1)
    ax1.errorbar([-0.12, 1.12], means, yerr=crit * sems, fmt="D", capsize=5,
                 color="black", zorder=3, label="Média ± IC 95%")
    ax1.set_xticks([0, 1], ["Sem padrão (N)", "Com padrão (P)"])
    ax1.set_xlim(-0.35, 1.35)
    ax1.set_ylim(0, 105)
    ax1.set_ylabel("Respostas corretas por participante (%)")
    ax1.set_title("(a) Corretude pareada por participante")
    ax1.grid(axis="y", alpha=0.25)
    ax1.legend(loc="lower right", fontsize=8)

    d = clean["diferenca_P_menos_N"] * 100
    ax2.boxplot(d, positions=[0], widths=0.4, showfliers=False)
    ax2.scatter(rng.uniform(-0.12, 0.12, size=len(d)), d, s=12, alpha=0.5, color="#4060a0")
    ax2.errorbar([0.45], [mean_d * 100], yerr=[[mean_d * 100 - ci_d[0] * 100], [ci_d[1] * 100 - mean_d * 100]],
                 fmt="D", color="black", capsize=5, label=f"Média {br(mean_d*100, '+.1f')} p.p.\nIC 95% [{br(ci_d[0]*100)}; {br(ci_d[1]*100)}]")
    ax2.axhline(0, color="grey", linestyle="--", linewidth=0.8)
    ax2.set_xticks([])
    ax2.set_xlim(-0.4, 0.8)
    ax2.set_ylabel("Diferença P − N (pontos percentuais)")
    ax2.set_title("(b) Diferença individual P − N")
    ax2.grid(axis="y", alpha=0.25)
    ax2.legend(loc="upper right", fontsize=8)

    fig.suptitle(f"Corretude com e sem padrão de API de microsserviços (n = {n} participantes)", fontsize=11)
    fig.tight_layout()
    FIG_DIR.mkdir(exist_ok=True)
    fig.savefig(FIG_DIR / "figura1_corretude_pareada.png", dpi=300)
    fig.savefig(FIG_DIR / "figura1_corretude_pareada.pdf")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Execução
# ---------------------------------------------------------------------------
def main() -> None:
    _report.clear()
    df = pd.read_csv(RAW_PATH)
    log("=" * 70)
    log("1. DADOS")
    log("=" * 70)
    log(f"Arquivo: {RAW_PATH.relative_to(ROOT).as_posix()}")
    log(f"Participantes no arquivo final: {len(df)}")
    log(f"Por sequência (randnumber): {df['randnumber'].value_counts().sort_index().to_dict()}")
    log(f"ID 54 presente (removido pelos autores): {bool((df['id'] == 54).any())}")

    clean, responses = build_clean_data(df)
    n_missing = int(responses.isna().sum().sum()) - len(df) * 12  # metade das 24 colunas é vazia por desenho
    incompletos = clean[(clean["n_tarefas_P"] < 6) | (clean["n_tarefas_N"] < 6)]
    log(f"Respostas ausentes além das estruturais: {n_missing}")
    log("Participantes com 11 tarefas válidas: "
        + ", ".join(f"ID {int(r.id)} (P={int(r.n_tarefas_P)}, N={int(r.n_tarefas_N)})" for r in incompletos.itertuples()))

    durations = df[[f"{c}Time" for c in SCORE_COLS]].apply(pd.to_numeric, errors="coerce")
    short = durations.lt(MIN_TASK_SECONDS) & responses.notna().to_numpy()
    short_ids = df.loc[short.any(axis=1), "id"].tolist()
    log(f"Respostas com duração < {MIN_TASK_SECONDS} s mantidas na análise principal: {int(short.sum().sum())} "
        f"(IDs: {', '.join(f'{i} ({int(short.loc[df['id'] == i].sum(axis=1).iloc[0])})' for i in short_ids)})")

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    clean.to_csv(CLEAN_DIR / "corretude_por_participante.csv", index=False, float_format="%.6f")
    log(f"Dados limpos gravados em dados/limpos/corretude_por_participante.csv ({len(clean)} linhas)")

    # ---------------------------------------------------------------- descritiva
    log()
    log("=" * 70)
    log("2. ESTATÍSTICA DESCRITIVA (% de acertos por participante)")
    log("=" * 70)
    desc = describe(clean)
    RESULTS_DIR.mkdir(exist_ok=True)
    desc.to_csv(RESULTS_DIR / "descritiva.csv", index=False)
    log(desc.to_string(index=False))
    d = clean["diferenca_P_menos_N"].to_numpy(dtype=float)
    n = len(d)
    log(f"d > 0: {int((d > 0).sum())} | d = 0: {int((d == 0).sum())} | d < 0: {int((d < 0).sum())}")
    for seq, g in clean.groupby("sequencia"):
        log(f"Sequência {seq} (n = {len(g)}): P = {g['corretude_P'].mean()*100:.1f}%, "
            f"N = {g['corretude_N'].mean()*100:.1f}%, d = {g['diferenca_P_menos_N'].mean()*100:+.1f} p.p.")

    # ---------------------------------------------------------- confirmatório
    log()
    log("=" * 70)
    log("3. TESTE CONFIRMATÓRIO (H1 bilateral, alpha = 0,05)")
    log("=" * 70)
    shapiro = stats.shapiro(d)
    t_res = stats.ttest_rel(clean["corretude_P"], clean["corretude_N"], alternative="two-sided")
    mean_d = float(d.mean())
    sd_d = float(d.std(ddof=1))
    se_d = sd_d / np.sqrt(n)
    t_crit = stats.t.ppf(1 - ALPHA / 2, n - 1)
    ci_d = (mean_d - t_crit * se_d, mean_d + t_crit * se_d)
    dz = mean_d / sd_d
    dz_ci = dz_noncentral_ci(float(t_res.statistic), n)
    sd_av = np.sqrt((clean["corretude_P"].var(ddof=1) + clean["corretude_N"].var(ddof=1)) / 2)
    j = 1 - 3 / (4 * (n - 1) - 1)  # correção de Hedges
    g_av = j * mean_d / sd_av

    rank_diffs = paired_rank_differences(responses)
    w_res = stats.wilcoxon(rank_diffs, alternative="two-sided", zero_method="wilcox",
                           method="asymptotic", correction=False)
    n_nonzero = int(np.count_nonzero(rank_diffs))
    z_w = w_res.zstatistic
    rb_full = rank_biserial(rank_diffs, keep_zeros=True)
    rb_nonzero = rank_biserial(rank_diffs, keep_zeros=False)

    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, n, size=(BOOTSTRAP_REPS, n))
    boot = d[idx]
    boot_mean = boot.mean(axis=1)
    boot_dz = boot_mean / boot.std(axis=1, ddof=1)
    boot_median = np.median(boot, axis=1)
    boot_rb = np.array([rank_biserial(row, keep_zeros=True) for row in rank_diffs[idx]])
    q = [ALPHA / 2, 1 - ALPHA / 2]
    ci_boot_mean = np.quantile(boot_mean, q)
    ci_boot_dz = np.nanquantile(boot_dz, q)
    ci_boot_median = np.quantile(boot_median, q)
    ci_boot_rb = np.nanquantile(boot_rb, q)

    decision = "rejeita H0" if t_res.pvalue < ALPHA else "não rejeita H0"
    log(f"Pressuposto — Shapiro-Wilk nas diferenças: W = {shapiro.statistic:.3f}, p = {fmt_p(shapiro.pvalue)}")
    log(f"  assimetria = {stats.skew(d):.2f}; excesso de curtose = {stats.kurtosis(d):.2f}; "
        f"min = {d.min()*100:+.1f} p.p.; max = {d.max()*100:+.1f} p.p.")
    log(f"t pareado (principal): t({n-1}) = {t_res.statistic:.2f}, p = {fmt_p(t_res.pvalue)} -> {decision}")
    log(f"  t crítico bilateral (gl = {n-1}) = {t_crit:.3f}")
    log(f"  diferença média P − N = {mean_d*100:+.1f} p.p.; IC 95% [{ci_d[0]*100:.1f}; {ci_d[1]*100:.1f}]; "
        f"bootstrap [{ci_boot_mean[0]*100:.1f}; {ci_boot_mean[1]*100:.1f}]")
    log(f"  d_z = {dz:.2f}; IC 95% t não central [{dz_ci[0]:.2f}; {dz_ci[1]:.2f}]; "
        f"bootstrap [{ci_boot_dz[0]:.2f}; {ci_boot_dz[1]:.2f}]; g_av = {g_av:.2f}")
    w_decision = "rejeita H0" if w_res.pvalue < ALPHA else "não rejeita H0"
    log(f"Wilcoxon dos postos sinalizados (alternativo): T = {w_res.statistic:.0f}, z = {z_w:.2f}, "
        f"p = {w_res.pvalue:.3g}, n efetivo = {n_nonzero} ({n - n_nonzero} diferenças nulas) -> {w_decision}")
    log(f"  r bisserial (amostra completa, n = {n}) = {rb_full:.2f}; IC 95% bootstrap [{ci_boot_rb[0]:.2f}; {ci_boot_rb[1]:.2f}]")
    log(f"  r bisserial (sem diferenças nulas, n = {n_nonzero}) = {rb_nonzero:.2f}")
    log(f"  mediana de d = {np.median(d)*100:.1f} p.p.; IC 95% bootstrap [{ci_boot_median[0]*100:.1f}; {ci_boot_median[1]*100:.1f}]")

    pd.DataFrame([
        {"teste": "t pareado (principal)", "estatistica": f"t({n-1}) = {t_res.statistic:.2f}",
         "p_valor": t_res.pvalue, "efeito": f"d_z = {dz:.2f} [{dz_ci[0]:.2f}; {dz_ci[1]:.2f}]",
         "estimativa": f"{mean_d*100:+.1f} p.p. [{ci_d[0]*100:.1f}; {ci_d[1]*100:.1f}]", "decisao": decision},
        {"teste": "Wilcoxon postos sinalizados (alternativo)", "estatistica": f"T = {w_res.statistic:.0f}; z = {z_w:.2f}",
         "p_valor": w_res.pvalue, "efeito": f"r = {rb_full:.2f} [{ci_boot_rb[0]:.2f}; {ci_boot_rb[1]:.2f}]",
         "estimativa": f"mediana {np.median(d)*100:.1f} p.p.", "decisao": w_decision},
    ]).to_csv(RESULTS_DIR / "testes_confirmatorios.csv", index=False)

    plot_figure(clean, mean_d, ci_d)
    log("Figura 1 gravada em figuras/figura1_corretude_pareada.png e .pdf")

    # ---------------------------------------------------------- exploratórias
    log()
    log("=" * 70)
    log("4. ANÁLISES EXPLORATÓRIAS (não confirmatórias)")
    log("=" * 70)

    # 4.1 Sequências
    groups = [g["diferenca_P_menos_N"].to_numpy() for _, g in clean.groupby("sequencia")]
    welch = stats.ttest_ind(groups[0], groups[1], equal_var=False)
    means = np.array([g.mean() for g in groups])
    v_over_n = np.array([g.var(ddof=1) / len(g) for g in groups])
    bal = means.mean()
    bal_se2 = v_over_n.sum() / 4
    bal_df = bal_se2**2 / ((v_over_n**2 / (np.array([len(g) for g in groups]) - 1)).sum() / 16)
    bal_ci = bal + np.array([-1, 1]) * stats.t.ppf(1 - ALPHA / 2, bal_df) * np.sqrt(bal_se2)
    bal_t = bal / np.sqrt(bal_se2)
    log(f"Estimador balanceado entre sequências: {bal*100:+.1f} p.p.; IC 95% [{bal_ci[0]*100:.1f}; {bal_ci[1]*100:.1f}]; "
        f"t = {bal_t:.2f}, p = {fmt_p(2 * stats.t.sf(abs(bal_t), bal_df))}")
    log(f"Diferença entre sequências (Welch em d): t = {welch.statistic:.2f}, p = {fmt_p(welch.pvalue)}")
    for seq, g in clean.groupby("sequencia"):
        tt = stats.ttest_rel(g["corretude_P"], g["corretude_N"])
        log(f"  t pareado na sequência {seq}: t({len(g)-1}) = {tt.statistic:.2f}, p = {fmt_p(tt.pvalue)}")

    # 4.2 Sensibilidade ao filtro de duração
    valid_time = durations.ge(MIN_TASK_SECONDS) & durations.le(MAX_TASK_SECONDS)
    filtered = responses.where(valid_time.to_numpy())
    removed = int((responses.notna() & ~valid_time.to_numpy()).sum().sum())
    fp = pd.DataFrame({"P": filtered[P_COLS].mean(axis=1), "N": filtered[N_COLS].mean(axis=1)}).dropna()
    fd = fp["P"] - fp["N"]
    ft = stats.ttest_rel(fp["P"], fp["N"])
    filtered_rank_diffs = paired_rank_differences(filtered.loc[fp.index])
    fw = stats.wilcoxon(filtered_rank_diffs, alternative="two-sided", zero_method="wilcox",
                        method="asymptotic", correction=False)
    log(f"Filtro {MIN_TASK_SECONDS}–{MAX_TASK_SECONDS} s ({removed} respostas a menos): n = {len(fp)}; "
        f"d = {fd.mean()*100:+.1f} p.p.; t({len(fp)-1}) = {ft.statistic:.2f}, p = {fmt_p(ft.pvalue)}; "
        f"d_z = {fd.mean()/fd.std(ddof=1):.2f}; Wilcoxon p = {fw.pvalue:.3g}")

    # 4.3 Por padrão: McNemar exato + Holm (6 comparações)
    rows = []
    for code, name in PATTERNS.items():
        p_score = responses[[f"{code}{s}P" for s in SCENARIOS]].sum(axis=1, min_count=1)
        n_score = responses[[f"{code}{s}N" for s in SCENARIOS]].sum(axis=1, min_count=1)
        ok = p_score.notna() & n_score.notna()
        p_b, n_b = p_score[ok].astype(int), n_score[ok].astype(int)
        p_only = int(((p_b == 1) & (n_b == 0)).sum())
        n_only = int(((p_b == 0) & (n_b == 1)).sum())
        disc = p_only + n_only
        p_val = stats.binomtest(min(p_only, n_only), disc, 0.5).pvalue if disc else 1.0
        rows.append({"padrao": name, "n": int(ok.sum()), "acerto_P_%": p_b.mean() * 100,
                     "acerto_N_%": n_b.mean() * 100, "dif_p.p.": (p_b.mean() - n_b.mean()) * 100,
                     "so_P": p_only, "so_N": n_only, "p_exato": p_val})
    by_pattern = pd.DataFrame(rows)
    by_pattern["p_holm"] = multipletests(by_pattern["p_exato"], alpha=ALPHA, method="holm")[1]
    by_pattern.round(4).to_csv(RESULTS_DIR / "exploratorias_por_padrao.csv", index=False)
    log("Por padrão (McNemar exato, correção de Holm para 6 comparações):")
    log(by_pattern.round(3).to_string(index=False))

    log()
    # Sequências: estimador balanceado, Welch e um t por sequência. Filtro: t e Wilcoxon.
    n_exploratory = 2 + len(groups) + 2 + len(by_pattern)
    log(f"Total de testes de hipótese executados: 2 confirmatórios (t + Wilcoxon) e "
        f"{n_exploratory} exploratórios. Bootstrap: semente {SEED}, B = {BOOTSTRAP_REPS}.")

    (RESULTS_DIR / "resultados.txt").write_text("\n".join(_report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
