import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.sandwich_covariance import cov_hac

from project.extension1 import (
    available_positions, calendar_hac_fit, expanding_forecasts, forecast_tests,
    panel_fit, positioning_portfolio, recursive_innovation, release_calendar,
)


def test_hac_matches_independent_statsmodels_on_complete_calendar():
    rng=np.random.default_rng(4576)
    d=pd.DataFrame(rng.normal(size=(120,3)),columns=['y','x1','x2'],index=pd.date_range('2000-01-31',periods=120,freq='ME'))
    actual=calendar_hac_fit(d,'y',['x1','x2'],6)
    fit=sm.OLS(d.y,sm.add_constant(d[['x1','x2']])).fit()
    np.testing.assert_allclose(actual.estimate,fit.params,atol=1e-12)
    np.testing.assert_allclose(actual.se,np.sqrt(np.diag(cov_hac(fit,nlags=6,use_correction=False))),atol=1e-12)


def test_hac_does_not_compress_missing_calendar_months():
    rng=np.random.default_rng(42)
    d=pd.DataFrame({'y':rng.normal(size=40)},index=pd.date_range('2000-01-31',periods=40,freq='2ME'))
    fit=calendar_hac_fit(d,'y',[],1)
    # At lag 1 all calendar score products are zero (observations alternate months).
    expected=np.sqrt(np.sum((d.y-d.y.mean())**2))/len(d)
    assert np.isclose(fit.se.iloc[0],expected)


def test_recursive_ar_never_uses_future_or_crosses_calendar_gaps():
    idx=pd.date_range('1995-01-31',periods=100,freq='ME')
    level=pd.Series(np.random.default_rng(4).normal(size=100),index=idx)
    old=recursive_innovation(level,20)
    altered=level.copy();altered.iloc[70:]+=100
    new=recursive_innovation(altered,20)
    pd.testing.assert_frame_equal(old.iloc[:70],new.iloc[:70])
    level.iloc[50]=np.nan
    with_gap=recursive_innovation(level,20)
    assert with_gap.delta_spec.iloc[50:52].isna().all()
    assert (old.loc[old.delta_spec.notna(),'ar_last_training_date']<old.index[old.delta_spec.notna()]).all()


def test_backlogs_and_same_day_release_are_not_available_early():
    cal=release_calendar(pd.to_datetime(['2025-09-23','2025-09-30','2025-10-07','2023-01-31']))
    assert cal.set_index('report_date').loc['2025-09-30','availability_date']==pd.Timestamp('2025-11-19')
    assert cal.set_index('report_date').loc['2023-01-31','availability_date']==pd.Timestamp('2023-02-24')
    weekly=pd.DataFrame({'paper_code':['A','A'],'report_date':pd.to_datetime(['2025-09-23','2025-09-30']), 'open_interest_all':[100,100],'noncomm_positions_long_all':[50,90],'noncomm_positions_short_all':[10,10]})
    cfg={'position_history_start':'2025-09-30','end':'2025-11-30','allow_same_day_release':False,'max_report_age_days':35,'unresolved_formation_months':[]}
    a=available_positions(weekly,cal,cfg)
    assert a.iloc[0].report_date==pd.Timestamp('2025-09-23')
    assert a.iloc[1].report_date==pd.Timestamp('2025-09-23')
    assert pd.isna(a.iloc[1].net_share)  # stale, never substitute unpublished Sept 30
    assert a.iloc[2].report_date==pd.Timestamp('2025-09-30')
    cal.loc[cal.report_date.eq(pd.Timestamp('2025-09-30')),'availability_date']=pd.Timestamp('2025-09-30')
    assert available_positions(weekly,cal,cfg).iloc[0].report_date==pd.Timestamp('2025-09-23')


def test_portfolio_selection_ignores_missing_and_changed_future_returns():
    p=pd.DataFrame({'date':pd.Timestamp('2000-01-31'),'paper_code':list('ABCDEFGHIJKL'),'mapping_status':'verified','selected_futcode':1,'delta_nc':np.arange(12),'excess_return':np.arange(12)/100})
    r,w=positioning_portfolio(p)
    p.loc[p.paper_code.eq('L'),'excess_return']=np.nan
    r2,w2=positioning_portfolio(p)
    pd.testing.assert_frame_equal(w.drop(columns='excess_return'),w2.drop(columns='excess_return'))
    assert pd.isna(r2.positioning_ls.iloc[0])
    assert np.isclose(w.weight.sum(),0) and np.isclose(w.weight.abs().sum(),2)
    assert np.isclose(r.positioning_ls.iloc[0],.07)


def test_expanding_forecast_prefix_is_unchanged_by_future_data():
    dates=pd.date_range('2000-01-31',periods=110,freq='ME')
    d=pd.DataFrame(np.random.default_rng(91).normal(size=(110,5)),index=dates,columns=['y','delta_spec','lag_AVG','lag_CARRY','lag_CMOM'])
    p=expanding_forecasts(d,'2005-01-31',60)
    d.loc[dates[85]:,'y']+=1000
    p2=expanding_forecasts(d,'2005-01-31',60)
    pd.testing.assert_frame_equal(p.loc[:dates[84]],p2.loc[:dates[84]])
    assert (p.train_end<p.index).all()


def test_clark_west_adjustment_and_direction():
    dates=pd.date_range('2000-01-31',periods=120,freq='ME')
    rng=np.random.default_rng(98); signal=rng.normal(size=120);y=signal+rng.normal(scale=.1,size=120)
    p=pd.DataFrame({'actual':y,'historical_mean':np.zeros(120),'spec_only':signal,'factors_only':.2*signal,'spec_plus_factors':signal},index=dates)
    t=forecast_tests(p,6).iloc[0]
    expected=y**2-(y-signal)**2+signal**2
    assert np.isclose(t.cw_mean,expected.mean())
    assert t.r2_oos_percent>90 and t.cw_p_one_sided<.01


def test_panel_fixed_effects_matches_within_estimator_and_manual_month_cluster():
    rng=np.random.default_rng(3);n=360
    d=pd.DataFrame({'date':np.repeat(pd.date_range('2000-01-31',periods=120,freq='ME'),3),'paper_code':list('ABC')*120})
    cols=['delta_nc','slope','momentum','AVG','CARRY','CMOM']
    for c in cols: d[c]=rng.normal(size=n)
    d['excess_return']=d.paper_code.map({'A':1.,'B':-1.,'C':2.})+.3*d.delta_nc+rng.normal(scale=.1,size=n)
    result=panel_fit(d)
    demean=d[['excess_return',*cols]]-d.groupby('paper_code')[['excess_return',*cols]].transform('mean')
    b=np.linalg.lstsq(demean[cols],demean.excess_return,rcond=None)[0]
    np.testing.assert_allclose(result.estimate,b,atol=1e-12)
    x=np.c_[pd.get_dummies(d.paper_code,dtype=float).to_numpy(),d[cols]]
    beta=np.linalg.lstsq(x,d.excess_return,rcond=None)[0];u=d.excess_return.to_numpy()-x@beta
    score=pd.DataFrame(x*u[:,None]).groupby(d.date).sum().to_numpy()
    bread=np.linalg.inv(x.T@x);g=d.date.nunique();k=x.shape[1]
    cov=bread@score.T@score@bread*(g/(g-1))*((n-1)/(n-k))
    np.testing.assert_allclose(result.se,np.sqrt(np.diag(cov))[-6:],atol=1e-12)
