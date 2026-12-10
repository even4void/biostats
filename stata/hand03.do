version 13
set more off
set scheme plotplain
log using hand03, replace

* birthwt
webuse lbw, clear
label drop _all
describe
codebook, compact

replace lwt = lwt * 0.45

label define race 1 "white" 2 "black" 3 "other"
label values race race

label define smoke 0 "non-smoker" 1 "smoker"
label values smoke smoke

replace ftv = 2 if ftv > 2 & !missing(ftv)

* NOTE: We cannot have span > 1 as in R, so let's use quadratic polynomial fit
twoway (scatter bwt lwt if low == 0, mcolor(gs8) ms(oh)) ///
  (scatter bwt lwt if low == 1, mcolor(cranberry*0.6) ms(oh)) ///
  (lpoly bwt lwt, bwidth(30) degree(2) lpattern(solid) lwidth(medthick) lcolor(gs5)), ///
  by(race, cols(3) legend(off) note("")) xtitle("Mother weight (kg)") ytitle("Baby weight (g)")

graph export "figs/fig-03-01.pdf", replace

table1, by(low) ///
  vars(age contn %4.1f \ lwt contn %4.1f\ race cat \ smoke cat \ ht bin \ ui bin \ ftv cat)

preserve
    xtile lwt3 = lwt, nq(3)
    centile lwt, centile(0 `=100/3' `=200/3' 100)
    label define lwt3 1 "[`:di %3.1f r(c_1)', `:di %3.1f r(c_2)')" 2 ///
      "[`:di %3.1f r(c_2)', `:di %3.1f r(c_3)')" 3 "[`:di %3.1f r(c_3)', `:di %4.1f r(c_4)']"
    label values lwt3 lwt3

    gen obs_total = _N
    collapse (sum) low (first) obs_total, by(race lwt3 smoke)
    gen pct = low / obs_total

    reshape wide low pct, i(race lwt3) j(smoke)

    twoway (rspike pct0 pct1 lwt3, horizontal lcolor(gs11) lwidth(medthick)) ///
      (scatter lwt3 pct0, mcolor("70 130 180") msize(medium) ms(O)) ///
      (scatter lwt3 pct1, mcolor("255 165 0") msize(medium) ms(O)), ///
      by(race, cols(3) note("") graphregion(color(white)) legend(position(3))) ///
      subtitle(, bcolor(none) lcolor(none)) ///
      legend(order(2 "non-smoker" 3 "smoker") cols(1) region(lcolor(none))) ///
      xtitle("Proportion weight < 2.5 kg") ///
      xlabel(0 `=2/100' `=4/100' `=6/100', format(%4.2f) grid glcolor(gs14) glpattern(solid)) ///
      xscale(range(0 `=7/100')) ytitle("Mother age") ///
      ylabel(1 2 3, valuelabel angle(0) noticks grid glcolor(gs14) glpattern(solid)) ///
      yscale(range(`=5/10' `=35/10') noline) plotregion(lcolor(none))

    graph export "figs/fig-03-02.pdf", replace
restore

logit low lwt i.race i.smoke i.ui
estimates store m

lincom 1.smoke, or

summarize lwt, meanonly
local wmin = floor(r(min))
local wmax = ceil(r(max))
local clab = round(`wmin' + 0.25 * (`wmax' - `wmin'))

