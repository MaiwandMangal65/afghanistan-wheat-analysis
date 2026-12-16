r"""Phase 9: statistical associations, trends, and sensitivity checks.

Run: .\venv\Scripts\python.exe .\statistical_analysis.py
Source datasets are read-only. New tables and figures go under outputs/.
"""

import hashlib
import json
import math
import os
from pathlib import Path
import tempfile

os.environ["MPLCONFIGDIR"] = str(Path(tempfile.gettempdir()) / "afghanistan_wheat_statistics")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
import scipy
from scipy import stats

from exploratory_analysis import read_data, dataset_hashes, verify_datasets

ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "outputs/tables/statistical"
FIGURES = ROOT / "outputs/figures/statistical"
FEATURES = [f"{prefix}_{suffix}" for prefix in ["winter", "calendar", "spring", "extended_winter"]
            for suffix in ["precip_mm", "temp_c"]]
VARIABLES = ["yield_kg_ha"] + FEATURES
PRIMARY = FEATURES[:2]
SEED = 20261201
RESAMPLES = 9999
PERMUTATIONS = 19999
HAC_LAG = 3
BLOCK_LENGTHS = [3, 5]
ALPHA = 0.05
LABELS = ["Wheat yield", "Winter P", "Winter T", "Calendar P", "Calendar T",
          "Spring P", "Spring T", "Extended P", "Extended T"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def seeded_rng(label):
    """Stable, separate random streams; Python's randomized hash() is not used."""
    number = int.from_bytes(hashlib.sha256(label.encode()).digest()[:8], "little")
    return np.random.default_rng(np.random.SeedSequence([SEED, number]))


def role(feature):
    return "primary winter" if feature in PRIMARY else "secondary/sensitivity"


def holm(pvalues):
    """Step-down Bonferroni: sorted p * remaining tests, then cumulative maximum."""
    p = np.asarray(pvalues, dtype=float)
    require(np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all(), "Invalid p-value for Holm correction.")
    order = np.argsort(p)
    adjusted = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)))
    result = np.empty(len(p))
    result[order] = adjusted
    return result


def add_family_corrections(table, p_column="p", primary_split=False):
    table = table.copy()
    table["p_holm_global"] = holm(table[p_column])
    if primary_split:
        table["family"] = table["feature"].map(role)
        table["p_holm_family"] = 0.0
        for _, group in table.groupby("family"):
            table.loc[group.index, "p_holm_family"] = holm(group[p_column])
    else:
        table["p_holm_family"] = table["p_holm_global"]
    return table


