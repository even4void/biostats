version 13
set more off
set scheme plotplain
log using hand03, replace

* birthwt
webuse lbw, clear
describe
codebook, compact

replace lwt = lwt * 0.45

label define race_lbl 1 "white" 2 "black" 3 "other"
label values race race_lbl

label define smoke_lbl 0 "non-smoker" 1 "smoker"
label values smoke smoke_lbl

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
    label define lwt3_lbl 1 "[`:di %3.1f r(c_1)', `:di %3.1f r(c_2)')" 2 ///
      "[`:di %3.1f r(c_2)', `:di %3.1f r(c_3)')" 3 "[`:di %3.1f r(c_3)', `:di %4.1f r(c_4)']"
    label values lwt3 lwt3_lbl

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

preserve
    summarize lwt, meanonly
    local lwt_min = floor(r(min))
    local lwt_max = ceil(r(max))
    local lwt_val = `lwt_max' - `lwt_min' + 1

    levelsof race, local(races)
    local n_races : word count `races'
    local n_eff = `n_races' * `lwt_val'

    clear
    set obs `n_eff'
    egen race = seq(), from(1) to(`n_races')
    bysort race: gen lwt = (`lwt_min' - 1) + _n
    gen smoke = 1
    gen ui = 1

    estimates restore m
    predict yhat, pr

    local labs = round(`lwt_min' + 0.25 * (`lwt_max' - `lwt_min'))
    gen str10 clab = ""
    replace clab = "white" if race == 1 & lwt == `labs'
    replace clab = "black" if race == 2 & lwt == `labs'
    replace clab = "other" if race == 3 & lwt == `labs'

    twoway (line yhat lwt if race == 1, lcolor("209 137 117") lpattern(solid) lwidth(medthick)) ///
      (line yhat lwt if race == 2, lcolor("143 209 117") lpattern(solid) lwidth(medthick)) ///
      (line yhat lwt if race == 3, lcolor("63 45 84") lpattern(solid) lwidth(medthick)) ///
      (scatter yhat lwt if race == 1 & lwt == `labs', ///
      msymbol(none) mlabel(clab) mlabpos(6) mlabcolor("209 137 117")) ///
      (scatter yhat lwt if race == 2 & lwt == `labs', ///
      msymbol(none) mlabel(clab) mlabpos(6) mlabcolor("143 209 117")) ///
      (scatter yhat lwt if race == 3 & lwt == `labs', ///
      msymbol(none) mlabel(clab) mlabpos(6) mlabcolor("63 45 84")), legend(off) ///
      xtitle("Mother weight (kg)") ytitle("Pr(low = 1)") caption("Predicted response curves")
    graph export "figs/fig-03-03.pdf", replace
restore

log close
