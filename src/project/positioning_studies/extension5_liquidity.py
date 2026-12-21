"""Test two liquidity-related commodity factors on a common pricing sample."""
from pathlib import Path

import numpy as np
import pandas as pd

from . import extension4_sp_factor as sp
from project.asset_pricing import FACTORS
from project.extension1 import calendar_hac_fit, positioning_portfolio, release_calendar

from project.paths import study_settings

SETTINGS = study_settings("extension5_liquidity")

ROOT = sp.ROOT
OUT = ROOT / "results/extension/extension5_liquidity"
DAILY = ROOT / "data/raw/wrds_contracts/1969-01-01_2025-12-31"
KEYS = ["date", "paper_code"]


def weekly_flows():
    weekly = pd.read_parquet(ROOT / "data/processed/cftc_legacy_weekly.parquet")
    mapping = pd.read_csv(ROOT / "configs/cftc_map.csv", dtype={"market_code": "string"})
    weekly = weekly.merge(mapping, on="market_code", validate="many_to_one")
    weekly = weekly.loc[weekly.report_date.ge("1998-12-01")]
    weekly = weekly.merge(release_calendar(weekly.report_date), on="report_date",
                          validate="many_to_one").sort_values(["paper_code", "report_date"])
    if weekly.duplicated(["paper_code", "report_date"]).any():
        raise ValueError("Duplicate CFTC report")
    oi = pd.to_numeric(weekly.open_interest_all, errors="coerce")
    longs = pd.to_numeric(weekly.noncomm_positions_long_all, errors="coerce")
    shorts = pd.to_numeric(weekly.noncomm_positions_short_all, errors="coerce")
    weekly["oi"] = oi.where(oi.gt(0))
    weekly["net"] = (longs-shorts).where(longs.between(0, oi) & shorts.between(0, oi))
    past = weekly.groupby("paper_code")[["report_date", "availability_date", "oi", "net"]].shift()
    recent_pair = (weekly.report_date-past.report_date).dt.days.between(5, 9)
    weekly["flow"] = ((weekly.net-past.net)/past.oi).where(recent_pair)
    weekly["public"] = pd.concat([weekly.availability_date, past.availability_date], axis=1).max(
        axis=1, skipna=False)
    return weekly.dropna(subset=["flow", "public"])


def flow_signal(formations, weekly, delay):
    flows = weekly.assign(usable_date=weekly.public + pd.Timedelta(days=delay))
    flows["usable_date"] = flows.usable_date.astype(formations.cutoff.dtype)
    matched = pd.merge_asof(
        formations.sort_values("cutoff"),
        flows.sort_values(["usable_date", "report_date"])[
            ["paper_code", "usable_date", "report_date", "flow"]],
        by="paper_code", left_on="cutoff", right_on="usable_date", direction="backward",
        allow_exact_matches=False)
    fresh = (matched.cutoff-matched.report_date).dt.days.between(0, SETTINGS["flow_max_age_days"])
    matched = matched.loc[fresh & matched.formation_date.ne(pd.Timestamp("2013-10-31"))].copy()
    matched["score"] = -matched.flow
    assert matched.usable_date.lt(matched.cutoff).all()
    return matched[[*KEYS, "score", "cutoff", "usable_date", "report_date"]]


def impact_signal(formations):
    frames = []
    for code, group in formations.groupby("contrcode"):
        q = pd.read_parquet(DAILY / f"contrcode={int(code)}.parquet",
                            columns=["futcode", "date", "settlement", "volume", "open_interest"])
        q = q.loc[q.futcode.isin(group.selected_futcode)].drop_duplicates()
        q = q.loc[~q.duplicated(["futcode", "date"], keep=False)].sort_values(["futcode", "date"])
        by_contract = q.groupby("futcode")
        prev_price = by_contract.settlement.shift()
        prev_oi = by_contract.open_interest.shift()
        gap = (q.date-by_contract.date.shift()).dt.days
        valid = q.volume.gt(0) & prev_oi.gt(0) & q.settlement.gt(0) & prev_price.gt(0) & gap.between(1, 5)
        q["impact"] = (np.log(q.settlement.where(q.settlement.gt(0))/prev_price.where(prev_price.gt(0))).abs()
                       * prev_oi / q.volume.where(q.volume.gt(0))).where(valid)
        history = {key: frame.dropna(subset=["impact"]) for key, frame in q.groupby("futcode")}
        for row in group.itertuples():
            quotes = history.get(row.selected_futcode)
            if quotes is None:
                continue
            sample = quotes.loc[quotes.date.gt(row.cutoff-pd.Timedelta(days=SETTINGS["impact_lookback_days"]))
                                & quotes.date.lt(row.cutoff)]
            if len(sample) < SETTINGS["impact_min_quotes"] or row.cutoff-sample.date.max() > pd.Timedelta(days=SETTINGS["impact_max_age_days"]):
                continue
            frames.append(dict(date=row.date, paper_code=row.paper_code, cutoff=row.cutoff,
                               latest_quote=sample.date.max(), days=len(sample),
                               score=sample.impact.median()))
    result = pd.DataFrame(frames)
    assert result.latest_quote.lt(result.cutoff).all()
    return result


