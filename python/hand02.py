import sys

import numpy as np
import pandas as pd
from plotnine import *
from rdatasets import data
from scipy import stats
from statsmodels.formula.api import ols
from statsmodels.iolib.summary2 import summary_col
from statsmodels.stats.anova import anova_lm

from utils import direct_labels, fit_best_fp2, fp_term

theme_set(theme_minimal())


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
sys.stdout = TeeLogger("hand02.log")


##############
## FEV data ##
##############

d = pd.read_csv("../data/fev.csv")
d.iloc[:, 1:].describe()

d.describe().loc[["min", "25%", "50%", "75%", "max"]]

d["sex"] = d["sex"].astype("category")
d["smoke"] = d["smoke"].astype("category")
d["sex"].describe()
d.groupby("sex", observed=False)["smoke"].value_counts().unstack(fill_value=0)

d.loc[d["age"] == 3, "age"] = 4
d.loc[d["age"] == 19, "age"] = 18
d["height"] = d["height"] * 2.54
d["lfev"] = np.log(d["fev"])

dm = pd.melt(d, id_vars=["id"], value_vars=["age", "fev", "height"])

p = (
    ggplot(dm, aes(x="value"))
    + geom_density(color="steelblue")
    + geom_rug(size=0.5, alpha=0.3)
    + facet_wrap("variable", ncol=3, scales="free")
    + labs(x="", y="Density")
)

p.save("figs/fig-02-01.pdf", height=6, width=8, verbose=False)

dm2 = pd.melt(d, id_vars=["id", "sex", "smoke"], value_vars=["age", "fev"])
dm2["variable"] = dm2["variable"].map({"age": "Age (yr.)", "fev": "FEV (l/s)"})

p = (
    ggplot(dm2, aes(x="sex", y="value"))
    + geom_boxplot()
    + facet_grid("variable ~ smoke", scales="free_y")
    + labs(x="", y="")
)

p.save("figs/fig-02-02.pdf", width=8, height=6, verbose=False)

lbls1 = direct_labels(d, "age", "fev", "sex")
lbls2 = direct_labels(d, "height", "fev", "sex")

p1 = (
    ggplot(d, aes(x="age", y="fev", color="sex"))
    + geom_point(alpha=0.5)
    + geom_smooth(method="loess", se=False)
    + geom_text(data=lbls1, mapping=aes(label="sex"), ha="left", nudge_x=0)
    + scale_color_manual(values=["steelblue", "orange"], guide=None)
    + expand_limits(x=[d["age"].max() + 2])
    + labs(x="Age (yr.)", y="FEV (l/s)")
)

p2 = (
    ggplot(d, aes(x="height", y="fev", color="sex"))
    + geom_point(alpha=0.5)
    + geom_smooth(method="loess", se=False)
    + geom_text(data=lbls2, mapping=aes(label="sex"), ha="left", nudge_x=1.5)
    + scale_color_manual(values=["steelblue", "orange"], guide=None)
    + expand_limits(x=[d["height"].max() + 10])
    + labs(x="Height (cm)", y="FEV (l/s)")
)

p = p1 | p2

p.save("figs/fig-02-03.pdf", width=8, height=6, verbose=False)

m = ols("fev ~ height", data=d).fit()
print(m.summary())

infl = pd.DataFrame(
    {"yhat": m.fittedvalues, "rstd": m.get_influence().resid_studentized_internal}
)

p = (
    ggplot(infl, aes(x="yhat", y="rstd"))
    + geom_hline(yintercept=0, linetype="solid", color="#4D4D4D")
    + geom_hline(yintercept=[-2, 2], linetype="dashed", color="#4D4D4D")
    + geom_point()
    + geom_smooth(method="loess", se=False, color="lightcoral")
    + labs(x="Fitted values", y="Residuals")
)

p.save("figs/fig-02-04.pdf", width=8, height=6, verbose=False)

malt = ols("I(fev**(1/3)) ~ height", data=d).fit()

infl2 = pd.DataFrame(
    {
        "id": d["id"].astype(str),
        "yhat": malt.fittedvalues,
        "rstd": malt.get_influence().resid_studentized_internal,
    }
)

outliers = infl2[infl2["rstd"].abs() > 3]

p = (
    ggplot(infl2, aes(x="yhat", y="rstd"))
    + geom_hline(yintercept=0, linetype="solid", color="#4D4D4D")
    + geom_hline(yintercept=[-2, 2], linetype="dashed", color="#4D4D4D")
    + geom_point()
    + geom_text(data=outliers, mapping=aes(label="id"), size=8, ha="left", nudge_x=0.01)
    + geom_smooth(method="loess", se=False, color="lightcoral")
    + labs(x="Fitted values", y="Residuals", caption="Model considering height³")
)

