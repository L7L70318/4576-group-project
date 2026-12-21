# Extension 1: Weekly positioning around month-end momentum formation

Fix the five winners and five losers at each month's last weekday using six-month returns. At each weekly cutoff, use the last report published before that date with a report age of at most 21 days. Use the reconstructed direction-A calendar and a seven-day buffer. Under each calendar, rank only commodities with visible positions at that month-end. The return signal remains monthly.

The path covers weeks −4 to +8 and uses formation months with all cutoffs available. Interval tests require both endpoints for all ten commodities and a later report date at the second endpoint. Use HAC(6) across months. Within each metric and release calendar, adjust the nine interval and paired comparisons with Holm. The plot shows pointwise 95% confidence intervals.

| Winner-minus-loser long-share change (percentage points) | Baseline | Extra 7 days |
|---|---:|---:|
| Month-end to week 4 | −0.294 | +0.070 |
| Month-end to week 8 | −0.924 | −0.595 |
| Disjoint endpoints: weeks 1 to 4 less weeks −4 to −1 | −0.578 | −0.284 |

Week 4 depends on release timing. The week-8 gap is significant under both calendars (Holm p about 1.8e−10 and 5.8e−6). The disjoint-endpoint difference also remains significant under the extra delay (Holm p about 0.0035). The path peaks around weeks 2–3 and then declines. Pre-formation position changes overlap the momentum ranking period, so the path describes timing.

A symmetric decomposition of L/(2OI) separates the long-contract count L and open interest OI. Over weeks 0–8 the baseline relative decline of −0.924 percentage points comprises −1.478 from contract counts and +0.553 from open interest. With delayed release the corresponding values are −0.595, −1.031 and +0.436. The denominator offsets part of the decline under both calendars. Position snapshots do not establish a causal price impact.

Run `python scripts/16_extension1_weekly_positioning.py`. Outputs include the [path plot](../results/extension/extension1_weekly_positioning/weekly_positioning.png), [interval estimates](../results/extension/extension1_weekly_positioning/weekly_intervals.csv) and [weekly path](../results/extension/extension1_weekly_positioning/weekly_path.csv).
