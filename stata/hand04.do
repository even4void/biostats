version 13
set more off
set scheme plotplain
log using hand04, replace

* fat dataset
import delimited ../data/fat.csv, clear
describe

tabstat fecfat, by(pilltype) statistics(mean sd n) format(%9.3f)

egen mf = mean(fecfat), by(pilltype)
egen op = group(mf pilltype)

levelsof op, local(levels)
foreach l of local levels {
    quietly levelsof pilltype if op == `l', local(lbl) clean
    label define lp `l' `"`lbl'"', modify
}
label values op lp

sort subject op
twoway (line fecfat op, connect(L) lcolor(gs12)) ///
  (line mf op, sort lcolor(orange) lpattern(solid) lwidth(medthick)), xtitle("") ///
  ytitle("Fecal Fat") xlabel(1(1)4, valuelabel) legend(off)

graph export "figs/fig-04-01.pdf", as(pdf) replace

anova fecfat op
anova fecfat op subject
anova fecfat op subject, repeated(op)

mixed fecfat i.op || subject:, reml
estat icc

predict yhat, fitted

twoway (line yhat op, connect(L) lcolor(gs10)) ///
  (line mf op, sort lcolor(orange) lpattern(solid) lwidth(medthick)), xtitle("") ///
  ytitle("Predicted Fecal Fat") xlabel(1(1)4, valuelabel) legend(off)

graph export "figs/fig-04-02.pdf", as(pdf) replace

log close