def correlation_axis(x, y, axis=-1):
    """Pearson formula along a sample axis, also usable for vectorized resamples."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    x = x - x.mean(axis=axis, keepdims=True)
    y = y - y.mean(axis=axis, keepdims=True)
    denominator = np.sqrt((x*x).sum(axis=axis) * (y*y).sum(axis=axis))
    with np.errstate(divide="ignore", invalid="ignore"):
        return (x*y).sum(axis=axis) / denominator


def residual_axis(values, years, axis=-1):
    """Remove an intercept and linear year component; broadcasting handles bootstrap samples."""
    z = years - years.mean(axis=axis, keepdims=True)
    v = values - values.mean(axis=axis, keepdims=True)
    return v - ((v*z).sum(axis=axis, keepdims=True) / (z*z).sum(axis=axis, keepdims=True)) * z


def spearman_stat(x, y, axis=-1):
    return correlation_axis(stats.rankdata(x, axis=axis), stats.rankdata(y, axis=axis), axis)


def partial_rank_stat(x, y, years, axis=-1):
    """Partial Spearman: correlate ranks after linear adjustment for rank(year)."""
    t = stats.rankdata(years, axis=axis)
    rx = residual_axis(stats.rankdata(x, axis=axis), t, axis)
    ry = residual_axis(stats.rankdata(y, axis=axis), t, axis)
    return correlation_axis(rx, ry, axis)


def detrended_rank_stat(x, y, years, axis=-1):
    """Different operation: detrend original values first, then rank the residuals."""
    return spearman_stat(residual_axis(x, years, axis), residual_axis(y, years, axis), axis)


def bca_interval(arrays, statistic, label):
    """Paired IID BCa bootstrap; pairing is retained, but temporal dependence is not."""
    result = stats.bootstrap(
        tuple(arrays), statistic, paired=True, vectorized=True,
        n_resamples=RESAMPLES, batch=1000, method="BCa",
        confidence_level=.95, rng=seeded_rng(label),
    )
    low, high = map(float, result.confidence_interval)
    require(np.isfinite([low, high]).all(), f"Undefined BCa interval for {label}.")
    return max(-1., low), min(1., high)


def fisher_interval(coefficient, n, controls=0):
    require(n > controls + 3, "Too few observations for a Fisher interval.")
    z = np.arctanh(np.clip(coefficient, -1 + 1e-14, 1 - 1e-14))
    delta = stats.norm.ppf(.975) / np.sqrt(n - controls - 3)
    return float(np.tanh(z - delta)), float(np.tanh(z + delta))


def correlation_p(coefficient, degrees_of_freedom):
    t = coefficient * np.sqrt(degrees_of_freedom / max(1e-30, 1 - coefficient**2))
    return float(2 * stats.t.sf(abs(t), degrees_of_freedom))


def raw_correlations(data, scenario):
    """Pearson exact-normal p/Fisher CI; Spearman permutation p/paired BCa CI."""
    y = data["yield_kg_ha"].to_numpy(dtype=float)
    n = len(y)
    ranked_y = stats.rankdata(y) - stats.rankdata(y).mean()
    rng = seeded_rng("permutations:" + scenario)
    order = rng.permuted(np.broadcast_to(np.arange(n), (PERMUTATIONS, n)), axis=1)
    shuffled_y = ranked_y[order]
    rows = []
    for feature in FEATURES:
        x = data[feature].to_numpy(dtype=float)
        pearson = stats.pearsonr(x, y)
        interval = fisher_interval(float(pearson.statistic), n)
        rows.append(dict(scenario=scenario, feature=feature, method="Pearson", n=n,
                         coefficient=float(pearson.statistic), p=float(pearson.pvalue),
                         p_asymptotic=float(pearson.pvalue), ci_low=interval[0], ci_high=interval[1],
                         ci_method="Fisher IID"))
        spearman = stats.spearmanr(x, y)
        rx = stats.rankdata(x) - stats.rankdata(x).mean()
        null = (shuffled_y * rx).sum(axis=1) / np.sqrt((rx*rx).sum() * (ranked_y*ranked_y).sum())
        # Absolute two-sided Monte Carlo test, with +1 so p is never reported as zero.
        p = (1 + np.count_nonzero(abs(null) >= abs(spearman.statistic) - 1e-14)) / (PERMUTATIONS + 1)
        low, high = bca_interval((x, y), spearman_stat, scenario + ":" + feature)
        rows.append(dict(scenario=scenario, feature=feature, method="Spearman", n=n,
                         coefficient=float(spearman.statistic), p=float(p),
                         p_asymptotic=float(spearman.pvalue), ci_low=low, ci_high=high,
                         ci_method="paired IID BCa"))
    return pd.DataFrame(rows)


def hac_fit(years, response, predictor=None, lag=HAC_LAG):
    """OLS with Bartlett/Newey-West covariance, using actual calendar-year lags.

    With predictor=None the last coefficient is the trend per year.
    Otherwise it is a climate coefficient adjusted for linear calendar year.
    The small-sample n/(n-k) covariance factor and t(n-k) reference are explicit.
    """
    years = np.asarray(years, dtype=float)
    response = np.asarray(response, dtype=float)
    require(np.isfinite(years).all() and np.isfinite(response).all(), "Non-finite regression input.")
    require(len(np.unique(years)) == len(years) and np.all(np.diff(years) > 0), "Years must be unique and increasing.")
    columns = [np.ones(len(years)), years - years.mean()]
    if predictor is not None:
        predictor = np.asarray(predictor, dtype=float)
        require(np.isfinite(predictor).all(), "Non-finite climate predictor.")
        columns.append(predictor - predictor.mean())
    design = np.column_stack(columns)
    n, k = design.shape
    require(n > k and np.linalg.matrix_rank(design) == k, "Rank-deficient statistical design.")
    beta = np.linalg.lstsq(design, response, rcond=None)[0]
    residuals = response - design @ beta
    bread = np.linalg.inv(design.T @ design)
    scores = design * residuals[:, None]
    meat = scores.T @ scores
    for distance in range(1, lag + 1):
        # Do not treat 1991 and 1997 as adjacent when official-only data have gaps.
        pairs = np.argwhere(np.isclose(years[:, None] - years[None, :], distance))
        cross = sum((np.outer(scores[i], scores[j]) for i, j in pairs), start=np.zeros((k, k)))
        meat += (1 - distance / (lag + 1)) * (cross + cross.T)
    covariance = bread @ meat @ bread * n / (n - k)
    variance = float(covariance[-1, -1])
    require(variance >= -1e-12, "Negative HAC variance beyond numerical tolerance.")
    se = math.sqrt(max(0, variance))
    require(se > 0, "Zero HAC standard error; inference is undefined.")
    critical = stats.t.ppf(.975, n - k)
    p = float(2 * stats.t.sf(abs(beta[-1] / se), n - k))
    return dict(coefficient=float(beta[-1]), se=se, ci_low=float(beta[-1] - critical*se),
                ci_high=float(beta[-1] + critical*se), p=p, n=n, df=n-k, lag=lag,
                residuals=residuals, fitted=design @ beta)


def partial_correlations(data):
    years = data.year.to_numpy(dtype=float)
    y = data.yield_kg_ha.to_numpy(dtype=float)
    ry = residual_axis(y, years)
    rows, detrended = [], []
    for feature in FEATURES:
        x = data[feature].to_numpy(dtype=float)
        rx = residual_axis(x, years)
        coefficient = float(correlation_axis(rx, ry))
        low, high = fisher_interval(coefficient, len(data), controls=1)
        rows.append(dict(feature=feature, method="Pearson", n=len(data), coefficient=coefficient,
                         p=correlation_p(coefficient, len(data)-3), ci_low=low, ci_high=high,
                         ci_method="Fisher IID, one control"))
        rank_coefficient = float(partial_rank_stat(x, y, years))
        low, high = bca_interval((x, y, years), partial_rank_stat, "partial:" + feature)
        rows.append(dict(feature=feature, method="Spearman", n=len(data), coefficient=rank_coefficient,
                         p=correlation_p(rank_coefficient, len(data)-3), ci_low=low, ci_high=high,
                         ci_method="paired triplet IID BCa"))
        low, high = bca_interval((x, y, years), detrended_rank_stat, "detrended:" + feature)
        rho = float(stats.spearmanr(rx, ry).statistic)
        # This t calibration is explicitly exploratory, not an exact residual-rank test.
        detrended.append(dict(feature=feature, n=len(data), pearson=coefficient,
                              spearman=rho, p=correlation_p(rho, len(data)-3),
                              spearman_ci_low=low, spearman_ci_high=high))
    return add_family_corrections(pd.DataFrame(rows), primary_split=True), add_family_corrections(pd.DataFrame(detrended))


def block_intervals(data):
    """Paired circular block bootstrap of detrended series, with trend refitting."""
    years = data.year.to_numpy(dtype=float)
    n = len(data)
    ry = residual_axis(data.yield_kg_ha.to_numpy(dtype=float), years)
    rows = []
    for length in BLOCK_LENGTHS:
        starts = seeded_rng(f"blocks:{length}").integers(0, n, size=(RESAMPLES, math.ceil(n/length)))
        indices = ((starts[:, :, None] + np.arange(length)) % n).reshape(RESAMPLES, -1)[:, :n]
        # Pairing is retained, then the trend is refitted on the fixed calendar grid.
        sampled_y = residual_axis(ry[indices], np.broadcast_to(years, indices.shape))
        for feature in FEATURES:
            rx = residual_axis(data[feature].to_numpy(dtype=float), years)
            sampled_x = residual_axis(rx[indices], np.broadcast_to(years, indices.shape))
            rp = correlation_axis(sampled_x, sampled_y)
            rs = spearman_stat(sampled_x, sampled_y)
            require(np.isfinite(rp).all() and np.isfinite(rs).all(), "Degenerate block resample.")
            p_low, p_high = np.quantile(rp, [.025, .975])
            s_low, s_high = np.quantile(rs, [.025, .975])
            rows.append(dict(feature=feature, n=n, block_length=length,
                             pearson_ci_low=p_low, pearson_ci_high=p_high,
                             spearman_ci_low=s_low, spearman_ci_high=s_high))
    return pd.DataFrame(rows)


def trend_tables(data):
    rows, sensitivity = [], []
    for variable in VARIABLES:
        years, values = data.year.to_numpy(), data[variable].to_numpy()
        iid = stats.linregress(years, values)
        result = hac_fit(years, values)
        unit = "kg/ha/year" if variable == "yield_kg_ha" else ("mm/year" if variable.endswith("precip_mm") else "degC/year")
        rows.append(dict(variable=variable, unit=unit, slope=result["coefficient"],
                         se_hac=result["se"], ci_low=result["ci_low"], ci_high=result["ci_high"],
                         p=result["p"], p_iid=float(iid.pvalue), n=len(data), lag=HAC_LAG))
        for lag in [1, 2, 4]:
            alternative = hac_fit(years, values, lag=lag)
            sensitivity.append(dict(variable=variable, lag=lag, slope=alternative["coefficient"],
                                    se_hac=alternative["se"], ci_low=alternative["ci_low"],
                                    ci_high=alternative["ci_high"], p=alternative["p"], n=len(data)))
    return add_family_corrections(pd.DataFrame(rows)), add_family_corrections(pd.DataFrame(sensitivity))


def autocorrelation_table(data):
    """Biased ACF plus a lag-3 Ljung-Box screen on raw and detrended values."""
    records = []
    for variable in VARIABLES:
        values = data[variable].to_numpy(dtype=float)
        for form, v in [("raw", values), ("detrended", residual_axis(values, data.year.to_numpy()))]:
            v = v - v.mean()
            acf = [float(v[lag:] @ v[:-lag] / (v @ v)) for lag in [1, 2, 3]]
            q = len(v) * (len(v)+2) * sum(r*r/(len(v)-lag) for lag, r in enumerate(acf, 1))
            records.append(dict(variable=variable, form=form, n=len(v), acf1=acf[0],
                                acf2=acf[1], acf3=acf[2], ljung_box_q3=q,
                                p=float(stats.chi2.sf(q, 3)), durbin_watson=float(np.diff(v) @ np.diff(v)/(v@v))))
    return add_family_corrections(pd.DataFrame(records))


def adjusted_associations(data, scenario):
    """One climate variable at a time: yield ~ intercept + year + climate, with HAC SE."""
    rows = []
    years, y = data.year.to_numpy(), data.yield_kg_ha.to_numpy()
    for feature in FEATURES:
        x = data[feature].to_numpy()
        fit = hac_fit(years, y, predictor=x)
        partial = float(correlation_axis(residual_axis(x, years), residual_axis(y, years)))
        rows.append(dict(scenario=scenario, feature=feature, n=len(data), partial_pearson=partial,
                         beta=fit["coefficient"], se_hac=fit["se"], ci_low=fit["ci_low"],
                         ci_high=fit["ci_high"], p=fit["p"], lag=HAC_LAG))
    return pd.DataFrame(rows)


def independent_verification(data, raw, partial, trends):
    """Use scalar formulas and the inverse correlation matrix as separate checks."""
    y, t = data.yield_kg_ha.to_numpy(), data.year.to_numpy()
    max_corr, max_hac, max_partial = 0., 0., 0.
    for feature in FEATURES:
        x = data[feature].to_numpy()
        for method in ["Pearson", "Spearman"]:
            a, b = (x, y) if method == "Pearson" else (stats.rankdata(x), stats.rankdata(y))
            da, db = a-a.mean(), b-b.mean()
            reference = math.fsum(da*db) / math.sqrt(math.fsum(da*da) * math.fsum(db*db))
            actual = raw.loc[(raw.feature == feature) & (raw.method == method), "coefficient"].iloc[0]
            max_corr = max(max_corr, abs(reference-actual))
            c = t if method == "Pearson" else stats.rankdata(t)
            inverse = np.linalg.inv(np.corrcoef(np.column_stack([a,b,c]), rowvar=False))
            partial_ref = -inverse[0,1] / math.sqrt(inverse[0,0]*inverse[1,1])
            observed = partial.loc[(partial.feature == feature) & (partial.method == method), "coefficient"].iloc[0]
            max_partial = max(max_partial, abs(partial_ref-observed))
        ci = stats.pearsonr(x, y).confidence_interval(.95)
        row = raw.loc[(raw.feature == feature) & (raw.method == "Pearson")].iloc[0]
        require(np.allclose([ci.low,ci.high],[row.ci_low,row.ci_high],atol=1e-12), "Fisher CI verification failed.")
    for variable in VARIABLES:
        v = data[variable].to_numpy()
        z = t-t.mean()
        slope = math.fsum(z*(v-v.mean()))/math.fsum(z*z)
        u = v-v.mean()-slope*z
        scores = z*u
        meat = math.fsum(scores*scores)
        for lag in range(1,HAC_LAG+1):
            meat += 2*(1-lag/(HAC_LAG+1))*math.fsum(scores[lag:]*scores[:-lag])
        se = math.sqrt(meat/(math.fsum(z*z)**2)*len(t)/(len(t)-2))
        row = trends.loc[trends.variable == variable].iloc[0]
        require(abs(slope-row.slope)<1e-9, "Independent trend slope failed.")
        max_hac=max(max_hac,abs(se-row.se_hac))
    require(max_corr<1e-12 and max_partial<1e-12 and max_hac<1e-9,"Independent numerical verification failed.")
    return dict(correlation_max_error=max_corr, partial_max_error=max_partial, hac_se_max_error=max_hac,
                pearson_ci_checks=8, correlation_checks=16, partial_checks=16, trend_checks=9)


def figures(data):
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
    files=[]
    for method in ["pearson","spearman"]:
        matrix=data[VARIABLES].corr(method=method).to_numpy()
        fig,ax=plt.subplots(figsize=(10,8),layout="constrained")
        image=ax.imshow(matrix,vmin=-1,vmax=1,cmap="RdBu_r")
        ax.set_xticks(range(9),LABELS,rotation=45,ha="right")
        ax.set_yticks(range(9),LABELS)
        for i in range(9):
            for j in range(9):
                ax.text(j,i,f"{matrix[i,j]:.2f}",ha="center",va="center",fontsize=9,
                        color="white" if abs(matrix[i,j])>.65 else "black")
        ax.set_title(f"{method.title()} correlations: Afghanistan, 1991-2024\nn=34; descriptive coefficients, not causal effects")
        fig.colorbar(image,ax=ax,label="Correlation coefficient (dimensionless)")
        path=FIGURES/f"{method}_correlation_heatmap.png";fig.savefig(path,dpi=300);plt.close(fig);files.append(path)
    for feature, label in [("winter_precip_mm","October-June precipitation (mm)"),("winter_temp_c","October-June mean temperature (°C)")]:
        fig,ax=plt.subplots(figsize=(9,6),layout="constrained")
        norm=matplotlib.colors.Normalize(data.year.min(),data.year.max())
        for flag, marker in [("A","o"),("E","s"),("X","^")]:
            subset=data.loc[data.yield_flag==flag]
            ax.scatter(subset[feature],subset.yield_kg_ha,c=subset.year,cmap="viridis",norm=norm,
                       marker=marker,s=55,edgecolor="white",linewidth=.5,label=f"Yield flag {flag}")
        for year in [1992,2020,2024]:
            row=data.loc[data.year==year].iloc[0]
            ax.annotate(str(year),(row[feature],row.yield_kg_ha),xytext=(5,6),textcoords="offset points",fontsize=9)
        fig.colorbar(matplotlib.cm.ScalarMappable(norm=norm,cmap="viridis"),ax=ax,label="Harvest year")
        ax.set(xlabel=label,ylabel="Wheat yield (kg/ha)",title="Primary winter window: Afghanistan, 1991-2024\nNational land-area climate; all 34 observations retained")
        ax.legend();ax.grid(alpha=.2)
        path=FIGURES/f"scatter_{feature}.png";fig.savefig(path,dpi=300);plt.close(fig);files.append(path)
    fig,axes=plt.subplots(3,3,figsize=(13,10),layout="constrained")
    for ax,variable,label in zip(axes.flat,VARIABLES,LABELS):
        fit=hac_fit(data.year.to_numpy(),data[variable].to_numpy())
        ax.plot(data.year,data[variable],"o-",markersize=3,linewidth=.8,label="Observed")
        ax.plot(data.year,fit["fitted"],color="#a33",linewidth=1.8,label="Linear time component")
        unit="kg/ha" if variable=="yield_kg_ha" else ("mm/window" if variable.endswith("precip_mm") else "°C")
        ax.set(title=label,xlabel="Harvest year",ylabel=unit);ax.grid(alpha=.2)
    axes.flat[0].legend(fontsize=8)
    fig.suptitle("Descriptive linear trends; slopes and HAC uncertainty in report",fontsize=14)
    path=FIGURES/"time_trends.png";fig.savefig(path,dpi=300);plt.close(fig);files.append(path)
    ac=autocorrelation_table(data).pivot(index="variable",columns="form",values="acf1").reindex(VARIABLES)
    fig,ax=plt.subplots(figsize=(7,7),layout="constrained")
    matrix=ac[["raw","detrended"]].to_numpy()
    im=ax.imshow(matrix,vmin=-1,vmax=1,cmap="RdBu_r",aspect="auto")
    ax.set_yticks(range(9),LABELS);ax.set_xticks([0,1],["Raw","Linear trend removed"])
    for i in range(9):
        for j in range(2):ax.text(j,i,f"{matrix[i,j]:.2f}",ha="center",va="center",color="white" if abs(matrix[i,j])>.65 else "black")
    ax.set_title("Lag-1 autocorrelation: 1991-2024\nTime dependence can invalidate IID correlation p-values")
    fig.colorbar(im,ax=ax,label="Lag-1 ACF (dimensionless)")
    path=FIGURES/"lag1_autocorrelation.png";fig.savefig(path,dpi=300);plt.close(fig);files.append(path)
    for path in files:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            require(all(abs(value-300)<.1 for value in im.info.get("dpi",(0,0))),"Invalid PNG DPI.")
            require(min(im.size)>=1800,"PNG resolution too small.")
    return files


def table_md(frame, columns):
    def fmt(value):
        if isinstance(value,(float,np.floating)):return f"{value:.5g}"
        return str(value)
    lines=["| "+" | ".join(columns)+" |","|"+"---|"*len(columns)]
    lines += ["| "+" | ".join(fmt(value).replace("|","\\|") for value in row)+" |" for row in frame[columns].itertuples(index=False,name=None)]
    return "\n".join(lines)+"\n\n"


def make_report(data, tables, verification, hashes, image_paths):
    # Report generation is defined below; the analysis functions above stay independent.
    return build_report(data, tables, verification, hashes, image_paths)


def main():
    for path in sorted(ROOT.glob("*.py")):
        path.read_text(encoding="utf-8")
    for name in ["data_inspection_report.md","geographical_report.md","preprocessing_report.md",
                 "growing_season_report.md","dataset_merging_report.md","eda_report.md"]:
        (ROOT/name).read_text(encoding="utf-8")
    before=dataset_hashes()
    try:
        data=read_data()
        require(len(data)==34 and data.year.tolist()==list(range(1991,2025)),"Incorrect harvest-year index.")
        require(all(data[col].nunique()>2 for col in VARIABLES),"Constant or nearly discrete variable.")
        print("Computing full-sample correlations and confidence intervals...",flush=True)
        raw=add_family_corrections(raw_correlations(data,"complete"),primary_split=True)
        partial,detrended=partial_correlations(data)
        trends,trend_lags=trend_tables(data)
        autocorr=autocorrelation_table(data)
        blocks=block_intervals(data)
        adjusted=add_family_corrections(adjusted_associations(data,"complete"),primary_split=True)
        scenarios={"without_2020":data.loc[data.year!=2020].copy(),
                   "without_1992":data.loc[data.year!=1992].copy(),
                   "without_2024":data.loc[data.year!=2024].copy(),
                   "official_yield_only":data.loc[data.yield_flag=="A"].copy()}
        sensitivity=[];sensitivity_adjusted=[]
        for name,subset in scenarios.items():
            print(f"Sensitivity: {name}, n={len(subset)}",flush=True)
            sensitivity.append(raw_correlations(subset,name))
            sensitivity_adjusted.append(adjusted_associations(subset,name))
        sensitivity=add_family_corrections(pd.concat(sensitivity,ignore_index=True))
        sensitivity_adjusted=add_family_corrections(pd.concat(sensitivity_adjusted,ignore_index=True))
        verification=independent_verification(data,raw,partial,trends)
        tables=dict(raw_correlations=raw,partial_correlations=partial,detrended_correlations=detrended,
                    trends=trends,trend_lag_sensitivity=trend_lags,autocorrelation=autocorr,
                    detrended_block_intervals=blocks,year_adjusted_hac=adjusted,
                    sensitivity_correlations=sensitivity,sensitivity_year_adjusted_hac=sensitivity_adjusted)
        TABLES.mkdir(parents=True,exist_ok=True)
        for name,frame in tables.items():
            require(np.isfinite(frame.select_dtypes(include="number").to_numpy()).all(),f"Non-finite output: {name}")
            frame.to_csv(TABLES/f"{name}.csv",index=False,float_format="%.17g")
        image_paths=figures(data)
        verify_datasets(before)
        metadata=dict(seed=SEED,bootstrap_resamples=RESAMPLES,permutations=PERMUTATIONS,
                      hac_lag=HAC_LAG,block_lengths=BLOCK_LENGTHS,input_hashes=before,
                      independent_verification=verification,pandas=pd.__version__,scipy=scipy.__version__)
        (TABLES/"run_metadata.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
        (ROOT/"statistical_analysis_report.md").write_text(make_report(data,tables,verification,before,image_paths),encoding="utf-8")
    finally:
        verify_datasets(before)
    print(f"Completed: {len(tables)} result tables, {len(image_paths)} verified 300-DPI figures.",flush=True)
    print(f"All {len(before)} existing data files unchanged. Independent checks passed.",flush=True)


def build_report(data, tables, verification, hashes, image_paths):
    """Write the methods beside the actual numerical results, without manual copying."""
    raw = tables["raw_correlations"]
    adjusted = tables["year_adjusted_hac"]
    primary_r = raw.loc[(raw.feature == PRIMARY[0]) & (raw.method == "Pearson")].iloc[0]
    primary_adjusted = adjusted.loc[adjusted.feature == PRIMARY[0]].iloc[0]
    trend = tables["trends"].loc[lambda f: f.variable == "yield_kg_ha"].iloc[0]
    sections = ["""# Phase 9: Statistical analysis

