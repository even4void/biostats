import numpy as np
import pandas as pd
import scipy.stats as stats
from statsmodels.stats.multitest import multipletests


def smean_cl_normal(values, conf_level=0.95):
    xs = np.asarray(values)
    m = np.mean(xs)
    se = stats.sem(xs)
    cb = se * stats.t._ppf((1 + conf_level) / 2, len(xs) - 1)
    return pd.Series({"mean": m, "lower": m - cb, "upper": m + cb})


def pairwise_t_test(df, val_col, grp_col, pool_sd=True, p_adj="none"):
    clean = df[[val_col, grp_col]].dropna()
    if isinstance(clean[grp_col].dtype, pd.CategoricalDtype):
        groups = [
            g for g in clean[grp_col].cat.categories if (clean[grp_col] == g).any()
        ]
    else:
        groups = sorted(clean[grp_col].unique())
    grouped = {g: clean.loc[clean[grp_col] == g, val_col].values for g in groups}

    # Pooled SD across all groups (matches R's pool.sd = TRUE)
    n_tot = len(clean)
    k = len(groups)
    dfp = n_tot - k
    ssw = sum(np.sum((vals - np.mean(vals)) ** 2) for vals in grouped.values())
    sdp = np.sqrt(ssw / dfp)

    pairs = []
    raw_p = []
    for i in range(1, k):
        for j in range(i):
            g1, g2 = groups[i], groups[j]
            x1, x2 = grouped[g1], grouped[g2]
            if pool_sd:
                se = sdp * np.sqrt(1.0 / len(x1) + 1.0 / len(x2))
                t_obs = (np.mean(x1) - np.mean(x2)) / se
                pval = 2 * stats.t.sf(np.abs(t_obs), df=dfp)
            else:
                # Welch's two-sample t-test (matches R's pool.sd = FALSE)
                _, pval = stats.ttest_ind(x1, x2, equal_var=False)
            pairs.append((g1, g2))
            raw_p.append(pval)

    if p_adj != "none" and len(raw_p) > 0:
        _, adj_p, _, _ = multipletests(raw_p, method=p_adj)
    else:
        adj_p = raw_p

    mat = pd.DataFrame(
        np.nan, index=pd.Index(groups[1:]), columns=pd.Index(groups[:-1])
    )
    for (g1, g2), pval in zip(pairs, adj_p):
        mat.loc[g1, g2] = pval
    return mat
