import sys

import numpy as np
import pandas as pd
import pyreadr
import statsmodels.api as sm
from plotnine import *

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


sys.stdout = orig_stdout
