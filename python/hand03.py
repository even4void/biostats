import sys

import numpy as np
import pandas as pd
import pyreadr
import statsmodels.api as sm
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import logrank_test
from plotnine import *
from rdatasets import data
from statsmodels.formula.api import glm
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
sys.stdout = TeeLogger("hand03.log")


##################
## Birthwt data ##
##################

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
birthwt.loc[birthwt["ftv"] > 2, "ftv"] = 2
birthwt["lowc"] = pd.Categorical(birthwt["low"])

# NOTE: default loess smoother produces wiggly curves; and there's not much
# difference between cubic splines and degree-2 polynomial ("y ~ x + I(x**2)")
p = (
    ggplot(birthwt, aes(x="lwt", y="bwt", color="lowc"))
    + geom_point()
    + geom_smooth(method="lm", formula="y ~ cr(x, df=3)", se=False, color="#4D4D4D")
    + scale_color_manual(name="", values=["#808080", "lightcoral"], guide=None)
    + facet_wrap("~race", ncol=3)
    + labs(x="Mother weight (kg)", y="Baby weight (g)")
)

p.save("figs/fig-03-01.pdf", width=8, height=6)

t1 = TableOne(
    birthwt,
    columns=["age", "lwt", "race", "smoke", "ht", "ui", "ftv"],
    categorical=["race", "smoke", "ht", "ui", "ftv"],
    groupby="low",
    nonnormal=["age", "lwt", "ftv"],  # displays median [IQR] like Hmisc reverse
)

print(t1.tabulate(tablefmt="simple"))

birthwt["lwt3"] = pd.qcut(birthwt["lwt"], q=3).astype(str)
d = (
    birthwt.groupby(["race", "lwt3", "smoke"], observed=False)["low"]
    .sum()
    .reset_index()
)
d["pct"] = d["low"] / len(birthwt)

p = (
    ggplot(d, aes(x="pct", y="lwt3"))
    + geom_line(aes(group="lwt3"), color="#B3B3B3")
    + geom_point(aes(color="smoke"))
    + scale_color_manual(name="", values=["steelblue", "orange"])
    + facet_wrap("~race", ncol=3)
    + labs(x="Proportion weight < 2.5 kg", y="Mother age")
)

p.save("figs/fig-03-02.pdf", width=8, height=6)

fm = "low ~ lwt + race + smoke + ui"
m = glm(fm, data=birthwt, family=sm.families.Binomial()).fit()
print(m.summary())
print(m.conf_int())
print("OR for smoker:", np.exp(m.params["smoke[T.smoker]"]))

grd = pd.MultiIndex.from_product(
    [np.arange(40, 101), birthwt["race"].cat.categories], names=["lwt", "race"]
).to_frame(index=False)
grd["smoke"] = pd.Categorical(
    ["smoker"] * len(grd), categories=birthwt["smoke"].cat.categories
)
grd["ui"] = 1
grd["yhat"] = m.predict(grd)

lbl_race = grd[grd["lwt"] == 70]

p = (
    ggplot(grd, aes(x="lwt", y="yhat", color="race"))
    + geom_line(aes(group="race"), size=1)
    + geom_text(data=lbl_race, mapping=aes(label="race"), nudge_y=0.03)
    + scale_color_manual(values=["#d18975", "#8fd175", "#3f2d54"], guide=None)
    + labs(x="Mother weight (kg)", y="Pr(low = 1)", caption="Predicted response curves")
)

p.save("figs/fig-03-03.pdf", width=8, height=6)

print("\nType II Wald ANOVA for Logistic Model:")
anova_res = m.wald_test_terms(scalar=True)
print(anova_res.summary_frame())

pp = pd.MultiIndex.from_product(
    [np.arange(40, 101), birthwt["smoke"].cat.categories], names=["lwt", "smoke"]
).to_frame(index=False)
pp["race"] = pd.Categorical(
    ["white"] * len(pp), categories=birthwt["race"].cat.categories
)
pp["ui"] = 1