def factor(panel, signal, name):
    joined = panel.merge(signal[[*KEYS, "score"]], on=KEYS, validate="one_to_one")
    returns, membership = positioning_portfolio(joined.assign(delta_nc=joined.score))
    return returns.positioning_ls.rename(name), membership.assign(factor=name)


def run():
    panel = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    assets, factors = sp.pricing.strict_baseline_returns(panel.loc[panel.date.ge("1999-01-31")])
    target = panel.loc[panel.date.between("2000-01-31", "2025-12-31")].copy()
    target = target.loc[target.mapping_status.eq("verified") & target.selected_futcode.notna()]
    decision = target.formation_date.map(pd.offsets.BMonthEnd().rollback)
    target["cutoff"] = pd.concat([decision, target.entry_quote_date], axis=1).min(
        axis=1, skipna=False)
    target = target.dropna(subset=["cutoff"])
    target["selected_futcode"] = target.selected_futcode.astype("int64")
    impact = impact_signal(target)
    illiq, impact_members = factor(target, impact, "IMPACT")
    weekly = weekly_flows()
    joined_cases, members, signals = {}, [], []
    for case, delay in sp.CASES.items():
        signal = flow_signal(target, weekly, delay)
        flowing, flow_members = factor(target, signal, "LIQ_PROVISION")
        joined_cases[case] = assets.join(factors).join(illiq).join(flowing)
        members.append(flow_members.assign(case=case))
        signals.append(signal.assign(case=case))
    def shared_months(columns):
        baseline = joined_cases["baseline"].dropna(subset=columns).index
        delayed = joined_cases["release_buffer_7d"].dropna(subset=columns).index
        return baseline.intersection(delayed)

    required = [*assets.columns, *FACTORS]
    common = shared_months([*required, "IMPACT", "LIQ_PROVISION"])
    own_months = {name: shared_months([*required, name])
                  for name in ["IMPACT", "LIQ_PROVISION"]}
    summaries, profiles = [], []
    for case, data in joined_cases.items():
        for name, dates in own_months.items():
            if case != "baseline" and name == "IMPACT":
                continue
            for scope, index in [("joint", common), ("factor_matched", dates)]:
                matched = data.loc[index]
                rows, _, _ = sp.pricing.evaluate(matched, case, "strict", name)
                summaries.extend(dict(row, added_factor=name, scope=scope) for row in rows)
                for period, sample in [("train", matched.loc[:sp.pricing.SPLIT]),
                                       ("future", matched.loc[matched.index > sp.pricing.SPLIT])]:
                    fit = calendar_hac_fit(sample, name, FACTORS, 6).iloc[0]
                    profiles.append(dict(case=case, factor=name, period=period, scope=scope,
                                         months=len(sample), mean_ann_pp=1200*sample[name].mean(),
                                         sharpe_ann=np.sqrt(12)*sample[name].mean()/sample[name].std(),
                                         alpha_ann_pp=1200*fit.estimate, alpha_p=fit.p_two_sided))
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(summaries).to_csv(OUT/"pricing_summary.csv", index=False)
    pd.DataFrame(profiles).to_csv(OUT/"factor_profiles.csv", index=False)
    pd.concat(members+[impact_members.assign(case="market_data")]).to_parquet(
        OUT/"membership.parquet", index=False)
    pd.concat(signals).to_parquet(OUT/"flow_signal_audit.parquet", index=False)
    impact.to_parquet(OUT/"impact_signal_audit.parquet", index=False)
    pd.concat([frame[["IMPACT", "LIQ_PROVISION"]].reset_index().assign(case=case)
               for case, frame in joined_cases.items()]).to_csv(OUT/"factor_returns.csv", index=False)


def main():
    run()


if __name__ == "__main__":
    main()
