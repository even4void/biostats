from collections.abc import Hashable
from typing import Any, Literal

import numpy as np
import numpy.typing as npt
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

PAdjustMethod = Literal[
    "none",
    "bonferroni",
    "sidak",
    "holm-sidak",
    "holm",
    "simes-hochberg",
    "hommel",
    "fdr_bh",
    "fdr_by",
    "fdr_tsbh",
    "fdr_tsbky",
]


def direct_labels(
    df: pd.DataFrame,
    x_col: Hashable,
    y_col: Hashable,
    group_col: Hashable,
) -> pd.DataFrame:
    idx = df.groupby(group_col, observed=False)[x_col].idxmax()
    return df.loc[idx, [x_col, y_col, group_col]]


def smean_cl_normal(
    values: npt.ArrayLike,
    conf_level: float = 0.95,
) -> pd.Series:
    xs = np.asarray(values, dtype=float)
    m = float(np.mean(xs))
    se = float(stats.sem(xs))
    cb = se * float(stats.t.ppf((1 + conf_level) / 2, len(xs) - 1))
    return pd.Series({"mean": m, "lower": m - cb, "upper": m + cb})


def pairwise_t_test(
    df: pd.DataFrame,
    val_col: Hashable,
    grp_col: Hashable,
    pool_sd: bool = True,
    p_adj: PAdjustMethod = "none",
) -> pd.DataFrame:
    clean = df[[val_col, grp_col]].dropna()
    if isinstance(clean[grp_col].dtype, pd.CategoricalDtype):
        groups: list[Any] = [
            g for g in clean[grp_col].cat.categories if (clean[grp_col] == g).any()
        ]
    else:
        groups = sorted(clean[grp_col].unique())
    grouped: dict[Any, npt.NDArray[Any]] = {
        g: clean.loc[clean[grp_col] == g, val_col].to_numpy() for g in groups
    }

    # Pooled SD across all groups (matches R's pool.sd = TRUE)
    n_tot = len(clean)
    k = len(groups)
    dfp = n_tot - k
    ssw = sum(np.sum((vals - np.mean(vals)) ** 2) for vals in grouped.values())
    sdp = np.sqrt(ssw / dfp)

    pairs: list[tuple[Any, Any]] = []
    raw_p: list[float] = []
    for i in range(1, k):
        for j in range(i):
            g1, g2 = groups[i], groups[j]
            x1, x2 = grouped[g1], grouped[g2]
            if pool_sd:
                se = sdp * np.sqrt(1.0 / len(x1) + 1.0 / len(x2))
                t_obs = (np.mean(x1) - np.mean(x2)) / se
                pval = float(2 * stats.t.sf(np.abs(t_obs), df=dfp))
            else:
                # Welch's two-sample t-test (matches R's pool.sd = FALSE)
                _, pval_arr = stats.ttest_ind(x1, x2, equal_var=False)
                pval = float(pval_arr)
            pairs.append((g1, g2))
            raw_p.append(pval)

    if p_adj != "none" and len(raw_p) > 0:
        _, adj_p_arr, _, _ = multipletests(raw_p, method=p_adj)
        adj_p: list[float] = adj_p_arr.tolist()
    else:
        adj_p = raw_p

    mat = pd.DataFrame(
        np.nan, index=pd.Index(groups[1:]), columns=pd.Index(groups[:-1])
    )
    for (g1, g2), pval in zip(pairs, adj_p):
        mat.loc[g1, g2] = pval
    return mat
