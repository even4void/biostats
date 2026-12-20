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

* Sepsis data
use "../data/sepsis.dta", clear
describe

by treat, sort: summarize apache temp0 temp1
tab fate treat, col chi2
tab race treat, col chi2

reshape long temp, i(id) j(time)

replace temp = (temp - 32) / 1.8
label variable temp "Température (°C)"

gen hour = time * 2
label variable hour "Durée de suivi (heure)"

twoway (line temp hour if !missing(temp) & hour <= 12, connect(L) lcolor(gs13%20)) ///
  (line temp hour if time <= 1 & treat == 0 & hour <= 12, ///
    connect(L) lpattern(solid) lcolor("70 130 180")) ///
  (line temp hour if time <= 1 & treat == 1 & hour <= 12, ///
    connect(L) lpattern(solid) lcolor(orange)), xscale(range(0 12)) xlabel(0(2)12) ///
  ylabel(31.5(1.5)43) legend(order(2 "Placebo" 3 "Ibuprofen") pos(12) rows(1))

graph export "figs/fig-04-03.pdf", as(pdf) replace

preserve
    collapse (mean) mean_t=temp (sd) sd_t=temp (count) n=temp, by(treat hour)
    gen lower = mean_t - invttail(n-1, 0.025) * (sd_t / sqrt(n))
    gen upper = mean_t + invttail(n-1, 0.025) * (sd_t / sqrt(n))

    twoway (rcap lower upper hour if treat == 0 & hour <= 12, lcolor("70 130 180")) ///
      (connected mean_t hour if treat == 0 & hour <= 12, ///
        lcolor("70 130 180") mcolor("70 130 180") msymbol(circle)) ///
      (rcap lower upper hour if treat == 1 & hour <= 12, lcolor(orange)) ///
      (connected mean_t hour if treat == 1 & hour <= 12, ///
        lpattern(solid) lcolor(orange) mcolor(orange) msymbol(triangle)), xscale(range(0 12)) ///
      xlabel(0(2)12) ytitle("Température (°C)") xtitle("Durée de suivi (heure)") legend(off) ///
      text(37.6 6.6 "Placebo", color("70 130 180")) text(37.3 6.0 "Ibuprofen", color(orange))

    graph export "figs/fig-04-04.pdf", as(pdf) replace
restore

stset followup, failure(fate == 1)

* NOTE: survival::survfit defaults to conf.type = "log" which produces larger CIs while Stata
* defaults to the log-log transformation (Kalbfleisch–Prentice)
sts graph, by(treat) ci plot1opts(lcolor("70 130 180")) ///
  ci1opts(color("70 130 180"%25) lwidth(none)) plot2opts(lcolor(orange)) ///
  ci2opts(color(orange%25) lwidth(none)) ///
  ylabel(0.6 "60%" 0.7 "70%" 0.8 "80%" 0.9 "90%" 1 "100%", angle(0) grid glcolor(gs14)) ///
  xlabel(0(200)600, grid glcolor(gs14)) xtitle("Followup time (hr.)") ///
  ytitle("Probability survival") title("") ///
  legend(order(5 "Placebo" 6 "Ibuprofen") ring(0) pos(1) cols(1) region(lstyle(none) ///
    fcolor(none))) graphregion(color(white)) plotregion(color(white))

graph export "figs/fig-04-05.pdf", as(pdf) replace

clear all
use "../data/sepsis.dta"

keep id treat temp0-temp6

reshape long temp, i(id) j(time)
replace temp = (temp - 32) / 1.8

bysort id: egen n_obs = count(temp)
keep if n_obs == 7

* Confirm 328 unique patients (2,296 rows)
* egen tag = tag(id)
* count if tag == 1

* Model 1: Random intercept
mixed temp c.time##i.treat || id:, mle
est store m1
predict yhat1, fitted

* Model 2: Random intercept + random slope (unstructured covariance)
mixed temp c.time##i.treat || id: time, cov(unstructured) mle
est store m2
predict yhat2, fitted

* Model 3: Random intercept + random slope (independent/diagonal covariance)
mixed temp c.time##i.treat || id: time, cov(independent) mle
est store m3

* Model 4: Random slope only (no random intercept)
mixed temp c.time##i.treat || id: time, noconstant mle
est store m4

esttab m1 m2 m3, se scalars(ll aic bic)
lrtest m1 m3
lrtest m3 m2

gen hour = time * 2

twoway (line yhat1 hour if treat == 0 & hour <= 12, connect(L) lcolor("70 130 180")) ///
  (line yhat1 hour if treat == 1 & hour <= 12, connect(L) lcolor(orange%20)), xlabel(0(2)12) ///
  ylabel(33(1)41) yscale(range(33 41)) xtitle("Durée de suivi (heure)") ///
  ytitle("Température (°C)") text(40 10 "Placebo", color("70 130 180")) ///
  text(35 8 "Ibuprofen", color(orange)) caption("Model 1") legend(off) name(p1, replace)

twoway (line yhat2 hour if treat == 0 & hour <= 12, connect(L) lcolor("70 130 180")) ///
  (line yhat2 hour if treat == 1 & hour <= 12, connect(L) lcolor(orange%20)), xlabel(0(2)12) ///
  ylabel(33(1)41) yscale(range(33 41)) xtitle("Durée de suivi (heure)") ///
  ytitle("Température (°C)") caption("Model 2") legend(off) name(p2, replace)

graph combine p1 p2

graph export "figs/fig-04-06.pdf", as(pdf) replace

xtset id time
xtgee temp c.time##i.treat, family(gaussian) link(identity) corr(exchangeable) scale(1)
matrix list e(V)

xtgee temp c.time##i.treat, family(gaussian) link(identity) corr(exchangeable) scale(1) ///
  vce(conventional)
matrix list e(V)

predict yhat3, mu

twoway (line yhat3 hour if treat == 0, connect(L) lcolor("70 130 180")) ///
  (line yhat3 hour if treat == 1, connect(L) lcolor(orange)), xlabel(0(2)12) ylabel(36(.5)39) ///
  xtitle("Durée de suivi (heure)") ytitle("Température (°C)") ///
  text(38 6 "Placebo", color("70 130 180")) text(37.3 2 "Ibuprofen", color(orange)) ///
  caption("Model GEE") legend(off)

graph export "figs/fig-04-07.pdf", as(pdf) replace

* Ohio data
import delimited ../data/ohio.csv, clear
describe

replace age = age + 9

table age smoke, contents(mean resp n resp) format(%9.3f)

log close
















