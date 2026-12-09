#!/usr/bin/env python3
"""
Analisis reproduksibel dataset tidur, screen time, dan CGPA mahasiswa.
Alur: cleansing -> normalitas -> EDA -> Slovin/stratified sampling ->
deskriptif/visualisasi sampel -> uji hipotesis -> ANOVA/Chi-Square ->
korelasi/regresi.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.outliers_influence import variance_inflation_factor

BASE = Path(__file__).resolve().parent
RAW_PATH = Path.home() / "workspace/user/files/student_sleep_screen_time_academic_performance.csv"
# Alternatif bila script dijalankan dari paket ZIP bersama file mentah.
if not RAW_PATH.exists():
    RAW_PATH = BASE / "student_sleep_screen_time_academic_performance.csv"
CHART_DIR = BASE / "grafik"
CHART_DIR.mkdir(parents=True, exist_ok=True)
SEED = 20261209
ALPHA = 0.05

NUMERIC = [
    "age", "year_of_study", "avg_bedtime_hour", "avg_sleep_hours_weekday",
    "weekend_sleep_delta_hours", "pre_sleep_screen_time_min",
    "daily_screen_time_hours", "caffeine_drinks_per_day", "naps_per_week",
    "sleep_quality_score", "exercise_days_per_week", "energy_level",
    "concentration_difficulty", "weekly_study_hours",
    "class_attendance_percent", "cgpa",
]
CATEGORICAL = [
    "gender", "major_category", "residence_type", "chronotype",
    "primary_device", "device_free_before_bed", "has_part_time_job",
    "semester_type",
]
LABELS = {
    "student_id": "ID mahasiswa", "age": "Usia", "gender": "Gender",
    "year_of_study": "Tahun studi", "major_category": "Kategori jurusan",
    "residence_type": "Jenis tempat tinggal", "chronotype": "Chronotype",
    "avg_bedtime_hour": "Jam tidur rata-rata",
    "avg_sleep_hours_weekday": "Durasi tidur weekday",
    "weekend_sleep_delta_hours": "Selisih tidur akhir pekan",
    "pre_sleep_screen_time_min": "Screen time sebelum tidur",
    "daily_screen_time_hours": "Screen time harian",
    "primary_device": "Perangkat utama",
    "device_free_before_bed": "Bebas perangkat sebelum tidur",
    "caffeine_drinks_per_day": "Minuman berkafein per hari",
    "naps_per_week": "Tidur siang per minggu",
    "sleep_quality_score": "Skor kualitas tidur",
    "exercise_days_per_week": "Hari olahraga per minggu",
    "energy_level": "Level energi",
    "concentration_difficulty": "Kesulitan konsentrasi",
    "weekly_study_hours": "Jam belajar mingguan",
    "class_attendance_percent": "Persentase kehadiran kelas",
    "has_part_time_job": "Memiliki pekerjaan paruh waktu",
    "semester_type": "Jenis semester", "cgpa": "CGPA",
}


def clean_data(raw: pd.DataFrame):
    df = raw.copy()
    audit = {
        "rows_before": int(len(df)), "cols_before": int(df.shape[1]),
        "exact_duplicates": int(df.duplicated().sum()),
        "duplicate_student_id": int(df.duplicated(subset=["student_id"]).sum()),
        "missing_before": {c: int(df[c].isna().sum()) for c in df.columns},
        "dtypes_before": {c: str(df[c].dtype) for c in df.columns},
        "all_null_columns": [c for c in df.columns if df[c].isna().all()],
        "head5": df.head(5).astype(object).where(pd.notna(df.head(5)), None).to_dict("records"),
    }
    # Spasi tepi pada teks dan standardisasi label gender yang setara.
    for c in df.select_dtypes(include="object").columns:
        df[c] = df[c].map(lambda x: x.strip() if isinstance(x, str) else x)
    gender_map = {
        "m": "Male", "male": "Male", "f": "Female", "female": "Female",
        "non-binary": "Non-binary", "prefer not to say": "Prefer not to say",
    }
    before_gender = df["gender"].value_counts(dropna=False).to_dict()
    df["gender"] = df["gender"].map(lambda x: gender_map.get(str(x).lower(), x) if pd.notna(x) else x)
    audit["gender_before"] = {str(k): int(v) for k, v in before_gender.items()}
    audit["gender_after"] = {str(k): int(v) for k, v in df["gender"].value_counts(dropna=False).items()}

    df = df.drop_duplicates().reset_index(drop=True)
    imputation = {}
    for c in NUMERIC:
        n_missing = int(df[c].isna().sum())
        if n_missing:
            value = float(df[c].mean())
            df[c] = df[c].fillna(value)
            imputation[c] = {"method": "mean", "value": value, "count": n_missing}
    for c in CATEGORICAL:
        n_missing = int(df[c].isna().sum())
        if n_missing:
            value = str(df[c].mode(dropna=True).iloc[0])
            df[c] = df[c].fillna(value)
            imputation[c] = {"method": "modus", "value": value, "count": n_missing}
    audit["imputation"] = imputation
    audit["rows_after"] = int(len(df))
    audit["cols_after"] = int(df.shape[1])
    audit["missing_after"] = {c: int(df[c].isna().sum()) for c in df.columns}
    audit["zero_counts"] = {c: int((df[c] == 0).sum()) for c in NUMERIC}
    return df, audit


def normality(df: pd.DataFrame):
    rows = []
    for c in NUMERIC:
        x = df[c].astype(float)
        w, p = stats.shapiro(x)
        rows.append({
            "variable": c, "label": LABELS[c], "n": int(x.notna().sum()),
            "mean": float(x.mean()), "sd": float(x.std(ddof=1)),
            "skewness": float(stats.skew(x, bias=False)),
            "kurtosis_excess": float(stats.kurtosis(x, fisher=True, bias=False)),
            "shapiro_w": float(w), "p_value": float(p),
            "normal_at_5pct": bool(p >= ALPHA),
        })
    return rows


def stratified_sample(df: pd.DataFrame, n: int):
    counts = df["chronotype"].value_counts()
    exact = counts / len(df) * n
    allocation = np.floor(exact).astype(int)
    remainder = n - int(allocation.sum())
    order = (exact - allocation).sort_values(ascending=False).index.tolist()
    for key in order[:remainder]:
        allocation[key] += 1
    parts = []
    for i, (key, take) in enumerate(allocation.items()):
        parts.append(df[df["chronotype"] == key].sample(n=int(take), random_state=SEED + i))
    sample = pd.concat(parts).sample(frac=1, random_state=SEED).sort_index().reset_index(drop=True)
    info = {
        "population_counts": {k: int(v) for k, v in counts.items()},
        "exact_allocation": {k: float(v) for k, v in exact.items()},
        "allocation": {k: int(v) for k, v in allocation.items()},
        "seed": SEED,
    }
    return sample, info


def descriptive_numeric(df: pd.DataFrame):
    rows = []
    for c in NUMERIC:
        x = df[c].astype(float)
        modes = x.mode()
        rows.append({
            "variable": c, "label": LABELS[c], "mean": float(x.mean()),
            "median": float(x.median()), "mode": float(modes.iloc[0]),
            "mode_count": int((x == modes.iloc[0]).sum()),
            "sd": float(x.std(ddof=1)), "variance": float(x.var(ddof=1)),
            "min": float(x.min()), "q1": float(x.quantile(.25)),
            "q3": float(x.quantile(.75)), "max": float(x.max()),
            "skewness": float(stats.skew(x, bias=False)),
            "kurtosis_excess": float(stats.kurtosis(x, fisher=True, bias=False)),
        })
    return rows


def descriptive_categorical(df: pd.DataFrame):
    out = {}
    for c in CATEGORICAL:
        vc = df[c].value_counts(dropna=False)
        out[c] = [
            {"category": str(k), "frequency": int(v), "percent": float(v / len(df) * 100)}
            for k, v in vc.items()
        ]
    return out


def wilson_ci(success: int, n: int, z: float = 1.959963984540054):
    p = success / n
    den = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return centre - half, centre + half


def analyses(sample: pd.DataFrame):
    n = len(sample)
    # 1. Uji rataan satu sampel, ekor kiri.
    sleep = sample["avg_sleep_hours_weekday"].astype(float)
    mean_sleep, sd_sleep = float(sleep.mean()), float(sleep.std(ddof=1))
    se_sleep = sd_sleep / math.sqrt(n)
    t_stat = (mean_sleep - 7.0) / se_sleep
    dfree = n - 1
    p_t = float(stats.t.cdf(t_stat, dfree))
    t_crit = float(stats.t.ppf(ALPHA, dfree))
    ci_t = (mean_sleep - stats.t.ppf(.975, dfree) * se_sleep,
            mean_sleep + stats.t.ppf(.975, dfree) * se_sleep)
    upper95 = mean_sleep + stats.t.ppf(.95, dfree) * se_sleep
    shapiro_sleep = stats.shapiro(sleep)

    # 2. Uji proporsi satu sampel, ekor kanan.
    success = int((sleep < 7).sum())
    phat = success / n
    z_stat = (phat - .5) / math.sqrt(.5 * .5 / n)
    p_z = float(stats.norm.sf(z_stat))
    z_crit = float(stats.norm.ppf(.95))
    ci_prop = wilson_ci(success, n)
    # Konfirmasi eksak binomial (informasi tambahan).
    p_binom = float(stats.binomtest(success, n, .5, alternative="greater").pvalue)

    # 3. ANOVA satu arah CGPA menurut chronotype.
    groups = [g["cgpa"].astype(float).to_numpy() for _, g in sample.groupby("chronotype")]
    group_names = list(sample.groupby("chronotype").groups.keys())
    f_stat, p_anova = stats.f_oneway(*groups)
    grand = sample["cgpa"].mean()
    ss_between = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
    ss_total = float(((sample["cgpa"] - grand) ** 2).sum())
    ss_within = ss_total - ss_between
    df_between, df_within = len(groups) - 1, n - len(groups)
    ms_between, ms_within = ss_between / df_between, ss_within / df_within
    eta2 = ss_between / ss_total
    levene = stats.levene(*groups, center="median")
    group_stats = {}
    for name, g in sample.groupby("chronotype"):
        x = g["cgpa"].astype(float)
        group_stats[name] = {
            "n": int(len(x)), "mean": float(x.mean()), "sd": float(x.std(ddof=1)),
            "median": float(x.median()), "min": float(x.min()), "max": float(x.max()),
            "shapiro_p": float(stats.shapiro(x).pvalue),
        }
    tukey = pairwise_tukeyhsd(sample["cgpa"], sample["chronotype"], alpha=ALPHA)
    tukey_rows = []
    for row in tukey.summary().data[1:]:
        tukey_rows.append({
            "group1": str(row[0]), "group2": str(row[1]), "mean_diff": float(row[2]),
            "p_adj": float(row[3]), "lower": float(row[4]), "upper": float(row[5]),
            "reject": bool(row[6]),
        })

    # 4. Chi-Square independensi chronotype x kategori kualitas tidur.
    sample = sample.copy()
    sample["sleep_quality_category"] = pd.cut(
        sample["sleep_quality_score"], bins=[-np.inf, 5, 7, np.inf],
        labels=["Rendah (<=5)", "Sedang (6-7)", "Tinggi (>=8)"],
    )
    contingency = pd.crosstab(sample["chronotype"], sample["sleep_quality_category"])
    chi2, p_chi, dof_chi, expected = stats.chi2_contingency(contingency, correction=False)
    cramers_v = math.sqrt(chi2 / (n * (min(contingency.shape) - 1)))

    # 5. Korelasi dan regresi berganda.
    predictors = ["avg_sleep_hours_weekday", "daily_screen_time_hours", "weekly_study_hours"]
    correlations = {}
    for c in predictors:
        pear = stats.pearsonr(sample[c], sample["cgpa"])
        spear = stats.spearmanr(sample[c], sample["cgpa"])
        correlations[c] = {
            "pearson_r": float(pear.statistic), "pearson_p": float(pear.pvalue),
            "spearman_rho": float(spear.statistic), "spearman_p": float(spear.pvalue),
        }
    X = sm.add_constant(sample[predictors].astype(float))
    model = sm.OLS(sample["cgpa"].astype(float), X).fit()
    vif = {}
    for i, c in enumerate(X.columns):
        if c != "const":
            vif[c] = float(variance_inflation_factor(X.to_numpy(), i))
    resid = model.resid
    bp = het_breuschpagan(resid, X)
    coef_rows = []
    ci = model.conf_int(alpha=.05)
    for c in X.columns:
        coef_rows.append({
            "term": c, "coef": float(model.params[c]), "se": float(model.bse[c]),
            "t": float(model.tvalues[c]), "p_value": float(model.pvalues[c]),
            "ci_lower": float(ci.loc[c, 0]), "ci_upper": float(ci.loc[c, 1]),
        })

    return {
        "rq1_mean": {
            "n": n, "mean": mean_sleep, "sd": sd_sleep, "se": se_sleep,
            "mu0": 7.0, "t": float(t_stat), "df": dfree, "p_value": p_t,
            "critical": t_crit, "ci95": [float(ci_t[0]), float(ci_t[1])],
            "upper_bound_95": float(upper95),
            "shapiro_w": float(shapiro_sleep.statistic),
            "shapiro_p": float(shapiro_sleep.pvalue),
            "cohen_d": float((mean_sleep - 7) / sd_sleep),
        },
        "rq2_proportion": {
            "n": n, "success": success, "phat": float(phat), "p0": .5,
            "z": float(z_stat), "p_value": p_z, "critical": z_crit,
            "ci95_wilson": [float(ci_prop[0]), float(ci_prop[1])],
            "binomial_exact_p": p_binom,
        },
        "rq3_anova": {
            "groups": group_stats, "f": float(f_stat), "p_value": float(p_anova),
            "df_between": df_between, "df_within": df_within,
            "ss_between": float(ss_between), "ss_within": float(ss_within),
            "ss_total": ss_total, "ms_between": float(ms_between),
            "ms_within": float(ms_within), "eta_squared": float(eta2),
            "levene_stat": float(levene.statistic), "levene_p": float(levene.pvalue),
            "tukey": tukey_rows,
        },
        "rq4_chi_square": {
            "contingency": {str(i): {str(j): int(contingency.loc[i, j]) for j in contingency.columns}
                            for i in contingency.index},
            "expected": {str(i): {str(j): float(expected[list(contingency.index).index(i),
                            list(contingency.columns).index(j)]) for j in contingency.columns}
                         for i in contingency.index},
            "chi2": float(chi2), "df": int(dof_chi), "p_value": float(p_chi),
            "critical": float(stats.chi2.ppf(.95, dof_chi)),
            "cramers_v": float(cramers_v),
            "min_expected": float(expected.min()),
            "cells_expected_below_5": int((expected < 5).sum()),
        },
        "rq5_regression": {
            "correlations": correlations, "coefficients": coef_rows,
            "r_squared": float(model.rsquared), "adj_r_squared": float(model.rsquared_adj),
            "f": float(model.fvalue), "f_p_value": float(model.f_pvalue),
            "df_model": int(model.df_model), "df_resid": int(model.df_resid),
            "residual_se": float(math.sqrt(model.mse_resid)),
            "aic": float(model.aic), "bic": float(model.bic), "vif": vif,
            "residual_shapiro_w": float(stats.shapiro(resid).statistic),
            "residual_shapiro_p": float(stats.shapiro(resid).pvalue),
            "breusch_pagan_lm": float(bp[0]), "breusch_pagan_p": float(bp[1]),
        },
    }


def make_charts(clean: pd.DataFrame, sample: pd.DataFrame):
    plt.rcParams.update({"figure.dpi": 160, "savefig.dpi": 160, "font.size": 10})
    colors = ["#2563eb", "#0f766e", "#f59e0b", "#dc2626", "#7c3aed", "#475569"]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    axes[0].hist(sample["avg_sleep_hours_weekday"], bins=18, color=colors[0], edgecolor="white")
    axes[0].axvline(7, color=colors[3], linestyle="--", label="7 jam")
    axes[0].axvline(sample["avg_sleep_hours_weekday"].mean(), color=colors[1], label="Rata-rata sampel")
    axes[0].set(title="Histogram durasi tidur weekday", xlabel="Jam", ylabel="Frekuensi")
    axes[0].legend()
    axes[1].hist(sample["cgpa"], bins=18, color=colors[1], edgecolor="white")
    axes[1].axvline(sample["cgpa"].mean(), color=colors[3], linestyle="--", label="Rata-rata sampel")
    axes[1].set(title="Histogram CGPA", xlabel="CGPA", ylabel="Frekuensi")
    axes[1].legend()
    fig.tight_layout(); fig.savefig(CHART_DIR / "01_histogram_tidur_cgpa.png"); plt.close(fig)

    order = ["Early Bird", "Intermediate", "Night Owl"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    axes[0].boxplot([sample.loc[sample.chronotype == x, "avg_sleep_hours_weekday"] for x in order],
                    labels=order, patch_artist=True)
    axes[0].axhline(7, color=colors[3], linestyle="--")
    axes[0].set(title="Durasi tidur weekday menurut chronotype", ylabel="Jam")
    axes[1].boxplot([sample.loc[sample.chronotype == x, "cgpa"] for x in order],
                    labels=order, patch_artist=True)
    axes[1].set(title="CGPA menurut chronotype", ylabel="CGPA")
    for ax in axes:
        ax.tick_params(axis="x", rotation=18)
    fig.tight_layout(); fig.savefig(CHART_DIR / "02_boxplot_chronotype.png"); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    chrono = sample["chronotype"].value_counts().reindex(order)
    axes[0].pie(chrono, labels=chrono.index, autopct="%1.1f%%", colors=colors[:3], startangle=90)
    axes[0].set_title("Komposisi chronotype sampel")
    device = sample["primary_device"].value_counts()
    axes[1].bar(device.index, device.values, color=colors[:len(device)])
    axes[1].set(title="Perangkat utama", ylabel="Frekuensi")
    fig.tight_layout(); fig.savefig(CHART_DIR / "03_pie_bar_kategorik.png"); plt.close(fig)

    yearly = sample.groupby("year_of_study").agg(
        sleep=("avg_sleep_hours_weekday", "mean"), cgpa=("cgpa", "mean"),
        screen=("daily_screen_time_hours", "mean")).reset_index()
    fig, ax1 = plt.subplots(figsize=(9, 4.4))
    ax1.plot(yearly.year_of_study, yearly.sleep, marker="o", label="Tidur weekday (jam)", color=colors[0])
    ax1.plot(yearly.year_of_study, yearly.screen, marker="s", label="Screen time (jam)", color=colors[2])
    ax1.set(xlabel="Tahun studi", ylabel="Rata-rata jam", title="Rata-rata tidur, screen time, dan CGPA menurut tahun studi")
    ax2 = ax1.twinx()
    ax2.plot(yearly.year_of_study, yearly.cgpa, marker="^", label="CGPA", color=colors[1])
    ax2.set_ylabel("Rata-rata CGPA")
    lines = ax1.get_lines() + ax2.get_lines()
    ax1.legend(lines, [x.get_label() for x in lines], loc="best")
    fig.tight_layout(); fig.savefig(CHART_DIR / "04_line_graph_tahun_studi.png"); plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True)
    for ax, col, title in zip(
        axes,
        ["avg_sleep_hours_weekday", "daily_screen_time_hours", "weekly_study_hours"],
        ["Tidur weekday vs CGPA", "Screen time vs CGPA", "Jam belajar vs CGPA"],
    ):
        ax.scatter(sample[col], sample["cgpa"], s=22, alpha=.65, color=colors[0])
        coef = np.polyfit(sample[col], sample["cgpa"], 1)
        xs = np.linspace(sample[col].min(), sample[col].max(), 100)
        ax.plot(xs, np.polyval(coef, xs), color=colors[3], linewidth=2)
        ax.set(title=title, xlabel=LABELS[col], ylabel="CGPA")
    fig.tight_layout(); fig.savefig(CHART_DIR / "05_scatter_cgpa.png"); plt.close(fig)

    heat_cols = ["avg_sleep_hours_weekday", "daily_screen_time_hours",
                 "pre_sleep_screen_time_min", "sleep_quality_score",
                 "weekly_study_hours", "class_attendance_percent",
                 "energy_level", "concentration_difficulty", "cgpa"]
    corr = sample[heat_cols].corr(method="pearson")
    fig, ax = plt.subplots(figsize=(10, 8))
    image = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    short = ["Tidur weekday", "Screen time", "Screen sblm tidur", "Kualitas tidur",
             "Jam belajar", "Kehadiran", "Energi", "Sulit konsentrasi", "CGPA"]
    ax.set_xticks(range(len(heat_cols)), short, rotation=35, ha="right")
    ax.set_yticks(range(len(heat_cols)), [LABELS[c] for c in heat_cols])
    for i in range(len(heat_cols)):
        for j in range(len(heat_cols)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=8)
    ax.set_title("Heatmap korelasi Pearson variabel terpilih (sampel)")
    fig.colorbar(image, ax=ax, shrink=.85)
    fig.tight_layout(); fig.savefig(CHART_DIR / "06_heatmap_korelasi.png"); plt.close(fig)

    # Bukti EDA populasi bersih untuk motivasi rumusan masalah.
    eda = clean.groupby("chronotype").agg(
        n=("student_id", "count"), sleep=("avg_sleep_hours_weekday", "mean"),
        quality=("sleep_quality_score", "mean"), cgpa=("cgpa", "mean"),
        screen=("daily_screen_time_hours", "mean")).reindex(order)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.3))
    axes[0].bar(eda.index, eda.sleep, color=colors[:3])
    axes[0].axhline(7, color=colors[3], linestyle="--", label="7 jam")
    axes[0].set(title="EDA populasi: rata-rata tidur weekday", ylabel="Jam")
    axes[0].legend()
    axes[1].bar(eda.index, eda.cgpa, color=colors[:3])
    axes[1].set(title="EDA populasi: rata-rata CGPA", ylabel="CGPA")
    for ax in axes:
        ax.tick_params(axis="x", rotation=18)
    fig.tight_layout(); fig.savefig(CHART_DIR / "07_eda_populasi_chronotype.png"); plt.close(fig)
    return eda.reset_index().to_dict("records")


def main():
    raw = pd.read_csv(RAW_PATH)
    clean, audit = clean_data(raw)
    assert clean.isna().sum().sum() == 0
    N = len(clean)
    e = .05
    n_exact = N / (1 + N * e**2)
    n = math.ceil(n_exact)
    sample, sampling = stratified_sample(clean, n)
    assert len(sample) == n
    results = analyses(sample)
    eda_population = make_charts(clean, sample)
    output = {
        "audit": audit, "N": N, "slovin_e": e, "n_exact": n_exact, "n": n,
        "sampling": sampling, "normality_population": normality(clean),
        "eda_population_chronotype": eda_population,
        "descriptive_numeric_sample": descriptive_numeric(sample),
        "descriptive_categorical_sample": descriptive_categorical(sample),
        "results": results,
        "population_key_means": {
            c: float(clean[c].mean()) for c in
            ["avg_sleep_hours_weekday", "daily_screen_time_hours", "sleep_quality_score", "cgpa"]
        },
        "population_sleep_below_7": {
            "count": int((clean.avg_sleep_hours_weekday < 7).sum()),
            "percent": float((clean.avg_sleep_hours_weekday < 7).mean() * 100),
        },
    }
    clean.to_csv(BASE / "dataset_hasil_cleansing.csv", index=False)
    sample.to_csv(BASE / "sampel_slovin_stratified.csv", index=False)
    (BASE / "hasil_analisis.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "N": N, "n_exact": n_exact, "n": n,
        "missing_after": int(clean.isna().sum().sum()),
        "allocation": sampling["allocation"],
        "rq1": results["rq1_mean"], "rq2": results["rq2_proportion"],
        "rq3_p": results["rq3_anova"]["p_value"],
        "rq4": {k: results["rq4_chi_square"][k] for k in
                ["chi2", "df", "p_value", "cramers_v", "min_expected"]},
        "rq5": {k: results["rq5_regression"][k] for k in
                ["r_squared", "adj_r_squared", "f_p_value"]},
    }, indent=2))


if __name__ == "__main__":
    main()
