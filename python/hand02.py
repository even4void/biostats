import sys

import numpy as np
import pandas as pd
from plotnine import *
from statsmodels.formula.api import ols

from utils import direct_labels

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

m2 = ols("I(fev**(1/3)) ~ height", data=d).fit()

infl2 = pd.DataFrame({
    "id": d["id"].astype(str),
    "yhat": m2.fittedvalues,
    "rstd": m2.get_influence().resid_studentized_internal
})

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

infl2_values = m2.get_influence().summary_frame()
print(infl2_values.head())

sys.stdout = orig_stdout
