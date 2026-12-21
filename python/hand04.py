import sys
from typing import cast

import numpy as np
import pandas as pd
import pyreadr
import statsmodels.api as sm
from lifelines import KaplanMeierFitter
from plotnine import *
from scipy import stats
from statsmodels.formula.api import mixedlm
from statsmodels.stats.anova import AnovaRM, anova_lm
from tableone import TableOne

theme_set(theme_minimal())
pd.set_option("display.precision", 3)


class TeeLogger:
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, "a", encoding="utf-8")  # noqa: SIM115

    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)

    def flush(self):
        self.terminal.flush()
        self.log.flush()


orig_stdout = sys.stdout
sys.stdout = TeeLogger("hand04.log")


####################
## Fecal fat data ##
####################

fat = pyreadr.read_r("../data/fat.rda")["fat"].copy()
print(fat.info())

fat["pilltype"] = fat["pilltype"].astype(str).str.strip()
fat["subject"] = fat["subject"].astype(str).str.strip()

d = fat.groupby("pilltype", as_index=False).agg(
    N=("fecfat", "count"), Mean=("fecfat", "mean"), SD=("fecfat", "std")
)

pills = d.sort_values("Mean")["pilltype"].tolist()
fat["pilltype_o"] = pd.Categorical(fat["pilltype"], categories=pills, ordered=True)

d_mean = d[["pilltype", "Mean"]].rename(columns={"Mean": "fecfat"})
d_mean["pilltype_o"] = pd.Categorical(
    d_mean["pilltype"], categories=pills, ordered=True
)

p = (
    ggplot(fat, aes(x="pilltype_o", y="fecfat"))
    + geom_line(aes(group="subject"), color="#4D4D4D")
    + geom_line(
        mapping=aes(x="pilltype_o", y="fecfat", group=1),
        data=d_mean,
        color="lightcoral",
        size=1.2,
    )
    + labs(x="", y="Fecal Fat")
)

p.save("figs/fig-04-01.pdf", width=8, height=6)

aov = AnovaRM(data=fat, depvar="fecfat", subject="subject", within=["pilltype"]).fit()
print(aov.summary())

m = mixedlm("fecfat ~ pilltype", data=fat, groups=fat["subject"]).fit()
print(m.summary())
print(m.conf_int())

re = {k: v.iloc[0] for k, v in m.random_effects.items()}
fat["yhat"] = m.fittedvalues + fat["subject"].map(re)

p = (
    ggplot(fat, aes(x="pilltype_o", y="yhat"))
    + geom_line(aes(group="subject"), color="#4D4D4D")
    + geom_line(
        data=d_mean,
        mapping=aes(x="pilltype_o", y="fecfat", group=1),
        color="lightcoral",
        size=1.2,
    )
    + labs(x="", y="Predicted Fecal Fat")
)

p.save("figs/fig-04-02.pdf", width=8, height=6)

#################
## Sepsis data ##
#################

sepsis = cast(pd.DataFrame, pd.read_stata("../data/sepsis.dta"))
print(sepsis.info())

sepsis["treat"] = pd.Categorical(sepsis["treat"])
sepsis["id"] = pd.Categorical(sepsis["id"])

ids = list(sepsis.columns[0:2])
temps = list(sepsis.columns[7:14])
dm = sepsis.melt(id_vars=ids, value_vars=temps)

dm["value"] = (dm["value"] - 32.0) / 1.8

sepsis = sepsis.reset_index(drop=True)
for col in ["fate", "race", "treat"]:
    if col in sepsis.columns:
        sepsis[col] = sepsis[col].astype(str).str.strip()
for col in ["apache", "temp0", "temp1"]:
    if col in sepsis.columns:
        sepsis[col] = pd.to_numeric(sepsis[col], errors="coerce")

t1 = TableOne(
    sepsis,
    columns=["fate", "race", "apache", "temp0", "temp1"],
    categorical=["fate", "race"],
    groupby="treat",
    overall=True,
)