margins race, at(lwt=(`wmin'(1)`wmax') smoke=1 ui=1)

matrix M = r(table)
local offset = `clab' - `wmin'
local y1 = M[1, `offset' * 3 + 1]
local y2 = M[1, `offset' * 3 + 2]
local y3 = M[1, `offset' * 3 + 3]

marginsplot, noci recast(line) legend(off) ///
  plot1opts(lcolor("209 137 117") lpattern(solid) lwidth(medthick)) ///
  plot2opts(lcolor("143 209 117") lpattern(solid) lwidth(medthick)) ///
  plot3opts(lcolor("63 45 84") lpattern(solid) lwidth(medthick)) ///
  text(`y1' `clab' "white", place(s) color("209 137 117")) ///
  text(`y2' `clab' "black", place(s) color("143 209 117")) ///
  text(`y3' `clab' "other", place(s) color("63 45 84")) title("") xtitle("Mother weight (kg)") ///
  ytitle("Pr(low = 1)") caption("Predicted response curves")

graph export "figs/fig-03-03.pdf", replace

* Joint Wald tests (based on previous estimates m)
testparm lwt i.race i.smoke i.ui

test lwt
local chi2 : display %3.1f r(chi2)
local pval : display %5.3f r(p)

margins smoke, at(lwt=(42.5(2.5)85) race=1 ui=1) predict(xb)

marginsplot, recast(line) recastci(rarea) plot1opts(lcolor(black) lwidth(medthick)) ///
  plot2opts(lcolor("218 165 32") lwidth(medthick)) ci1opts(fcolor(gs10%40) lwidth(none)) ///
  ci2opts(fcolor(gs10%40) lwidth(none)) ///
  ylabel(-4(2)2, grid glcolor(gs14) glwidth(thin) angle(0) noticks) ///
  ymtick(-3(2)1, grid glcolor(gs15) glwidth(vthin) noticks) ///
  xlabel(50(10)80, grid glcolor(gs14) glwidth(thin) noticks) ///
  xmtick(45(10)85, grid glcolor(gs15) glwidth(vthin) noticks) xscale(noline) yscale(noline) ///
  xtitle("lwt") ytitle("log odds") title("") ///
  legend(order(3 "non-smoker" 4 "smoker") title("smoke", size(medsmall) pos(11)) position(3) ///
    cols(1) region(lcolor(none))) ///
  text(-3.4 65 "{&chi}{sup:2}{sub:1} = `chi2'  P = `pval'", size(medsmall)) ///
  graphregion(color(white)) plotregion(color(white))

graph export "figs/fig-03-04.pdf", replace

* hdis
import delimited ../data/hdis.csv, clear

label define bpress 1 "<117" 2 "117-126" 3 "127-136" 4 "137-146" 5 "147-156" 6 "157-166" 7 ///
  "167-186" 8 ">186"
label define chol 1 "<200" 2 "200-209" 3 "210-219" 4 "220-244" 5 "245-259" 6 "260-284" 7 ">284"

encode bpress, gen(bpress_) label(bpress)
encode chol, gen(chol_) label(chol)
drop bpress chol
rename bpress_ bpress
rename chol_ chol

gen prop = hdis / total
tabdisp bpress chol, cellvar(prop) format(%9.2f)

sort bpress chol
gen bp = .
local labs 111.5 121.5 131.5 141.5 151.5 161.5 176.5 191.5
local i = 1
foreach val of local labs {
    replace bp = `val' in `i'/`=`i'+6'
    local i = `i' + 7
}

collapse (sum) hdis total, by(bp)
gen prop = hdis / total

blogit hdis total bp
summarize bp, meanonly
local min = r(min)
local max = r(max)

twoway (scatter prop bp, mcolor(black)) ///
  (function y = invlogit(_b[_cons] + _b[bp]*x), ///
    range(`min' `max') n(300) lcolor(cranberry*0.6) lpattern(solid) lwidth(medthick)), ///
  legend(off) xtitle("Blood pressure (mm Hg)") ytitle("Proportion CHD") ///
  caption("Observed vs. fitted proportions")

graph export "figs/fig-03-05.pdf", replace

* schoolinf
import delimited ../data/schoolinf.csv, clear
describe

twoway (lpolyci count days if days <= 120, ///
    degree(1) bwidth(15) n(100) fcolor(gs13) lwidth(none) clcolor(cranberry*0.6) ///
    clwidth(medthick)) (scatter count days if days <= 120, mcolor(black) ms(oh)), ///
  xscale(range(0 120)) xlabel(0(30)120) legend(off) xtitle("No. days") ///
  ytitle("No. students diagnosed")

graph export "figs/fig-03-06.pdf", replace

poisson count days

glm count days, family(poisson) link(log) scale(x2)

twoway (scatter count days if days <= 120, mcolor(black)) ///
  (function y = exp(_b[_cons] + _b[days]*x), ///
    range(0 120) n(300) lcolor(cranberry*0.6) lpattern(solid) lwidth(medthick)), ///
  xscale(range(0 120)) xlabel(0(30)120) legend(off) xtitle("No. days") ///
  ytitle("No. students diagnosed")

graph export "figs/fig-03-07.pdf", replace

* lung cancer data
import delimited ../data/lung.csv, clear

label define sex 1 "Male" 2 "Female"
label values sex sex

stset time, failure(status == 2)
list _t0 _t _d _st in 1/6

sts list, at(1(20)200)

sts graph, by(sex) censored(single) plot1opts(lcolor("70 130 180") lwidth(medthick)) ///
  plot2opts(lcolor("230 159 0") lwidth(medthick)) ci ///
  ci1opts(fcolor("70 130 180%25") lcolor(none)) ci2opts(fcolor("230 159 0%25") lcolor(none)) ///
  censopts(lcolor(gs6)) ///
  ylabel(0 "0%" .25 "25%" .5 "50%" .75 "75%" 1 "100%", ///
    angle(horizontal) notick grid glcolor(gs14) glpattern(solid)) ///
  xlabel(0(250)1000, notick grid glcolor(gs14) glpattern(solid)) yscale(noline) xscale(noline) ///
  graphregion(color(white)) plotregion(color(white)) ///
  legend(order(5 "Male" 6 "Female") cols(1) position(2) ring(0) symxsize(medium) ///
    region(lcolor(none) fcolor(none))) title("") xtitle("Followup time (hr.)") ///
  ytitle("Probability survival")

graph export "figs/fig-03-08.pdf", replace

sts test sex, logrank

stcox i.sex
stcox i.sex, strata(age)

* PBC
import delimited ../data/pbc.csv, clear

label define rx 1 "Placebo" 2 "DPCA"
label values rx rx
label define sex 0 "M" 1 "F"
label values sex sex

xtile age4 = age, nq(4)

tab status rx
tab status sex
tab status age4

log close
