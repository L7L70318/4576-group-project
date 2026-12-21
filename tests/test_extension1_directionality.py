import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.sandwich_covariance import cov_hac
from scipy import stats

from project.extension1_directionality import (
    workings_t,monthly_design,three_step,granger_design,joint_hac_test,
    bidirectional_granger,local_projections,two_way_oos,longest_complete_block,
)


def simulated(n=400):
    rng=np.random.default_rng(4576)
    s=rng.normal(size=n);m=np.zeros(n)
    for i in range(1,n): m[i]=.2*m[i-1]+.8*s[i-1]+rng.normal(scale=.3)
    return pd.DataFrame({'m':m,'s':s,'AVG':rng.normal(size=n),'CARRY':rng.normal(size=n),'log_vix':rng.normal(size=n)},index=pd.date_range('1990-01-31',periods=n,freq='ME'))


def test_workings_t_branches_and_undefined_boundary():
    frame=pd.DataFrame({'comm_positions_long_all':[60,100,50,0,-10],
        'comm_positions_short_all':[100,60,50,0,60],
        'noncomm_positions_long_all':[80,40,20,0,20],
        'noncomm_positions_short_all':[40,80,20,0,20]})
    w=workings_t(frame)
    np.testing.assert_allclose(w.iloc[:2],[1.25,1.25])
    assert w.iloc[2:].isna().all()


def test_design_uses_next_month_and_preserves_missing_month():
    d=simulated(15).drop(pd.Timestamp('1990-06-30'))
    result=monthly_design(d)
    assert pd.isna(result.loc['1990-05-31','next_m'])
    assert pd.isna(result.loc['1990-06-30','m'])
    assert result.loc['1990-04-30','next_s']==d.loc['1990-05-31','s']


def test_screenshot_equations_use_identical_rows_and_correct_direction():
    d=simulated();d.loc[d.index[10],'s']=np.nan
    result,audit=three_step(d)
    assert result.nobs.nunique()==1
    groups=[set(g.formation_date) for _,g in audit.groupby('direction')]
    assert all(g==groups[0] for g in groups)
    forward=result[result.direction.eq('forward')&result.focus].iloc[0]
    reverse=result[result.direction.eq('reverse')&result.focus].iloc[0]
    assert abs(forward.estimate-.8)<.1 and forward.p_two_sided<.001
    assert reverse.p_two_sided>.01
    common=monthly_design(d).dropna(subset=['m','s','next_m','next_s'])
    independent=sm.OLS(common.next_s,sm.add_constant(common[['m','s']])).fit()
    assert np.isclose(reverse.estimate,independent.params['m'])


def test_joint_hac_wald_matches_independent_statsmodels():
    d,cols=granger_design(simulated(),3)
    row=joint_hac_test(d,'m',cols,['s_lag1','s_lag2','s_lag3'])
    fit=sm.OLS(d.m,sm.add_constant(d[cols])).fit()
    cov=cov_hac(fit,nlags=6,use_correction=False)
    idx=[list(fit.params.index).index(x) for x in ['s_lag1','s_lag2','s_lag3']]
    b=fit.params.iloc[idx].to_numpy();v=cov[np.ix_(idx,idx)]
    w=b@np.linalg.inv(v)@b
    assert np.isclose(row['wald_chi2'],w)
    assert np.isclose(row['p_two_sided'],stats.chi2.sf(w,3))


def test_granger_detects_simulated_forward_direction_without_swapping():
    result=bidirectional_granger(simulated(),3)
    assert result.loc[result.direction.eq('forward'),'p_two_sided'].iloc[0]<.001
    assert result.loc[result.direction.eq('reverse'),'p_two_sided'].iloc[0]>.01
    assert result.nobs.nunique()==1


def test_local_projection_one_month_matches_manual_regression():
    d=simulated()
    lp=local_projections(d,horizons=[0,1,2],history=3)
    x=d[['s','m']].copy()
    for lag in range(1,4):
        for var in ['m','s']: x[f'{var}_lag{lag}']=d[var].shift(lag)
    x['y']=d.m.shift(-1);x=x.dropna()
    fit=sm.OLS(x.y,sm.add_constant(x.drop(columns='y'))).fit()
    row=lp[lp.direction.eq('forward')&lp.horizon.eq(1)].iloc[0]
    assert np.isclose(row.estimate,fit.params['s'])
    assert np.isclose(row.response_to_001,.01*fit.params['s'])
    assert row.ci_low_001<row.response_to_001<row.ci_high_001


def test_two_way_oos_has_no_future_training_leakage():
    d=simulated(200)
    pred,_=two_way_oos(d,'1995-01-31')
    changed=d.copy();changed.loc[d.index[150]:,['m','s']]+=999
    pred2,_=two_way_oos(changed,'1995-01-31')
    pd.testing.assert_frame_equal(pred[pred.target_date<d.index[150]].reset_index(drop=True),pred2[pred2.target_date<d.index[150]].reset_index(drop=True))
    assert (pred.train_last_target<=pred.formation_date).all()
    assert (pred.formation_date<pred.target_date).all()


def test_adf_block_does_not_compress_calendar_gaps():
    s=pd.Series(np.arange(20.),index=pd.date_range('2000-01-31',periods=20,freq='ME'))
    s.iloc[5:8]=np.nan
    block=longest_complete_block(s)
    assert len(block)==12 and block.index.min()==s.index[8]
    assert block.index.equals(pd.date_range(block.index.min(),block.index.max(),freq='ME'))


def test_three_lag_oos_matches_manual_fit_and_common_training():
    d=simulated(180)
    pred,summary=two_way_oos(d,'1995-01-31',lag_order=3)
    row=pred[pred.direction.eq('forward')].iloc[0]
    design=monthly_design(d)
    for var in ['m','s']:
        for lag in [1,2]: design[f'{var}_lag{lag}']=design[var].shift(lag)
    cols=['m','m_lag1','m_lag2','s','s_lag1','s_lag2']
    train=design.loc[design.index<row.formation_date].dropna(subset=[*cols,'next_m','next_s'])
    fit=sm.OLS(train.next_m,sm.add_constant(train[cols])).fit()
    expected=np.r_[1.,design.loc[row.formation_date,cols].to_numpy()]@fit.params.to_numpy()
    assert np.isclose(row.augmented,expected)
    assert row.n_train==len(train)
    assert summary.benchmark.eq('own_ar3').all()