print(t1.tabulate(tablefmt="simple"))

dm = dm.dropna(subset=["value"]).copy()
dm2 = dm[dm["variable"].isin(["temp0", "temp1"])]

p = (
    ggplot(dm, aes(x="variable", y="value"))
    + geom_line(aes(group="id"), color="#B3B3B3", alpha=0.2)
    + geom_line(data=dm2, mapping=aes(group="id", color="treat"))
    + scale_x_discrete(labels=[str(x) for x in range(0, 14, 2)])
    + scale_y_continuous(breaks=np.arange(31.5, 43.5, 1.5).tolist())
    + scale_color_manual(name="", values=["steelblue", "orange"])
    + labs(x="Durée de suivi (heure)", y="Température (°C)")
    + theme(legend_position=(0.5, 0.95), legend_direction="horizontal")
)

p.save("figs/fig-04-03.pdf", width=8, height=6)


def mean_ci(s):
    s = s.dropna()
    n = len(s)
    m = s.mean()
    se = stats.sem(s)
    h = se * stats.t.ppf(0.975, df=n - 1) if n > 1 else 0
    return pd.Series({"value": m, "Lower": m - h, "Upper": m + h})


dmean = (
    dm.groupby(["treat", "variable"], observed=False)["value"]
    .apply(mean_ci)
    .unstack()
    .reset_index()
)

lbl_treat = dmean[dmean["variable"] == temps[-1]]

p = (
    ggplot(dmean, aes(x="variable", y="value", shape="treat", color="treat"))
    + geom_point(size=2)
    + geom_line(aes(group="treat"))
    + geom_errorbar(aes(ymin="Lower", ymax="Upper"), width=0.1)
    + geom_text(
        data=lbl_treat,
        mapping=aes(label="treat"),
        ha="left",
        nudge_x=-0.75,
        nudge_y=0.05,
        size=8,
    )
    + scale_color_manual(name="", values=["steelblue", "orange"], guide=None)
    + scale_shape_discrete(guide=None)
    + scale_x_discrete(labels=[str(x) for x in range(0, 14, 2)])
    + expand_limits(x=len(temps) + 0.5)
    + labs(x="Durée de suivi (heure)", y="Température (°C)")
)

p.save("figs/fig-04-04.pdf", width=8, height=6)

if isinstance(sepsis["fate"].dtype, pd.CategoricalDtype):
    sepsis["event"] = sepsis["fate"].cat.codes
else:
    sepsis["event"] = pd.Categorical(sepsis["fate"]).codes

_kmd = []
for val, sub in sepsis.groupby("treat", sort=True):
    kmf = KaplanMeierFitter()
    kmf.fit(sub["followup"], event_observed=sub["event"], label=str(val))
    sf = kmf.survival_function_.reset_index()
    sf.columns = ["time", "surv"]
    ci = kmf.confidence_interval_
    sf["lower"] = ci.iloc[:, 0].values
    sf["upper"] = ci.iloc[:, 1].values
    sf["treat"] = str(val)
    _kmd.append(sf)

kmd = pd.concat(_kmd, ignore_index=True)
kmd["treat"] = pd.Categorical(
    kmd["treat"], categories=sorted(sepsis["treat"].dropna().unique())
)

p = (
    ggplot(kmd, aes(x="time", y="surv", color="treat", fill="treat"))
    + geom_step(size=1)
    + geom_ribbon(aes(ymin="lower", ymax="upper"), alpha=0.2, color="none")
    + scale_color_manual(name="", values=["steelblue", "orange"])
    + scale_fill_manual(name="", values=["steelblue", "orange"], guide=None)
    + theme(legend_position=(0.85, 0.85))
    + labs(x="Followup time (hr.)", y="Probability survival")
)

p.save("figs/fig-04-05.pdf", width=8, height=6)

sys.stdout = orig_stdout