p.save("figs/fig-02-05.pdf", width=8, height=6, verbose=False)

infl2_values = malt.get_influence().summary_frame()
print(infl2_values.head())

m1 = ols("fev ~ height + I(height**2)", data=d).fit()
# NOTE: - Cubic polynomial ≈ rms::pol(height, 3)
#       - Natural cubic spline with df=3 ≈ 3 knots, rms::rcs(height, 3)
m2 = ols("fev ~ height + I(height**2) + I(height**3)", data=d).fit()
m3 = ols("fev ~ cr(height, df=3) - 1", data=d).fit()

p1, p2, m4 = fit_best_fp2(d, "fev", "height")
print(f"Selected FP2 powers: ({p1}, {p2})")
print(m4.summary())


def _make_fp2_features(x: pd.Series, p1: float, p2: float) -> pd.DataFrame:
    t1 = fp_term(x, p1)
    t2 = t1 * np.log(x) if p1 == p2 else fp_term(x, p2)
    return pd.DataFrame({"t1": t1, "t2": t2})


dd = pd.DataFrame({"height": np.arange(110, 191)})
dd_fp = _make_fp2_features(dd["height"], p1, p2)

yhat_df = pd.DataFrame(
    {
        "height": dd["height"],
        "y1": m1.predict(dd),
        "y2": m2.predict(dd),
        "y3": m3.predict(dd),
        "y4": m4.predict(dd_fp),
    }
).melt(id_vars="height")

p = (
    ggplot(d, aes(x="height", y="fev"))
    + geom_point(color="#4D4D4D", alpha=0.5)
    + geom_line(
        data=yhat_df, mapping=aes(x="height", y="value", color="variable"), size=1
    )
    + scale_color_manual(
        name=None,
        values=["#d18975", "#8fd175", "#3f2d54", "#75b8d1"],
        labels=[
            "height + height²",
            "pol(height, 3)",
            "rcs(height, 3)",
            "fp(height, 4)",
        ],
    )
    + theme(legend_position=(0.15, 0.85))
    + labs(x="Height (cm)", y="FEV (l/s)")
)

p.save("figs/fig-02-06.pdf", width=8, height=6)

print(d["smoke"].cat.categories)
m = ols("fev ~ smoke", data=d).fit()
print(m.summary())
print(m.conf_int())

groups = [g["fev"].values for _, g in d.groupby("smoke", observed=False)]
t_stat, p_val = stats.ttest_ind(groups[0], groups[1], equal_var=True)
print(f"Two-sample t-test: t = {t_stat:.6f}, p = {p_val:.6f}")

d["age4"] = pd.qcut(d["age"], q=4)
r = (
    d.groupby("age4", observed=False)["fev"]
    .agg(N="count", Mean="mean", SD="std")
    .reset_index()
)
print(r)
print(
    "Differences from first quartile:\n", r["Mean"].iloc[1:].values - r["Mean"].iloc[0]
)

m1 = ols("fev ~ age", data=d).fit()
m2 = ols("fev ~ age4", data=d).fit()
print(m2.summary())
print(anova_lm(m2))

d["age4c"] = d.groupby("age4", observed=False)["age"].transform("mean")

p = (
    ggplot(d, aes(x="age", y="fev"))
    + geom_boxplot(
        aes(x="age4c", y="fev", group="age4c"),
        outlier_shape="",
        color="#4D4D4D",
        fill="none",
    )
    + geom_jitter(color="#B3B3B3", alpha=0.5, width=0.05)
    + geom_smooth(method="lm", color="steelblue")
    + labs(x="Age (yr.)", y="FEV (l/s)")
)

p.save("figs/fig-02-07.pdf", width=8, height=6)

d.drop(columns=["age4c"], inplace=True)

lbls = direct_labels(d, "age", "fev", "smoke")

p = (
    ggplot(d, aes(x="age", y="fev", color="smoke"))
    + annotate(
        "rect",
        xmin=-np.inf,
        xmax=9,
        ymin=-np.inf,
        ymax=np.inf,
        fill="#B3B3B3",
        alpha=0.5,
    )
    + geom_point(alpha=0.5)
    + geom_smooth(method="loess", se=False)
    + geom_text(data=lbls, mapping=aes(label="smoke"), ha="left", nudge_x=-0.3)
    + scale_color_manual(values=["orange", "steelblue"], guide=None)
    + expand_limits(x=[d["age"].max() + 3])
    + labs(x="Age (yr.)", y="FEV (l/s)")
)

p.save("figs/fig-02-08.pdf", width=8, height=6)