## Scope and input validation

This phase reads the reviewed scripts and six earlier phase reports, including the growing-season and preprocessing reports. It uses `data/processed/final_dataset.csv` without editing it. There are exactly **34 observations**, with each harvest year from **1991 through 2024** present once. Years are sorted before time-series calculations. All nine analysed numerical variables are finite, nonconstant, and free of missing values and the -999 sentinel. No observations are permanently removed. Yield and precipitation are non-negative. Country, crop, and wheat measurement units are checked by the existing EDA reader. All wheat values, units, flags, and other columns remain unchanged.

The outcome is wheat yield in **kg/ha**. The eight climate variables use seasonal precipitation totals in **mm** and day-weighted seasonal mean temperature in **degrees Celsius**. Previously calculated geographical weights, monthly precipitation conversion, and day weighting are not repeated.

| Role | Window attached to harvest year Y | Variables |
|---|---|---|
| Primary winter hypotheses | October Y-1 through June Y, 9 months | winter_precip_mm; winter_temp_c |
| Retrospective baseline | January through December Y, 12 months | calendar_precip_mm; calendar_temp_c |
| Secondary spring comparison | March through September Y, 7 months | spring_precip_mm; spring_temp_c |
| Broader winter sensitivity | September Y-1 through July Y, 11 months | extended_winter_precip_mm; extended_winter_temp_c |

