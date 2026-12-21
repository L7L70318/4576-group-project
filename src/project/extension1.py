"""Proposal section 6: predictive positioning, with auditable calendar assumptions.

Dates on model rows are RETURN months; CFTC predictors are formed one month earlier.
This module never changes the replication inputs or treats inferred release dates as facts.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import shutil
import importlib.metadata
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
import yaml

from .paths import ROOT
from .portfolios import make_portfolios
from .data import momentum_signal

FACTORS = ['AVG', 'CARRY', 'CMOM']
CFTC_URL = 'https://www.cftc.gov/MarketReports/CommitmentsofTraders/'
SOURCES = {
    'normal_schedule': CFTC_URL + 'index.htm',
    'special_announcements': CFTC_URL + 'HistoricalSpecialAnnouncements/index.htm',
    'shutdown_2013': 'https://www.cftc.gov/PressRoom/PressReleases/6745-13',
    'shutdown_2019': 'https://www.cftc.gov/PressRoom/PressReleases/7864-19',
    'shutdown_2025': 'https://www.cftc.gov/PressRoom/PressReleases/9147-25',
    'clark_west': 'https://www.kansascityfed.org/documents/5368/pdf-RWP05-05.pdf',
}


def release_calendar(report_dates):
    """Reconstructed Friday calendar + explicit notices; NOT a verified PIT archive.