m1 = ols("fev ~ smoke", data=d).fit()
m2 = ols("fev ~ age + smoke", data=d).fit()

print(summary_col([m1, m2], stars=False, model_names=["Model 1", "Model 2"]))
print(anova_lm(m1, m2))

m3_reg = ols("fev ~ age + smoke + age:smoke", data=d).fit()
print(m3_reg.summary())

p = (
    ggplot(d, aes(x="age", y="fev", color="smoke"))
    + geom_point(alpha=0.5)
    + geom_smooth(method="lm", show_legend=False)
    + geom_text(data=lbls, mapping=aes(label="smoke"), ha="left", nudge_x=0.3)
    + scale_color_manual(values=["orange", "steelblue"], guide=None)
    + expand_limits(x=[d["age"].max() + 3])
    + labs(x="Age (yr.)", y="FEV (l/s)")
)

p.save("figs/fig-02-09.pdf", width=8, height=6)

mf = ols("fev ~ age + smoke + age:smoke + height + I(height**2)", data=d).fit()
print(mf.summary())

grd = pd.MultiIndex.from_product(
    [range(9, 19), d["smoke"].cat.categories, range(120, 181, 10)],
    names=["age", "smoke", "height"],
).to_frame(index=False)
pp = mf.get_prediction(grd)
grd["fit"] = pp.predicted_mean
grd["se.fit"] = pp.se_mean
print(grd.head())

pps = pd.DataFrame(
    {
        "age": 18,
        "height": np.arange(160, 181, 2),
        "smoke": pd.Categorical(
            ["current smoker"] * 11, categories=d["smoke"].cat.categories
        ),
    }
)
ys = mf.get_prediction(pps)
p = len(mf.params)
dfss = mf.df_resid
scheffe_crit = np.sqrt(p * stats.f.ppf(0.95, p, dfss))
pps["yhat"] = ys.predicted_mean
pps["lower"] = pps["yhat"] - scheffe_crit * ys.se_mean
pps["upper"] = pps["yhat"] + scheffe_crit * ys.se_mean
print(pps)

###################
## ANOREXIA data ##
###################

anorexia = data("MASS", "anorexia").iloc[:, 1:]
print(anorexia.info())

anorexia["Prewt"] = anorexia["Prewt"] * 0.45  # lbs -> kg
anorexia["Postwt"] = anorexia["Postwt"] * 0.45
anorexia["Treat"] = pd.Categorical(anorexia["Treat"], categories=["Cont", "CBT", "FT"])
print(anorexia.describe(include="all"))

lblt = direct_labels(anorexia, "Prewt", "Postwt", "Treat")

p = (
    ggplot(anorexia, aes(x="Prewt", y="Postwt", color="Treat"))
    + geom_point()
    + geom_smooth(method="lm", se=False)
    + geom_text(data=lblt, mapping=aes(label="Treat"), ha="left", nudge_x=0.3)
    + scale_color_manual(values=["#4D4D4D", "steelblue", "orange"], guide=None)
    + expand_limits(x=anorexia["Prewt"].max() + 2)
    + labs(x="Weight at entry (kg)", y="Weight at discharge (kg)")
)

p.save("figs/fig-02-10.pdf", width=8, height=6)

anorexia2 = anorexia[anorexia["Treat"] != "Cont"].copy()
anorexia2["Treat"] = anorexia2["Treat"].cat.remove_unused_categories()
m0 = ols("Postwt ~ Prewt + Treat", data=anorexia2).fit()
m1 = ols("Postwt ~ Prewt + Treat + Prewt:Treat", data=anorexia2).fit()
print(anova_lm(m0, m1))
print(m0.summary())
print(m0.conf_int())

###################
## BIRTHWT data ##
###################

birthwt = data("MASS", "birthwt").iloc[:, 1:]
print(birthwt.describe())

birthwt["lwt"] = birthwt["lwt"] * 0.45
birthwt["race"] = pd.Categorical(
    birthwt["race"].map({1: "white", 2: "black", 3: "other"}),
    categories=["white", "black", "other"],
)
birthwt["smoke"] = pd.Categorical(
    birthwt["smoke"].map({0: "non-smoker", 1: "smoker"}),
    categories=["non-smoker", "smoker"],
)

# FIXME: missing smoking status as labels in 3rd panel
p = (
    ggplot(birthwt, aes(x="lwt", y="bwt", color="smoke"))
    + geom_point()
    + geom_smooth(method="lm", se=False)
    + scale_color_manual(values=["steelblue", "orange"], guide=None)
    + facet_wrap("~race", ncol=3)
    + labs(x="Mother weight (kg)", y="Baby weight (g)")
)

p.save("figs/fig-02-11.pdf")

sys.stdout = orig_stdout