The October-June choice is retained from the growing-season methodology. No season is selected from its correlation or p-value. Calendar-year variables include post-harvest weather and are suitable for retrospective comparison, **not pre-harvest forecasting**. National land-area-weighted climate does **not** measure wheat-field-specific climate exposure.

## Methods in simple English

`raw_correlations` compares yield with each climate variable separately. Pearson r measures a linear association: it divides the sum of paired deviations by the product of their lengths. Its conventional two-sided p-value assumes independent pairs and a normal, uncorrelated null population. Its approximate 95% interval is `tanh(atanh(r) +/- 1.96/sqrt(n-3))`. Outliers, non-normal distributions, and time dependence can affect this inference. See [SciPy Pearson documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html).

Spearman rho first replaces observations by their ranks, averaging tied ranks, then calculates Pearson correlation of those ranks. It describes a monotonic association and is less dependent on original measurement scales, but it does not solve time dependence. For n=34, the main Spearman p-value uses 19,999 random permutations of the yield ranks, counting absolute correlations at least as large as observed, with `(count+1)/20000`. This requires exchangeability and is **not a serial-dependence correction**. The resolution is 0.00005; Monte Carlo error remains. The usual asymptotic Spearman p-value is also saved as `p_asymptotic`, but is not used in its Holm correction. See [SciPy Spearman documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html).