# NOTE: GLMResults defaults to the response scale, not linear predictor scale
# ps = m.get_prediction(pp)
# pp["yhat"] = ps.predicted_mean
ps = m.get_prediction(pp, which="linear")
pp["yhat"] = ps.predicted
ci = ps.conf_int()
pp["lower"] = ci[:, 0]
pp["upper"] = ci[:, 1]

aov = anova_res.summary_frame()
pval = "\n".join(
    [
        f"χ²(1) = {row['chi2']:.1f} P = {row['P>chi2']:.3f}"
        for idx, row in aov.iterrows()
        if idx == "lwt"
    ]
)

p = (
    ggplot(pp, aes(x="lwt", y="yhat", color="smoke", fill="smoke"))
    + geom_ribbon(aes(ymin="lower", ymax="upper"), alpha=0.25, color="none")
    + geom_line(size=1)
    + scale_color_manual(values={"non-smoker": "#000000", "smoker": "#E69F00"})
    + scale_fill_manual(values={"non-smoker": "#7F7F7F", "smoker": "#7F7F7F"})
    + annotate("text", x=65, y=-3.5, label=pval, size=8, ha="left")
    + labs(
        x="Mother weight (kg)", y="log odds", subtitle="Adjusted to race=white, ui=1"
    )
)

p.save("figs/fig-03-04.pdf", width=8, height=6)

###############
## hdis data ##
###############

hdis = pyreadr.read_r("../data/hdis.rda")["hdis"].copy()
print(hdis.info())

hdis["prop"] = hdis["hdis"] / hdis["total"]
print(hdis.pivot(index="bpress", columns="chol", values="prop").round(2))

_labs = [111.5, 121.5, 131.5, 141.5, 151.5, 161.5, 176.5, 191.5]
hdis["bpress"] = np.repeat(_labs, 7)
d = hdis.groupby("bpress", as_index=False)[["hdis", "total"]].sum()
d["prop"] = d["hdis"] / d["total"]

m = sm.GLM(
    d["prop"],
    sm.add_constant(d["bpress"]),
    family=sm.families.Binomial(),
    freq_weights=d["total"],
).fit()
d["yhat"] = m.predict(sm.add_constant(d["bpress"]))
print(d)

grd = pd.DataFrame({"bpress": np.linspace(d["bpress"].min(), d["bpress"].max(), 200)})
grd["yhat"] = m.predict(sm.add_constant(grd["bpress"]))

p = (
    ggplot(d, aes(x="bpress", y="prop"))
    + geom_point()
    + geom_line(data=grd, mapping=aes(x="bpress", y="yhat"), color="lightcoral", size=1)
    + labs(
        x="Blodd pressure (mm Hg)",
        y="Proportion CHD",
        caption="Observed vs. fitted proportions",
    )
)

p.save("figs/fig-03-05.pdf", width=8, height=6)

####################
## schoolinf data ##
####################

schoolinf = pyreadr.read_r("../data/schoolinf.rda")["schoolinf"].copy()
print(schoolinf.info())

p = (
    ggplot(schoolinf, aes(x="days", y="count"))
    + geom_point()
    + geom_smooth(method="loess", color="lightcoral")
    + labs(x="No. days", y="No. students diagnosed")
)

p.save("figs/fig-03-06.pdf", width=8, height=6)

m1 = glm("count ~ days", data=schoolinf, family=sm.families.Poisson()).fit()
print(m1.summary())

m2 = glm("count ~ days", data=schoolinf, family=sm.families.Poisson()).fit(scale="X2")
print(m2.summary())

dd = pd.DataFrame({"days": np.arange(0, 151, 2)})
dd["yhat"] = m2.predict(dd)

p = (
    ggplot(schoolinf, aes(x="days", y="count"))
    + geom_point()
    + geom_line(data=dd, mapping=aes(x="days", y="yhat"), color="lightcoral", size=1)
    + labs(x="No. days", y="No. students diagnosed")
)

