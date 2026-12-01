* Standalone reconstruction of the two payment-share samples and weighted means.
* Stata 14 or later; no user-written commands or internet access required.
* From the package root: do "scripts/reproduce.do"
* Or supply the package directory: do "C:/path/scripts/reproduce.do" "C:/path"
version 14.0
clear all
set more off
args root
if `"`root'"' == "" local root "."
cd `"`root'"'
capture mkdir "results"
capture log close
log using "results/stata_replication.log", text replace

tempname handle
postfile `handle' str32 model long n countries positive_n double mean_share_pct zero_fraction mean_positive_share_pct using "results/stata_means.dta", replace

foreach model in share_market positive_share_market {
    use "data/wbes_share_source.dta", clear
    keep if valid_market == 1
    drop if missing(share) | missing(log_employment) | missing(year)
    drop if country == "" | market == ""
    if "`model'" == "positive_share_market" keep if share > 0
    egen long cell = group(market year)

    * Original support filters: >=5 complete observations per cell,
    * >=30 per country, iterated until no observations are removed.
    local changed = 1
    while `changed' {
        local before = _N
        bysort cell: generate long cell_n = _N
        keep if cell_n >= 5
        drop cell_n
        bysort country: generate long country_n = _N
        keep if country_n >= 30
        drop country_n
        local changed = (_N != `before')
    }
    egen byte country_tag = tag(country)
    quietly count if country_tag
    local G = r(N)
    local N = _N
    bysort country: generate double analysis_weight = `N'/`G'/_N
    generate byte is_zero = (share == 0)
    quietly count if share > 0
    local Npos = r(N)
    quietly summarize share [aw=analysis_weight], meanonly
    local m = r(mean)
    quietly summarize is_zero [aw=analysis_weight], meanonly
    local z = r(mean)
    quietly summarize share if share > 0 [aw=analysis_weight], meanonly
    local mp = r(mean)
    assert abs(`m' - (1-`z')*`mp') < 1e-10

    if "`model'" == "share_market" {
        assert `N' == 141383
        assert `G' == 116
        assert `Npos' == 15097
        assert abs(`m' - 1.2027762651729736) < 1e-10
        assert abs(`z' - 0.8634484286600455) < 1e-10
        assert abs(`mp' - 8.808219878909924) < 1e-10
    }
    else {
        assert `N' == 12927
        assert `G' == 68
        assert `Npos' == 12927
        assert abs(`mp' - 9.071737201107895) < 1e-10
    }
    post `handle' ("`model'") (`N') (`G') (`Npos') (`m') (`z') (`mp')
    display as result "`model': mean positive share = " %18.12f `mp' "% of annual sales"
}
postclose `handle'
use "results/stata_means.dta", clear
format mean_share_pct zero_fraction mean_positive_share_pct %18.12f
export delimited using "results/stata_means.csv", replace
list, noobs abbreviate(32)
log close