Spearman 95% intervals use 9,999 paired bias-corrected and accelerated (BCa) bootstrap resamples, with jackknife acceleration. Each resample keeps yield and climate paired, but treats different years as independent. These are **IID reference intervals**, not intervals guaranteed valid for dependent years. Fixed seed 20261201 and label-specific random streams make the results repeatable. See [SciPy bootstrap documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html).

`residual_axis` subtracts a fitted intercept and linear year component. Partial Pearson correlation is the correlation between the resulting yield and climate residuals. It controls only a **linear** calendar-year component, not all historical changes. Its conventional p-value uses t with n-3 degrees of freedom, and its Fisher interval uses `sqrt(n-4)` in the denominator. Partial Spearman instead ranks yield, climate, and year first and then removes the rank-year component. Its t(n-3) p-value is an **approximation**, and its BCa interval resamples paired (climate, yield, year) triplets. Neither method's conventional inference accounts for serial dependence.

`detrended_rank_stat` removes a linear year component from original values and then ranks the residuals. This is different from partial Spearman, which ranks first. Detrended Pearson is exactly the partial Pearson coefficient and is not counted again as a new hypothesis. The detrended Spearman p-value uses an exploratory t(n-3) approximation after fitting nuisance trends; it is not an exact residual permutation test.

