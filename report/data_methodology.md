# Data methodology

## Coverage and sources

The futures request covers 1969–2025, the paper covers January 1970–September 2011 and the proposal covers 2000–2025. Actual histories are often shorter. WRDS tables are tr_ds_fut.wrds_fut_contract and wrds_contract_info. Use contrcode in configs/commodity_map.csv because tickers may repeat. BO and RR use a fixed series priority. WRDS code 3160 identifies WESTERN BARLEY in CAD per metric tonne and covers the authors' July 1994–May 2003 window. Propane covered September 1987–October 2006 in the paper. Available WRDS candidates are post-2007 OPIS/Argus swaps or later electronic contracts and are excluded. Legacy Lumber excludes the 2022 redesign. HU and RB remain separate, and the HO/ULSD specification difference is retained.

## Table Internet-I date conventions

Use vendor firstnoticedate when available and vendor lasttrddate for cash-settled contracts such as Feeder Cattle and Lean Hogs. For missing dates, Table Internet-I gives the prior month's last business day for grains, oilseeds and metals, and 10 or 7 business days before the delivery month's first business day for cocoa or coffee. Use the 15th for cotton and lumber, the prior month's 25th for crude oil, and the first business day for orange juice and sugar. For the first two business days use the first, and for days 4–10 use day 4. Preserve the other endpoint in convention_range_end. Each record discloses notice_source and notice_is_exact. The earlier convention-only rule is retained for before/after audits.

The last-trade convention is the last Thursday of the delivery month for Feeder Cattle and the 10th for Lean Hogs. US federal holidays approximate historical CME, ICE and Canadian exchange calendars. Terms such as “usually” and “around” leave historical first-notice dates uncertain. An approximate day is used as stated without an additional safety buffer.

The holding cutoff uses vendor expirationdate, then lasttrddate. If both are missing, the end of the delivery month is flagged as a separate assumption. Cash-settled contracts use the last-trade convention in the table.

## Quotes, contract selection and returns

Deduplicate quotes identical on all study fields. Exclude and count conflicting futcode/date groups. Retain missing or nonpositive settlements in the raw data and exclude them from monthly returns and log slopes. Zero volume and repeated prices alone do not invalidate a quote.

Use the last common quote date within seven days of calendar month-end for each series. All quotes on a curve share a date. Sort eligible contracts by delivery month and search from the second nearest for one whose notice and holding cutoffs follow the next month-end. Moving farther out when the second contract is unsafe is an implementation choice beyond the paper's examples.

Excess return is the ratio of consecutive month-end prices for the same futcode minus one, with no additional risk-free subtraction. A missing exit quote leaves the return missing. The return month is date and the entry month is formation_date. Slope is the log price ratio of the first two nearby quotes at formation. Momentum compounds the preceding six complete calendar months and preserves gaps.

## Portfolios

Select members using information available at formation. C1–C5 buy the k lowest slopes and sell the k highest across the full cross section regardless of sign. This better reflects the paper's 501-month coverage. The replication diagnostics retain the strict-sign comparison. P1/P2 split negative slopes and P3/P4 split positive slopes. M1–M5 use the momentum extremes and Q1–Q5 are quintiles. Save AVG, the four proposal sector portfolios and formation weights. Missing exit returns do not trigger retrospective reweighting.

## Auxiliary data

The 1986–2025 CFTC Legacy futures-only annual snapshots retain all markets. Use configs/cftc_map.csv for matching. Net noncommercial share is (long−short)/OI and the proposal participation share is (long+short)/(2OI). Working’s T and hedging pressure follow their separate appendix definitions. Report-date monthly files support descriptive analysis. The release-date preparation path requires a complete official calendar. It uses positioning.align_releases for as-of alignment and does not fill missing historical dates by adding three days to Tuesday.

Cboe VIX retains daily values and actual month-end observation dates without full-sample standardization. The G20 proxy averages absolute daily returns across 19 WRDS local-currency country indices, then across days of the month. A separate proposal proxy takes the square root of summed squared equally weighted daily returns. These indices approximate the authors' index universe. DAX includes dividends, country coverage varies and Russia has suspensions. Gaps over seven days produce missing returns, with no filling during suspensions.

FRED's USREC, INDPRO, DTWEXBGS, TEDRATE, TB3MS, BAA and AAA are revised snapshots. Take the last available observation within each month without forward filling. USREC is a retrospective cycle label. INDPRO covers US industrial production and cannot substitute for G7 production or a real-time vintage.

Sources: [CFTC](https://publicreporting.cftc.gov/w/6dca-aqww/default), [Cboe](https://www.cboe.com/tradable_products/vix/vix_historical_data), [FRED](https://fred.stlouisfed.org/).

## Comparisons and statistics

The optional author .xls is a TSV benchmark with 12,207 rows, 29 commodities, 501 months and two missing slopes. Match by commodity and month with both returns available. Save differences in basis points, MAE, RMSE, row-level prices and contracts, extreme errors and ±1-month timing checks. Pooled and per-commodity means, SDs, minima, maxima and quantiles use identical matched samples. Monthly returns are percentages without annualization. Pooled observations do not form a portfolio return.

Check coverage against Internet-I. The 29 Internet-II targets are in configs/internet_II_targets.csv. The authors' sample counts and annualized means, SDs and Sharpe ratios match the published rounding. Descriptive contango frequency includes zero (>=0). Formal carry portfolios rank the entire cross section. The author file lacks open interest, raw daily prices and contract IDs. The replication scripts generate Table 3, Figure 2 and Table 8.

## Rebuilding and storage

The first four notebooks support inspection. Package code generates the formal results with `python run_all.py`. Use `--offline` with raw snapshots. Raw files have source and SHA-256 sidecars. Interim and processed data and results can be rebuilt. Git includes derived replication tables and figures. Credentials come from an external pgpass file or a secure terminal prompt. Local exploration and cleanup records are under the Git-ignored processing_exploration directory.