Holiday weeks use a conservative next-business-day buffer. Overrides are official
announced schedules (2019 catch-up is inferred from the stated Tue/Fri sequence).
Unresolved 2013 backlog reports are unavailable, not assigned invented exact dates.
"""
    dates = pd.DatetimeIndex(report_dates).unique().sort_values()
    holidays = set(USFederalHolidayCalendar().holidays(dates.min(), dates.max()+pd.Timedelta(days=15)))
    rows = []
    for report in dates:
        friday = report + pd.Timedelta(days=(4-report.day_of_week) % 7)
        release = friday
        status = 'normal_friday_assumption'
        # Holiday-adjacent releases are assumptions, intentionally separately labeled.
        if any(d in holidays for d in pd.date_range(friday-pd.Timedelta(days=4), friday)):
            release += pd.Timedelta(days=3)
            while release.day_of_week >= 5 or release in holidays:
                release += pd.Timedelta(days=1)
            status = 'holiday_week_buffer_assumption'
        rows.append([report, release, status, SOURCES['normal_schedule']])
    cal = pd.DataFrame(rows, columns=['report_date','availability_date','calendar_status','source'])
    def put(report, release, status, source):
        mask = cal.report_date.eq(pd.Timestamp(report))
        cal.loc[mask, ['availability_date','calendar_status','source']] = [pd.Timestamp(release),status,source]
    mask = cal.report_date.between('2013-10-08','2013-10-29')
    cal.loc[mask, 'availability_date'] = pd.NaT
    cal.loc[mask, 'calendar_status'] = 'unresolved_backlog_excluded'
    cal.loc[mask, 'source'] = SOURCES['shutdown_2013']
    put('2013-10-01','2013-10-25','official_announced',SOURCES['shutdown_2013'])
    reports = ['2018-12-24','2018-12-31', *pd.date_range('2019-01-08','2019-03-05',freq='W-TUE').strftime('%Y-%m-%d')]
    releases = sorted([*pd.date_range('2019-02-01','2019-03-08',freq='W-FRI'), *pd.date_range('2019-02-05','2019-03-05',freq='W-TUE')])
    for report, release in zip(reports, releases):
        put(report,release,'official_sequence_reconstructed',SOURCES['shutdown_2019'])
    reports = pd.date_range('2023-01-31','2023-03-14',freq='W-TUE')
    releases = ['2023-02-24','2023-03-03','2023-03-08','2023-03-10','2023-03-14','2023-03-16','2023-03-21']
    for report,release in zip(reports,releases):
        put(report,release,'official_actual_notice',SOURCES['special_announcements'])
    reports = ['2025-09-30','2025-10-07','2025-10-14','2025-10-21','2025-10-28','2025-11-04','2025-11-10','2025-11-18','2025-11-25','2025-12-02','2025-12-09','2025-12-16','2025-12-23']
    releases = ['2025-11-19','2025-11-21','2025-11-25','2025-12-02','2025-12-05','2025-12-09','2025-12-10','2025-12-12','2025-12-15','2025-12-17','2025-12-19','2025-12-23','2025-12-29']
    for report,release in zip(reports,releases):
        put(report,release,'official_announced',SOURCES['shutdown_2025'])
    for report,release in [('2025-01-07','2025-01-13'),('2021-06-15','2021-06-21'),('2020-12-21','2020-12-28'),('2015-06-30','2015-07-06'),('2014-12-23','2014-12-30'),('2014-07-01','2014-07-04')]:
        put(report,release,'official_notice',SOURCES['special_announcements'])
    return cal


def available_positions(weekly, calendar, settings, buffer_days=0):
    """Last available report before the month-end *business date*, no indefinite carry."""
    if calendar.report_date.duplicated().any():
        raise ValueError('Duplicate release calendar report date')
    d = weekly.merge(calendar, on='report_date', how='left', validate='many_to_one')
    if d.calendar_status.isna().any():
        raise ValueError('Incomplete calendar')
    d['usable_date'] = d.availability_date + pd.to_timedelta(buffer_days,unit='D')
    dates = pd.date_range(settings['position_history_start'], settings['end'], freq='ME')
    dates_frame = pd.DataFrame({'formation_date':dates})
    dates_frame['decision_date'] = dates.map(pd.offsets.BMonthEnd().rollback)
    frames=[]
    for code,g in d.groupby('paper_code'):
        g=g.dropna(subset=['usable_date']).sort_values(['usable_date','report_date']).drop_duplicates('usable_date',keep='last')
        a=pd.merge_asof(dates_frame,g.sort_values('usable_date'),left_on='decision_date',right_on='usable_date',direction='backward',allow_exact_matches=settings['allow_same_day_release'])
        a['paper_code']=code
        a['report_age_days']=(a.decision_date-a.report_date).dt.days
        a['eligible']=a.report_age_days.le(settings['max_report_age_days']) & ~a.formation_date.isin(pd.to_datetime(settings['unresolved_formation_months']))
        oi=a.open_interest_all.where(a.open_interest_all.gt(0))
        a['net_share']=((a.noncomm_positions_long_all-a.noncomm_positions_short_all)/oi).where(a.eligible)
        a['spec_share']=((a.noncomm_positions_long_all+a.noncomm_positions_short_all)/(2*oi)).where(a.eligible)
        a['delta_nc']=a.net_share.diff()
        frames.append(a)
    return pd.concat(frames,ignore_index=True)


def recursive_innovation(level, min_obs=36):
    """AR(1) forecast error at t; coefficients fit only on adjacent pairs ending <t."""
    level=level.sort_index().reindex(pd.date_range(level.index.min(),level.index.max(),freq='ME'))
    pairs=pd.DataFrame({'level':level,'lag':level.shift(1)})
    out=[]
    for date,row in pairs.iterrows():
        train=pairs.loc[pairs.index<date].dropna()
        record={'formation_date':date,'delta_spec':np.nan,'ar_nobs':len(train),'ar_last_training_date':train.index.max() if len(train) else pd.NaT,'ar_intercept':np.nan,'ar_rho':np.nan}
        if len(train)>=min_obs and row.notna().all():
            b=np.linalg.lstsq(np.c_[np.ones(len(train)),train.lag],train.level,rcond=None)[0]
            record.update(delta_spec=row.level-b[0]-b[1]*row.lag,ar_intercept=b[0],ar_rho=b[1])
        out.append(record)
    return pd.DataFrame(out).set_index('formation_date')


def calendar_hac_fit(frame, y, columns, lags=6, return_cov=False):
    """OLS with Bartlett HAC using calendar months, including holes as zero scores.

    No finite-sample correction; normal two-sided p-values. Reject rank deficiency.
    """
    d=frame[[y,*columns]].replace([np.inf,-np.inf],np.nan).dropna().sort_index()
    x=np.c_[np.ones(len(d)), d[columns].to_numpy(float)]
    if len(d)<=x.shape[1]+2 or np.linalg.matrix_rank(x)<x.shape[1]:
        raise ValueError('Insufficient observations or rank-deficient regression')
    z=d[y].to_numpy(float)
    b=np.linalg.lstsq(x,z,rcond=None)[0]; u=z-x@b
    scores=pd.DataFrame(x*u[:,None],index=d.index)
    if scores.index.duplicated().any(): raise ValueError('HAC requires one row per month')
    scores=scores.reindex(pd.date_range(d.index.min(),d.index.max(),freq='ME'),fill_value=0).to_numpy()
    meat=scores.T@scores
    for lag in range(1,min(lags,len(scores)-1)+1):
        cross=scores[lag:].T@scores[:-lag]
        meat+=(1-lag/(lags+1))*(cross+cross.T)
    bread=np.linalg.inv(x.T@x); cov=bread@meat@bread
    se=np.sqrt(np.maximum(np.diag(cov),0)); t=np.divide(b,se,out=np.full(len(b),np.nan),where=se>0)
    result=pd.DataFrame({'term':['const',*columns],'estimate':b,'se':se,'t':t,'p_two_sided':2*stats.norm.sf(abs(t))})
    result['nobs']=len(d); result['start']=d.index.min(); result['end']=d.index.max(); result['hac_lags']=lags
    result['r2']=1-u@u/np.sum((z-z.mean())**2) if np.ptp(z)>0 else np.nan
    return (result, cov) if return_cov else result


def panel_fit(panel, contemporaneous=True):
    controls=FACTORS if contemporaneous else ['lag_'+f for f in FACTORS]
    columns=['delta_nc','slope','momentum',*controls]
    d=panel.dropna(subset=['excess_return',*columns]).copy()
    dummy=pd.get_dummies(d.paper_code,prefix='fe',dtype=float)
    x=pd.concat([dummy,d[columns]],axis=1).astype(float)
    if np.linalg.matrix_rank(x)<x.shape[1]: raise ValueError('Rank deficient panel')
    fit=sm.OLS(d.excess_return.astype(float),x).fit(cov_type='cluster',cov_kwds={'groups':d.date,'use_correction':True},use_t=True)
    res=pd.DataFrame({'term':columns,'estimate':fit.params[columns],'se':fit.bse[columns],'t':fit.tvalues[columns],'p_two_sided':fit.pvalues[columns]}).reset_index(drop=True)
    res['nobs']=len(d); res['months']=d.date.nunique(); res['commodities']=d.paper_code.nunique();res['r2']=fit.rsquared
    res['start']=d.date.min();res['end']=d.date.max()
    return res


def positioning_portfolio(panel, k=5):
    """High minus low delta NC. Membership never uses future returns; fixed k legs."""
    weights=[]; records=[]
    for date,g in panel.groupby('date'):
        g=g[g.mapping_status.eq('verified') & g.selected_futcode.notna()].dropna(subset=['delta_nc']).sort_values(['delta_nc','paper_code'])
        if len(g)<2*k: continue
        low=g.head(k);high=g.tail(k)
        # If the boundary signal is tied, deterministic alphabetical allocation.
        for side,group,weight in [('long',high,1/k),('short',low,-1/k)]:
            for row in group.itertuples():
                weights.append({'date':date,'paper_code':row.paper_code,'weight':weight,'side':side,'signal':row.delta_nc,'excess_return':row.excess_return})
        r=pd.concat([high.excess_return/k,-low.excess_return/k])
        records.append({'date':date,'positioning_ls':r.sum() if r.notna().all() else np.nan,'n_available':len(g),'long_mean_signal':high.delta_nc.mean(),'short_mean_signal':low.delta_nc.mean()})
    return pd.DataFrame(records).set_index('date'),pd.DataFrame(weights)


def expanding_forecasts(frame, start, min_obs=60):
    """Common training/evaluation rows for all nested models; no full-sample scaling."""
    columns=['delta_spec',*['lag_'+f for f in FACTORS]]
    d=frame[['y',*columns]].dropna().sort_index()
    models={'historical_mean':[],'spec_only':['delta_spec'],'factors_only':columns[1:],'spec_plus_factors':columns}
    out=[]
    for date,row in d.loc[d.index>=pd.Timestamp(start)].iterrows():
        train=d.loc[d.index<date]
        if len(train)<min_obs: continue
        record={'date':date,'actual':row.y,'n_train':len(train),'train_end':train.index.max()}
        for name,cols in models.items():
            x=np.c_[np.ones(len(train)),train[cols].to_numpy()]
            if np.linalg.matrix_rank(x)<x.shape[1]: raise ValueError('Rank deficient expanding regression')
            b=np.linalg.lstsq(x,train.y,rcond=None)[0]
            record[name]=np.r_[1.,row[cols].to_numpy()]@b
        out.append(record)
    return pd.DataFrame(out).set_index('date')


def forecast_tests(predictions, lags=6):
    rows=[]
    for model,benchmark in [('spec_only','historical_mean'),('spec_plus_factors','historical_mean'),('spec_plus_factors','factors_only')]:
        d=predictions.dropna(subset=['actual',model,benchmark])
        e0=d.actual-d[benchmark];e1=d.actual-d[model]
        adjusted=e0**2-e1**2+(d[benchmark]-d[model])**2
        fit=calendar_hac_fit(adjusted.to_frame('cw'),'cw',[],lags).iloc[0]
        rows.append({'model':model,'benchmark':benchmark,'nobs':len(d),'start':d.index.min(),'end':d.index.max(),'r2_oos_percent':100*(1-np.sum(e1**2)/np.sum(e0**2)),'rmse':np.sqrt(np.mean(e1**2)),'cw_mean':adjusted.mean(),'cw_t':fit.t,'cw_p_one_sided':stats.norm.sf(fit.t),'hac_lags':lags})
    return pd.DataFrame(rows)


def build_inputs(settings, buffer_days=0):
    raw=pd.read_parquet(ROOT/'data/processed/cftc_legacy_weekly.parquet')
    mapping=pd.read_csv(ROOT/'configs/cftc_map.csv',dtype={'market_code':'string'})
    weekly=raw.merge(mapping,on='market_code',validate='many_to_one')
    weekly=weekly[weekly.report_date.ge(pd.Timestamp(settings['position_history_start'])-pd.Timedelta(days=60))].copy()
    if weekly.duplicated(['paper_code','report_date']).any(): raise ValueError('Duplicate CFTC input')
    for col in ['open_interest_all','noncomm_positions_long_all','noncomm_positions_short_all']:
        weekly[col]=pd.to_numeric(weekly[col],errors='coerce')
    cal=release_calendar(weekly.report_date)
    available=available_positions(weekly,cal,settings,buffer_days)
    agg=available.groupby('formation_date').agg(spec_level=('spec_share','mean'),n_commodities=('spec_share','count'))
    agg=agg.join(recursive_innovation(agg.spec_level,settings['ar_min_observations']))
    panel=pd.read_parquet(ROOT/'data/processed/commodity_monthly.parquet')
    if panel.duplicated(['paper_code','date']).any(): raise ValueError('Duplicate futures input')
    returns,unused=make_portfolios(panel,carry_policy='strict')
    factors=returns[['AVG','C5','M5']].rename(columns={'C5':'CARRY','M5':'CMOM'})
    # Calendar index kept before shifting; do not jump across missing C5 months.
    frame=factors.shift(1).add_prefix('lag_')
    frame['y']=factors.CMOM
    a=agg.copy();a.index=a.index+pd.offsets.MonthEnd(1)
    frame=frame.join(a)
    panel=panel.drop(columns='momentum',errors='ignore').merge(momentum_signal(panel),on=['paper_code','date'],how='left',validate='one_to_one')
    cols=['paper_code','formation_date','decision_date','report_date','availability_date','usable_date','calendar_status','report_age_days','net_share','delta_nc']
    panel=panel.merge(available[cols],on=['paper_code','formation_date'],how='left',validate='many_to_one')
    # A stale settlement used as entry may predate the last monthly CFTC signal.
    panel['signal_not_before_entry_quote']=~panel.usable_date.lt(panel.entry_quote_date)
    panel.loc[panel.signal_not_before_entry_quote,'delta_nc']=np.nan
    panel=panel.merge(factors.reset_index(),on='date',how='left',validate='many_to_one')
    panel=panel.merge(frame[['lag_'+f for f in FACTORS]].reset_index(),on='date',how='left',validate='many_to_one')
    for data in [frame]:
        data.drop(data.index[~data.index.to_series().between(settings['start'],settings['end'])],inplace=True)
    panel=panel[panel.date.between(settings['start'],settings['end'])].copy()
    assert (panel.formation_date < panel.date).all()
    used=panel.dropna(subset=['delta_nc'])
    assert (used.usable_date < used.entry_quote_date).all()
    assert (used.usable_date < used.decision_date).all() if not settings['allow_same_day_release'] else (used.usable_date <= used.decision_date).all()
    return panel,frame,factors,available,agg,cal


def run_case(out, settings, buffer_days=0):
    out.mkdir(parents=True,exist_ok=True)
    panel,frame,factors,available,agg,cal=build_inputs(settings,buffer_days)
    for name,data in [('commodity_predictors',panel),('factor_predictors',frame),('available_positions',available),('aggregate_ar_history',agg),('factors',factors)]:
        data.to_parquet(out/f'{name}.parquet',compression='zstd')
    cal.to_csv(out/'release_calendar_assumptions.csv',index=False)
    available.groupby(['paper_code']).agg(first_report=('report_date','min'),last_report=('report_date','max'),valid_changes=('delta_nc','count'),max_age_days=('report_age_days','max')).to_csv(out/'cftc_coverage.csv')
    frame.assign(complete=frame[['y','delta_spec',*['lag_'+f for f in FACTORS]]].notna().all(axis=1)).to_csv(out/'factor_sample_audit.csv')
    common=frame.dropna(subset=['y','delta_spec',*['lag_'+f for f in FACTORS]])
    periods={'full':common,'pre_2011_10':common.loc[:'2011-09-30'],'post_2011_10':common.loc['2011-10-31':], 'exclude_2008_2020_2022':common[~common.index.year.isin([2008,2020,2022])]}
    regression=[]
    for period,d in periods.items():
        for label,cols in [('eq8',['delta_spec']),('eq9',['delta_spec',*['lag_'+f for f in FACTORS]])]:
            for lag in settings['hac_lags']:
                regression.append(calendar_hac_fit(d,'y',cols,lag).assign(period=period,model=label))
    # Eq8 does not logically require CARRY availability: report its maximal sample too.
    for lag in settings['hac_lags']:
        regression.append(calendar_hac_fit(frame,'y',['delta_spec'],lag).assign(period='full',model='eq8_max_available_sample'))
    # Aggregate composition sensitivity: mean changes on adjacent observed commodity pairs.
    pair=available.sort_values(['paper_code','formation_date']).copy()
    pair['share_change']=pair.groupby('paper_code').spec_share.diff()
    change=pair.groupby('formation_date').share_change.mean()
    alt=frame.copy();change.index+=pd.offsets.MonthEnd(1);alt['delta_spec']=change.reindex(alt.index)
    regression.append(calendar_hac_fit(alt,'y',['delta_spec',*['lag_'+f for f in FACTORS]],settings['primary_hac_lags']).assign(period='full',model='eq9_matched_share_change_sensitivity'))
    reg=pd.concat(regression,ignore_index=True);reg.to_csv(out/'factor_predictive_regressions.csv',index=False)
    # Eq10 is an ex-post spanning regression; lagged-factor variant is predictive.
    panel_results=[]
    for name,d in [('all',panel),*list(panel.groupby('sector'))]:
        for contemporaneous in [True,False]:
            panel_results.append(panel_fit(d,contemporaneous).assign(sector=name,model='eq10_contemporaneous_factors' if contemporaneous else 'lagged_factor_predictive'))
    for sector in sorted(panel.sector.unique()):
        panel_results.append(panel_fit(panel[panel.sector.ne(sector)]).assign(sector='exclude_'+sector,model='eq10_contemporaneous_factors'))
    pr=pd.concat(panel_results,ignore_index=True)
    mask=pr.term.eq('delta_nc') & pr.model.eq('eq10_contemporaneous_factors') & ~pr.sector.str.startswith('exclude_')
    pr.loc[mask,'p_bh_sector_family']=multipletests(pr.loc[mask,'p_two_sided'],method='fdr_bh')[1]
    pr.to_csv(out/'commodity_panel_regressions.csv',index=False)
    port,w=positioning_portfolio(panel,settings['portfolio_leg_size'])
    port=port.reindex(pd.date_range(settings['start'],settings['end'],freq='ME')).rename_axis('date')
    w.to_parquet(out/'positioning_membership.parquet',index=False)
    port.to_parquet(out/'positioning_returns.parquet')
    stats_rows=[];alphas=[]
    for period,d in [('full',port),('pre_2011_10',port.loc[:'2011-09-30']),('post_2011_10',port.loc['2011-10-31':])]:
        r=d.positioning_ls.dropna()
        wealth=(1+r).cumprod();peak=wealth.cummax().clip(lower=1)
        stats_rows.append({'period':period,'nobs':len(r),'annual_mean_percent':1200*r.mean(),'annual_vol_percent':100*np.sqrt(12)*r.std(),'sharpe':np.sqrt(12)*r.mean()/r.std(),'min_month_percent':100*r.min(),'max_month_percent':100*r.max(),'max_drawdown_observed_months_percent':100*(wealth/peak-1).min(),'hit_rate_percent':100*r.gt(0).mean()})
        for lag in settings['hac_lags']:
            alphas.append(calendar_hac_fit(d.join(factors),'positioning_ls',FACTORS,lag).assign(period=period))
    pd.DataFrame(stats_rows).to_csv(out/'positioning_portfolio_statistics.csv',index=False)
    pd.concat(alphas,ignore_index=True).to_csv(out/'positioning_three_factor_alpha.csv',index=False)
    pred=expanding_forecasts(frame,settings['oos_start'],settings['oos_min_observations'])
    pred.to_csv(out/'expanding_forecasts.csv')
    tests=[]
    for period,d in [('expanding_2005',pred),('post_2011_10_expanding',pred.loc[settings['post_paper_start']:])]:
        for lag in settings['hac_lags']:
            tests.append(forecast_tests(d,lag).assign(period=period))
    pd.concat(tests,ignore_index=True).to_csv(out/'out_of_sample_tests.csv',index=False)
    # These are integrity checks, not evidence that publication dates are verified.
    checks=[('unique_panel_keys',not panel.duplicated(['date','paper_code']).any()),('forecast_training_precedes_target',bool((pred.train_end<pred.index).all())),('ar_training_precedes_signal',bool((agg.loc[agg.delta_spec.notna(),'ar_last_training_date']<agg.index[agg.delta_spec.notna()]).all())),('long_short_net_zero',bool(np.allclose(w.groupby('date').weight.sum(),0))),('long_short_gross_two',bool(np.allclose(w.groupby('date').weight.apply(lambda x:x.abs().sum()),2)))]
    pd.DataFrame(checks,columns=['check','passed']).to_csv(out/'integrity_checks.csv',index=False)
    if not all(value for _,value in checks): raise AssertionError(checks)
    return out


def run_extension1(output_dir=None):
    settings=yaml.safe_load((ROOT/'configs/extension1.yaml').read_text(encoding='utf-8'))
    out=Path(output_dir or ROOT/'results/extension/extension1_20261102').resolve();out.mkdir(parents=True,exist_ok=True)
    manifest={'started_utc':datetime.now(timezone.utc).isoformat(),'status':'running','settings':settings,'sources':SOURCES,'inputs':{},'versions':{x:importlib.metadata.version(x) for x in ['numpy','pandas','scipy','statsmodels','pyarrow']}}
    for path in [ROOT/'data/processed/commodity_monthly.parquet', ROOT/'data/processed/cftc_legacy_weekly.parquet',ROOT/'configs/cftc_map.csv',ROOT/'configs/extension1.yaml']:
        manifest['inputs'][str(path.relative_to(ROOT))]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}
    def save(): (out/'run_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    save()
    try:
        for buffer in settings['release_buffers_days']:
            print(f'Extension 1: availability buffer {buffer} days',flush=True)
            run_case(out/('baseline' if buffer==0 else f'release_buffer_{buffer}d'),settings,buffer)
        render_figures(out)
        write_summary(out,settings)
        snapshot=out/'source_snapshot';snapshot.mkdir(exist_ok=True)
        for path in [Path(__file__),ROOT/'configs/extension1.yaml',ROOT/'scripts/10_extension1.py',ROOT/'tests/test_extension1.py',ROOT/'report/extension1_design.md']:
            shutil.copy2(path,snapshot/path.name)
        manifest['status']='complete';manifest['finished_utc']=datetime.now(timezone.utc).isoformat();save()
        inventory=[{'file':str(p.relative_to(out)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(out.rglob('*')) if p.is_file() and p.name!='file_inventory.csv']
        pd.DataFrame(inventory).to_csv(out/'file_inventory.csv',index=False)
    except Exception as error:
        manifest['status']='failed';manifest['error']=repr(error);save();raise
    return out


def render_figures(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(10,7),layout='constrained')
    for folder,label in [('baseline','Reconstructed availability'),('release_buffer_7d','Extra 7-day delay')]:
        p=pd.read_csv(out/folder/'expanding_forecasts.csv',parse_dates=['date']).set_index('date')
        gains=(p.actual-p.historical_mean)**2-(p.actual-p.spec_plus_factors)**2
        axes[0].plot(gains.index,gains.cumsum(),label=label)
        r=pd.read_parquet(out/folder/'positioning_returns.parquet').positioning_ls
        # Do not bridge unavailable returns in a cumulative wealth curve.
        axes[1].plot(r.index,100*r.rolling(12,min_periods=12).sum(),label=label)
    axes[0].set(title='OOS cumulative squared-error improvement vs historical mean',ylabel='Cumulative loss improvement')
    axes[1].set(title='Positioning long-short: trailing 12-month sum of gross returns',ylabel='Return (%)')
    for ax in axes: ax.axhline(0,color='gray',lw=.8);ax.legend();ax.grid(alpha=.2)
    fig.savefig(out/'extension1_diagnostics.png',dpi=180);plt.close(fig)


def write_summary(out,settings):
    lines=['# Extension 1: predictive speculation','', 'Proposal Section 6 tests use a partly reconstructed release calendar. This limits their interpretation as real-time trading evidence.','', '|Calendar|Eq9 δ|HAC t|Two-sided p|Annual portfolio mean|Monthly three-factor alpha|Alpha p|OOS R² vs mean|One-sided CW p|','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    summary=[]
    for folder in ['baseline','release_buffer_7d']:
        reg=pd.read_csv(out/folder/'factor_predictive_regressions.csv');r=reg[(reg.period=='full')&(reg.model=='eq9')&(reg.term=='delta_spec')&(reg.hac_lags==settings['primary_hac_lags'])].iloc[0]
        port=pd.read_csv(out/folder/'positioning_portfolio_statistics.csv').iloc[0]
        alpha=pd.read_csv(out/folder/'positioning_three_factor_alpha.csv');a=alpha[(alpha.period=='full')&(alpha.term=='const')&(alpha.hac_lags==settings['primary_hac_lags'])].iloc[0]
        oos=pd.read_csv(out/folder/'out_of_sample_tests.csv');o=oos[(oos.period=='expanding_2005')&(oos.model=='spec_plus_factors')&(oos.benchmark=='historical_mean')&(oos.hac_lags==settings['primary_hac_lags'])].iloc[0]
        lines.append(f'|{folder}|{r.estimate:.4f}|{r.t:.3f}|{r.p_two_sided:.4f}|{port.annual_mean_percent:.2f}%|{100*a.estimate:.3f}%|{a.p_two_sided:.4f}|{o.r2_oos_percent:.2f}%|{o.cw_p_one_sided:.4f}|')
        summary.append({'case':folder,'delta_eq9':r.estimate,'t_eq9':r.t,'p_eq9':r.p_two_sided,'factor_n':r.nobs,'portfolio_mean_percent':port.annual_mean_percent,'alpha_month_percent':100*a.estimate,'alpha_p':a.p_two_sided,'alpha_n':a.nobs,'oos_r2_percent':o.r2_oos_percent,'cw_p':o.cw_p_one_sided,'oos_n':o.nobs})
    pd.DataFrame(summary).to_csv(out/'key_results.csv',index=False)
    main=summary[0]
    if main['p_eq9']>.05 and main['alpha_p']>.05 and main['oos_r2_percent']<0:
        lines+=['','These results do not support H4. The CMOM predictive coefficient and positioning alpha are insignificant, and the augmented model has higher out-of-sample error than the historical mean. The inference depends on the stated signal, coverage and release assumptions.']
    lines += ['',f"Primary Eq9 uses {main['factor_n']} months, portfolio alpha uses {main['alpha_n']}, and common-sample forecasts cover {main['oos_n']} months. Each test uses the available subset of 312 target months. Eq8 also reports the largest sample available without C5."]
    lines+=['','## Results files','', '- `baseline/` uses the assumed release calendar and official delay notices. `release_buffer_7d/` adds one week.','- `factor_predictive_regressions.csv` covers equations 8/9, HAC lags 3/6/12, subperiods, crisis-year exclusions and position changes for commodities observed in adjacent months.','- `commodity_panel_regressions.csv` covers equation 10 with commodity fixed effects and month-clustered errors, full and sector samples, leave-one-sector-out and lagged-factor comparisons, with BH-adjusted sector tests.','- `positioning_portfolio_statistics.csv` and `positioning_three_factor_alpha.csv` report gross returns, Sharpe and alpha for an equally weighted sort long the five largest position changes and short the five smallest.','- `expanding_forecasts.csv` and `out_of_sample_tests.csv` provide monthly forecasts, historical-mean and factor benchmarks, out-of-sample R² and one-sided Clark–West tests.','- Parquet files retain signals, recursive AR estimates, members and weights. Calendar and sample audit CSVs document gaps.','- `source_snapshot/` records the code and methodology. `run_manifest.json` records input hashes.','','## Interpretation and limitations','','1. Equation 10 uses contemporaneous factors for ex-post risk adjustment. A separate regression uses only lagged factors.','2. ΔSPEC uses an AR(1) estimated on information available at the time. Forecasts train on completed return months without full-sample residuals or standardization.','3. Report out-of-sample error and significance together. A significant CW test does not imply positive out-of-sample R². Report all sectors and specifications.','4. Cached CFTC data lack historical release vintages. Ordinary and holiday weeks use explicit release assumptions. October 2013 is excluded. A seven-day buffer tests timing sensitivity but cannot eliminate vintage uncertainty.','5. CFTC noncommercial status includes traders with different motives. Contract definitions, classification changes, listings and delistings, aggregate coverage and missing C5 affect inference.','6. Use WRDS second-nearby returns and the fixed strict C5/M5 rules. Report counts separately for portfolio statistics and matched alpha regressions. Returns exclude trading costs. Drawdowns span observed months only, with missing months left unfilled.','7. HAC uses a fixed six-month primary lag with 3/12-month checks. This differs from automatic Newey–West (1994) bandwidth. No additional bootstrap adjusts for estimation of the generated AR signal.','','See `source_snapshot/extension1_design.md` for definitions and prespecified choices.']
    (out/'README.md').write_text('\n'.join(lines),encoding='utf-8')