p.save("figs/fig-03-07.pdf", width=8, height=6)

###############
## lung data ##
###############

# NOTE: survival::lung renamed to survival::cancer
lung = data("survival", "cancer").iloc[:, 1:]
print(lung.info())

lung["event"] = (lung["status"] == 2).astype(int)
lung["sex"] = pd.Categorical(
    lung["sex"].map({1: "Male", 2: "Female"}), categories=["Male", "Female"]
)

kmf = KaplanMeierFitter()
kmf.fit(lung["time"], event_observed=lung["event"])
print("Median survival:", kmf.median_survival_time_)

tt = np.arange(1, 201, 20)
print(kmf.survival_function_at_times(tt))

_km = []
_censored = []
for sex_val in ["Male", "Female"]:
    sub = lung[lung["sex"] == sex_val]
    _kmf_g = KaplanMeierFitter()
    _kmf_g.fit(sub["time"], event_observed=sub["event"], label=sex_val)
    sf = _kmf_g.survival_function_.reset_index()
    sf.columns = ["time", "surv"]
    ci_g = _kmf_g.confidence_interval_
    sf["lower"] = ci_g.iloc[:, 0].values
    sf["upper"] = ci_g.iloc[:, 1].values
    sf["sex"] = sex_val
    _km.append(sf)

cens_times = sub.loc[sub["event"] == 0, "time"]
if len(cens_times) > 0:
    cens_surv = _kmf_g.survival_function_at_times(cens_times).values
    _censored.append(
        pd.DataFrame({"time": cens_times.values, "surv": cens_surv, "sex": sex_val})
    )
    km = pd.concat(_km, ignore_index=True)

km["sex"] = pd.Categorical(km["sex"], categories=["Male", "Female"])
censored = pd.concat(_censored, ignore_index=True)

p = (
    ggplot(km, aes(x="time", y="surv", color="sex", fill="sex"))
    + geom_step(size=1)
    + geom_ribbon(aes(ymin="lower", ymax="upper"), alpha=0.2, color="none")
    + geom_point(data=censored, shape="+", size=3, color="#808080")
    + scale_color_manual(name="", values=["steelblue", "orange"])
    + scale_fill_manual(name="", values=["steelblue", "orange"], guide=None)
    + theme(legend_position=(0.85, 0.85))
    + labs(x="Followup time (hr.)", y="Probability survival")
)

p.save("figs/fig-03-08.pdf", width=8, height=6)

male = lung[lung["sex"] == "Male"]
female = lung[lung["sex"] == "Female"]
lr = logrank_test(
    male["time"],
    female["time"],
    event_observed_A=male["event"],
    event_observed_B=female["event"],
)
lr.print_summary()

lung_cox = pd.get_dummies(
    lung[["time", "event", "sex", "age"]], drop_first=True, dtype=float
)
cph = CoxPHFitter()
cph.fit(
    lung_cox[["time", "event", "sex_Female"]], duration_col="time", event_col="event"
)
cph.print_summary()

cph_strat = CoxPHFitter()
cph_strat.fit(lung_cox, duration_col="time", event_col="event", strata=["age"])
cph_strat.print_summary()

##############
## PBC data ##
##############

pbc = pyreadr.read_r("../data/pbc.rda")["pbc"].copy()

pbc["rx"] = pd.Categorical(
    pbc["rx"].map({1: "Placebo", 2: "DPCA"}), categories=["Placebo", "DPCA"]
)
pbc["sex"] = pd.Categorical(pbc["sex"].map({0: "M", 1: "F"}), categories=["M", "F"])
pbc["age4"] = pd.qcut(pbc["age"], q=4)

for col in ["rx", "sex", "age4"]:
    print(f"\nCross-tabulation of status by {col}:")
    print(pd.crosstab(pbc[col], pbc["status"], margins=True))

sys.stdout = orig_stdout
