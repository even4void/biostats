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

twoway (scatter bwt lwt if low == 0, mcolor(gs8)) (scatter bwt lwt if low == ///
  1, mcolor(cranberry*0.6)) (lowess bwt lwt, bwidth(0.8) lcolor(gs5)), ///
  by(race, cols(3) legend(off) note("")) xtitle("Mother weight (kg)") ///
  ytitle("Baby weight (g)")
graph export "figs/fig-03-01.pdf", replace

table1, by(low) vars(age contn %4.1f \ lwt contn %4.1f\ race cat \ smoke cat \ ht bin \ ///
  ui bin \ ftv cat)

log close