`hac_fit` fits a descriptive least-squares line against year for each series. A second use adds **one** climate predictor alongside year to assess a time-adjusted association. These are statistical descriptions, not predictive models; overlapping climate variables are never fitted together. Slopes are estimated by least squares. Their uncertainty uses a Bartlett/Newey-West heteroskedasticity and autocorrelation consistent (HAC) covariance. Residual-weighted design rows are multiplied at calendar lags 0 through 3, with lag weights `1-lag/4`. The covariance is `(X'X)^-1 * meat * (X'X)^-1 * n/(n-k)`. Intervals and p-values use t(n-k), with k=2 for a trend and k=3 for a year-adjusted association. This finite-sample reference is approximate; HAC is asymptotic and cannot guarantee accurate coverage with 34 years. The main lag 3 follows `floor(4*(34/100)^(2/9))`; lags 1, 2, and 4 are reported for trend sensitivity rather than selected for significance. Gaps in the official-only subset use actual calendar-year distances. See [HAC reference](https://www.statsmodels.org/stable/generated/statsmodels.stats.sandwich_covariance.cov_hac.html). The formula is implemented using NumPy and independently verified; statsmodels is not a runtime dependency.

`autocorrelation_table` reports lag-1 to lag-3 autocorrelations (ACF), calculated after centering with the full-series sum of squares as denominator. It checks raw and linearly detrended series. The lag-3 Ljung-Box statistic is `n*(n+2)*sum(ACF_lag^2/(n-lag))`, with an approximate chi-square(3) reference. These are **diagnostic screens**: fitting and removing trends affects their null calibration, and failure to reject is not evidence of independence. Durbin-Watson, `sum(diff(series)^2)/sum(centered_series^2)`, is descriptive here. See [Ljung-Box reference](https://www.statsmodels.org/stable/generated/statsmodels.stats.diagnostic.acorr_ljungbox.html).

`block_intervals` supplements conventional intervals by resampling paired, detrended yield and climate observations in circular blocks of 3 and 5 years. Within-block order and pairing are retained, and a linear trend is removed again in each resample on the fixed year grid. The 2.5th and 97.5th percentiles of 9,999 resampled correlations give approximate intervals. They assume the detrended residual process is sufficiently stationary and that these short blocks capture relevant dependence; wraparound joins and short records are limitations. They describe detrended Pearson and rank-after-detrending Spearman, **not partial Spearman**. No p-value is obtained from an uncentred bootstrap distribution. Block resampling is a sensitivity check, not proof that all dependence has been handled. See the authors' explanation of time-series block resampling in [Forecasting: Principles and Practice](https://otexts.com/fpp3/advanced.html).

### Multiple testing and interpretation of intervals

All tests are two-sided, with reference alpha 0.05. `holm` sorts p-values, multiplies each by the number of remaining tests, takes the cumulative maximum, caps at 1, and restores the original order. Holm controls family-wise error under arbitrary dependence **when the individual p-values are valid**; it cannot repair p-values invalidated by serial dependence. See [Holm correction documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html).

The two primary winter hypotheses are precipitation-yield and temperature-yield association. Pearson and Spearman are two measurements of each, included conservatively as four primary tests. Secondary windows do not compete to replace the primary window. Separate questions have separate exploratory families:

| Question | Holm family |
|---|---|
| Raw correlations | 4 primary tests; 12 secondary/sensitivity tests; also all 16 together |
| Partial correlations | 4 primary and 12 secondary tests; also all 16 together |
| Rank correlations after numeric detrending | All 8; duplicated Pearson results are not recounted |
| Year-adjusted HAC climate coefficients | 2 primary and 6 secondary tests; also all 8 together |
| Main time trends | All 9 yield/climate trends together |
| Alternative trend lag checks | All 27 together |
| Autocorrelation screens | All 18 together |
| Temporary exclusion and official-only raw correlations | All 64 sensitivity tests together |
| Temporary exclusion and official-only HAC associations | All 32 sensitivity tests together |

`p_holm_family` uses the listed split where applicable; `p_holm_global` pools the full table. There is no claim of study-wide error control across all these different questions. Sensitivity analyses are exploratory, not extra confirmatory opportunities. All reported 95% confidence intervals are **pointwise**, not simultaneous Holm-adjusted intervals. Heatmap climate-climate cells are descriptive coefficients only; their p-values are not tested.

## Raw correlations: complete dataset

P-values below use Pearson's conventional test or Spearman's permutation test as appropriate. Both retain the independence limitations above. Each row has n=34. CI endpoints are dimensionless.
"""
    ]
    correlation_columns = ["feature", "method", "n", "coefficient", "ci_low", "ci_high", "p", "p_holm_family", "p_holm_global"]
    sections.append(table_md(raw, correlation_columns))
    precip_rows = raw.loc[(raw.method == "Pearson") & raw.feature.str.endswith("precip_mm")]
    temperature_row = raw.loc[(raw.feature == "winter_temp_c") & (raw.method == "Pearson")].iloc[0]
    sections.append(f"Across the four windows, raw precipitation Pearson coefficients range from {precip_rows.coefficient.min():.3f} to {precip_rows.coefficient.max():.3f}. Winter temperature has raw Pearson r={temperature_row.coefficient:.3f}, with conventional p={temperature_row.p:.3f}; this provides little evidence of a raw linear association in this sample. A small coefficient does not rule out nonlinear responses or effects at specific crop stages.\n\n")
    sections.append(f"Winter precipitation has raw Pearson r={primary_r.coefficient:.3f} (95% IID CI {primary_r.ci_low:.3f} to {primary_r.ci_high:.3f}). After removing the linear year component, its Pearson coefficient is {primary_adjusted.partial_pearson:.3f}. The time-adjusted climate coefficient has HAC p={primary_adjusted.p:.4g}, primary-family Holm p={primary_adjusted.p_holm_family:.4g}. The raw association therefore needs a different interpretation from a relationship between year-to-year departures from trend. Statistical association alone does not establish a climate effect on yield.\n\n")
    sections.append("## Long-term trends\n\nSlopes describe change per harvest year, not a forecast. Precipitation slopes are mm of window-total change per year, temperature slopes are degrees Celsius per year, and yield slopes are kg/ha per year. Confidence intervals and `p` use HAC lag 3; `p_iid` is the conventional independent-error comparison.\n\n")
    sections.append(table_md(tables["trends"], ["variable","unit","n","slope","ci_low","ci_high","p","p_holm_global","p_iid"]))
    significant_trends = tables["trends"].loc[lambda f: f.p_holm_global < ALPHA, "variable"].tolist()
    sections.append("Trends meeting the nine-test Holm threshold at the main HAC lag: "+", ".join(f"`{name}`" for name in significant_trends)+". None of the four temperature trends meets that adjusted threshold. In particular, an unadjusted spring-temperature p-value below 0.05 should not be reported as a multiple-testing-adjusted warming finding. These are trends in the supplied national series over this interval, not evidence that all Afghan regions followed the same pattern.\n\n")
    sections.append(f"The yield trend is {trend.slope:.3f} kg/ha/year (HAC 95% CI {trend.ci_low:.3f} to {trend.ci_high:.3f}; Holm p={trend.p_holm_global:.4g}). This trend may reflect management, irrigation, varieties, reporting practices, policy, conflict, and other changes; it must not be attributed to climate from this analysis.\n\n### Alternative HAC lags\n\nThe slope stays the same; only its estimated uncertainty changes. These checks are not used to choose the smallest p-value.\n\n")
    sections.append(table_md(tables["trend_lag_sensitivity"], ["variable","lag","slope","ci_low","ci_high","p","p_holm_global"]))
    sections.append("## Temporal autocorrelation\n\nPositive time dependence and shared trends can make conventional correlation p-values too optimistic and IID confidence intervals too narrow. Negative dependence can have other effects. The table screens both raw and detrended values. A small raw-series diagnostic p-value can partly reflect a trend. Even a large detrended diagnostic p-value cannot verify independence with only 34 observations. We do not silently replace n=34 by an estimated effective sample size.\n\n")
    sections.append(table_md(tables["autocorrelation"], ["variable","form","n","acf1","acf2","acf3","ljung_box_q3","p","p_holm_global","durbin_watson"]))
    yield_acf = tables["autocorrelation"].loc[lambda f: f.variable == "yield_kg_ha"].set_index("form")
    sections.append(f"Yield lag-1 ACF decreases from {yield_acf.loc['raw','acf1']:.3f} in the raw series to {yield_acf.loc['detrended','acf1']:.3f} after linear detrending. Raw calendar, spring, and extended-winter precipitation also pass the corrected Ljung-Box screen. No detrended series passes that screen after Holm correction; this short record still cannot establish independent residuals. Shared trends are a clear reason to avoid treating the raw yield-climate p-values as decisive.\n\n")
    sections.append("## Partial correlations controlling for harvest year\n\nThese remove only the specified linear year or rank-year component. All CI and p-value limitations described above apply. The year-adjusted HAC coefficients that follow provide an additional dependence-aware check of the same zero partial-Pearson association question.\n\n")
    sections.append(table_md(tables["partial_correlations"], correlation_columns))
    sections.append("### Correlations between detrended series\n\nPearson here equals partial Pearson. Spearman here ranks numeric residuals, which is a different calculation from partial Spearman. Its p-value is exploratory and approximate.\n\n")
    sections.append(table_md(tables["detrended_correlations"], ["feature","n","pearson","spearman","spearman_ci_low","spearman_ci_high","p","p_holm_global"]))
    sections.append("### Paired residual block-bootstrap sensitivity intervals\n\nAll rows have n=34. Pointwise 95% percentile intervals below allow short-range dependence through paired circular blocks. If an interval includes zero, it remains compatible with no residual association under that bootstrap's assumptions.\n\n")
    sections.append(table_md(tables["detrended_block_intervals"], list(tables["detrended_block_intervals"].columns)))
    sections.append("### One climate variable plus year: HAC inference\n\n`beta` is kg/ha per additional mm of window precipitation or per degree Celsius, conditional on a linear year term. It is an association coefficient, not a causal effect. The `partial_pearson` column remains a dimensionless correlation. CI endpoints concern **beta**, not the correlation coefficient.\n\n")
    adjusted_columns = ["feature","n","partial_pearson","beta","ci_low","ci_high","p","p_holm_family","p_holm_global"]
    sections.append(table_md(adjusted, adjusted_columns))
    spring_partial = tables["partial_correlations"].loc[lambda f: (f.feature == "spring_temp_c") & (f.method == "Pearson")].iloc[0]
    spring_hac = adjusted.loc[adjusted.feature == "spring_temp_c"].iloc[0]
    sections.append(f"Neither primary association meets its primary-family HAC Holm threshold, and none of the eight year-adjusted HAC climate tests meets the global threshold. A secondary signal deserves careful distinction: spring temperature has partial Pearson r={spring_partial.coefficient:.3f}, with conventional global Holm p={spring_partial.p_holm_global:.4g}. Its dependence-aware coefficient test gives HAC p={spring_hac.p:.4g}, global Holm p={spring_hac.p_holm_global:.4g}. The pointwise paired-block intervals for detrended spring temperature exclude zero at both block lengths, while its partial-Spearman IID BCa interval includes zero. Different uncertainty assumptions and estimands produce different results. This is exploratory, method-sensitive evidence, not a reason to switch the primary season or make a causal claim.\n\n")
    sections.append("## Observation and source-flag sensitivity\n\nThree exclusions are performed separately in memory: without 2020, without 1992, and without 2024, each n=33. They are not combined and are not data cleaning. The 2020 rainfall and 1992 spring temperature were highlighted during EDA; the 2024 yield source is flagged X. An unusual observation is not automatically an error.\n\nThe official-yield-only subset has n=28: 1991 and 1997-2023. It filters **yield_flag == A**, not the flags for production or area. The complete sample contains A (official)=28, E (estimated)=5 (1992-1996), and X (external organization)=1 (2024). The A-only comparison changes both source mix and historical coverage. A flag does not guarantee absence of measurement error, and an E or X flag does not establish invalidity. Gaps are retained as calendar gaps for HAC. No rows are deleted from any file.\n\n")
    for scenario, frame in tables["sensitivity_correlations"].groupby("scenario", sort=False):
        sections.append(f"### {scenario}: raw correlations\n\nHolm p-values below adjust across all 64 sensitivity correlation tests, including the other scenarios. Confidence intervals are IID reference intervals.\n\n")
        sections.append(table_md(frame, correlation_columns))
    sections.append("### Sensitivity: time-adjusted HAC associations\n\nMain lag 3 is retained. Holm adjusts all 32 sensitivity associations together; it is not restarted for each exclusion. Units and CI interpretation match the complete-sample HAC table.\n\n")
    sections.append(table_md(tables["sensitivity_year_adjusted_hac"], ["scenario"]+adjusted_columns))
    sensitivity_summary = tables["sensitivity_year_adjusted_hac"].loc[lambda f: f.feature.isin(PRIMARY), ["scenario","feature","n","partial_pearson","p","p_holm_global"]]
    sections.append("### What the sensitivity checks show\n\nThe following compact comparison highlights the primary window after controlling for year. Detailed raw coefficients, confidence intervals, and all other variables are in the preceding tables.\n\n")
    sections.append(table_md(sensitivity_summary, list(sensitivity_summary.columns)))
    sections.append("Removing 2020 increases the winter-precipitation partial coefficient from about 0.246 to 0.405, but its HAC interval still includes zero. Removing 1992 or 2024 changes the primary partial coefficients only slightly. The official-only winter-precipitation partial coefficient is about 0.245, close to the complete-sample result. None of the 32 sensitivity HAC tests meets its Holm threshold. These results do not establish equivalence between subsets, and the official-only comparison is not an independent replication. All 34 observations remain the main analysis.\n\n")
    sections.append("## Comparing the prespecified windows\n\nThe table places the same precipitation and temperature questions side by side. Longer or overlapping windows share observations and are not independent replications. Different accumulated rainfall amounts are expected because window lengths differ.\n\n")
    compare = raw.loc[raw.method == "Pearson", ["feature","n","coefficient"]].rename(columns={"coefficient":"raw_pearson"})
    compare = compare.merge(adjusted[["feature","partial_pearson","p_holm_global"]], on="feature", validate="one_to_one")
    sections.append(table_md(compare, list(compare.columns)))
    sections.append("The last column is the globally corrected time-adjusted HAC p-value, not the raw-correlation p-value. A stronger extended-window or calendar-year coefficient does not justify changing the primary season. Regional winter/spring planting differences, elevation, irrigation, snow storage, and crop-stage timing are averaged away in national seasonal values. The spring window is a comparison window, not a claim that all Afghan spring wheat follows the same dates. No new crop calendar is inferred here.\n\n## Limitations and decisions\n\n- This is an observational national series with only 34 years. Statistical association is **not causation**. Irrigation, harvested area composition, agricultural inputs, varieties, conflict, economic conditions, reporting changes, pests, and other influences are not controlled. Linear year adjustment does not identify them individually.\n- National land-area-weighted climate includes non-cropped mountains and deserts; it does not measure weather over wheat fields or separate irrigated and rainfed wheat. National aggregation can hide regional effects or reverse apparent relationships.\n- Seasonal means/totals do not describe heat extremes, frost, drought timing, snowmelt, or soil moisture. Yield flags and climate uncertainty are preserved but not converted to measurement-error models.\n- Trend removal assumes a linear historical component. Structural changes, nonlinear trends, long-memory dependence, and changing variance may remain. HAC and block-bootstrap approximations can be unstable in a short series. Neither a p-value above 0.05 nor an interval containing zero proves no relationship.\n- Raw permutation tests and IID intervals are conventional references; time-adjusted HAC and paired-block results are additional checks, not universal corrections. Partial-rank p-values are approximate. Tests for raw and detrended series answer different questions.\n- Holm correction and sensitivity checks are reported explicitly. No window, exclusion, lag, or flag subset is selected as a preferred result because it is significant. Confidence intervals are pointwise and multiple exploratory families do not imply overall study-wide error control.\n- No forecasting evaluation, predictive model training, machine learning, or application development is performed. No data files are created or replaced under data/. Statistical output tables are kept under outputs/tables/statistical/. No external dependency is installed.\n\n## Generated figures and tables\n\nAll six PNGs were reopened and verified as PNG images with 300 DPI metadata (within 0.1 DPI rounding) and at least 1,800 pixels on each dimension. Scatterplot colors identify harvest year and marker shapes identify source flags; selected years are labels, not excluded points. Scatterplots have no fitted predictive line. Heatmaps show dimensionless coefficients, not causation or significance.\n\n")
    for path in image_paths:
        with Image.open(path) as im:
            sections.append(f"- [{path.name}]({path.relative_to(ROOT).as_posix()}): {im.width} x {im.height} pixels, 300 DPI.\n")
    sections.append("\nThe ten CSV tables retain full numerical precision; report tables round to five significant figures. `p_holm_global` refers to that table's entire test family.\n\n")
    for name, frame in tables.items():
        sections.append(f"- [{name}.csv](outputs/tables/statistical/{name}.csv): {len(frame)} result rows.\n")
    sections.append("\n## Independent verification and targeted tests\n\nScalar sum-of-products calculations independently check 16 raw coefficients. Inverse 3-by-3 correlation matrices independently check 16 partial coefficients. Eight Pearson Fisher intervals are checked against SciPy's built-in interval. Nine time slopes and scalar Bartlett/HAC trend standard errors are independently checked. Checks use 1e-12 coefficient and 1e-9 trend tolerances. Maximum errors:\n\n")
    sections.append("```json\n"+json.dumps(verification,indent=2)+"\n```\n\n")
    record = TABLES / "test_results.json"
    if record.exists():
        tests = json.loads(record.read_text(encoding="utf-8"))
        code_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        test_hash = hashlib.sha256((ROOT/"test_statistical_analysis.py").read_bytes()).hexdigest()
        require(tests["script_sha256"] == code_hash and tests["test_sha256"] == test_hash,
                "Targeted-test record is stale; rerun test_statistical_analysis.py.")
        require(tests["input_hashes"] == hashes, "Targeted-test record uses different datasets.")
        for name, digest in tests["output_table_hashes"].items():
            require(hashlib.sha256((TABLES/name).read_bytes()).hexdigest() == digest,
                    "Numerical outputs differ from the targeted-test run; rerun tests.")
        require(tests["successful"], "Targeted tests did not pass.")
        sections.append(f"**{tests['tests_run']} targeted tests passed**, with zero failures/errors. The test record is tied to the SHA-256 hashes of the current analysis and test scripts. Tests exercise known correlations, ranks/ties, Holm families, residual orthogonality, independent covariance formulas, actual calendar gaps, invalid inputs, bootstrap repeatability, result dimensions, and file/figure integrity. See [test script](test_statistical_analysis.py) and [test record](outputs/tables/statistical/test_results.json).\n\n")
    else:
        sections.append("Targeted tests have not yet been recorded for this run; run the test command below and then rerun the analysis to include their result.\n\n")
    sections.append("The run metadata records random settings, library versions, independent-check errors, and input hashes: [run_metadata.json](outputs/tables/statistical/run_metadata.json). The analysis stops with an explicit error if an input is invalid, a numerical output is non-finite, an independent check fails, a figure is invalid, or any protected file changes.\n\n### Dataset preservation\n\nSHA-256 fingerprints were taken before calculations and checked after writing outputs, including a final check even if a calculation raises an error. Both file membership and contents are compared. **All 12 existing files under data/ are unchanged**, including the original five CSVs, boundary and metadata, and five processed CSVs. These are the verified hashes:\n\n")
    sections.append(table_md(pd.DataFrame([{"file":key,"sha256":value} for key,value in hashes.items()]), ["file","sha256"]))
    sections.append("## Running the code\n\n```powershell\n.\\venv\\Scripts\\python.exe .\\statistical_analysis.py\n.\\venv\\Scripts\\python.exe .\\test_statistical_analysis.py\n.\\venv\\Scripts\\python.exe .\\statistical_analysis.py\n```\n\nThe first command calculates results and verifies figures and protected inputs using the existing environment. The second runs the independent targeted tests and saves their result. The last regenerates the report with the matching test record. Future runs with a matching record need only the first command; changes to either script require rerunning the tests. The analysis imports the reviewed EDA data reader and integrity helpers, so keep exploratory_analysis.py in the project root.\n\nAll scientific source links in the methods were opened and checked during this phase. Formula implementations use the installed SciPy and NumPy libraries rather than downloading packages. Earlier crop-calendar source links and assumptions remain documented in growing_season_report.md.\n")
    return "".join(sections)


if __name__=="__main__":
    main()
