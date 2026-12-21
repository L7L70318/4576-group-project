"""Bidirectional predictive evidence, not structural causal identification.

Main definition: Paper section 6.2 eq(10) noncommercial share.
Working's T is footnote 14's alternative, NOT the paper's main measure.
All shifts use a complete monthly calendar. Original extension outputs are preserved.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
import importlib.metadata

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.tsa.stattools import adfuller
import yaml

from .paths import ROOT
from .extension1 import build_inputs, recursive_innovation, calendar_hac_fit


def workings_t(frame):
    """Appendix formula. Exact equality is undefined there: keep it missing."""
    cl=pd.to_numeric(frame.comm_positions_long_all,errors='coerce')
    cs=pd.to_numeric(frame.comm_positions_short_all,errors='coerce')
    nl=pd.to_numeric(frame.noncomm_positions_long_all,errors='coerce')
    ns=pd.to_numeric(frame.noncomm_positions_short_all,errors='coerce')
    numerator=ns.where(cs.gt(cl),nl.where(cl.gt(cs)))
    valid=(cl+cs).gt(0)&cl.ge(0)&cs.ge(0)&nl.ge(0)&ns.ge(0)
    return (1+numerator/(cl+cs)).where(valid)


def monthly_design(data, signal='s'):
    """Formation-month rows with current and next values; no compressed gaps."""
    d=data.sort_index().reindex(pd.date_range(data.index.min(),data.index.max(),freq='ME')).copy()
    if signal!='s': d['s']=d[signal]
    d['next_m']=d.m.shift(-1);d['next_s']=d.s.shift(-1)
    d['target_date']=d.index+pd.offsets.MonthEnd(1)
    return d.rename_axis('formation_date')


def three_step(data, hac=6, controlled=False):
    """Identical formation rows for all three equations within each specification."""
    d=monthly_design(data)
    extra=['AVG','CARRY','log_vix'] if controlled else []
    required=['m','s','next_m','next_s',*extra]
    d=d.dropna(subset=required)
    specs=[('contemporaneous','m',['s',*extra],'s'),
           ('forward','next_m',['s','m',*extra],'s'),
           ('reverse','next_s',['m','s',*extra],'m')]
    results=[]; audit=[]
    for direction,y,cols,focus in specs:
        fit=calendar_hac_fit(d,y,cols,hac)
        fit['direction']=direction;fit['focus']=fit.term.eq(focus)
        fit['controls']='AVG_CARRY_logVIX' if controlled else 'screenshot'
        fit['outcome']=y
        results.append(fit)
        audit.append(d[required+['target_date']].assign(direction=direction))
    result=pd.concat(results,ignore_index=True)
    result.loc[result.focus,'p_holm_three_steps']=multipletests(result.loc[result.focus,'p_two_sided'],method='holm')[1]
    return result,pd.concat(audit).reset_index()


def granger_design(data,p,controlled=False):
    d=data.reindex(pd.date_range(data.index.min(),data.index.max(),freq='ME')).copy()
    cols=[]
    for lag in range(1,p+1):
        for var in ['m','s']:
            col=f'{var}_lag{lag}';d[col]=d[var].shift(lag);cols.append(col)
    if controlled:
        for var in ['AVG','CARRY','log_vix']:
            col=var+'_lag1';d[col]=d[var].shift(1);cols.append(col)
    return d.dropna(subset=['m','s',*cols]),cols


def joint_hac_test(frame,y,cols,restricted,hac=6):
    fit,cov=calendar_hac_fit(frame,y,cols,hac,return_cov=True)
    indices=[fit.term.tolist().index(x) for x in restricted]
    beta=fit.estimate.to_numpy()[indices];vcov=cov[np.ix_(indices,indices)]
    if np.linalg.matrix_rank(vcov)<len(indices): raise ValueError('Singular Wald restriction covariance')
    w=float(beta@np.linalg.solve(vcov,beta))
    return {'wald_chi2':w,'df':len(indices),'p_two_sided':stats.chi2.sf(w,len(indices)),
            'nobs':int(fit.nobs.iloc[0]),'start':fit.start.iloc[0],'end':fit.end.iloc[0],
            'sum_cross_lag_coefficients':float(beta.sum()),
            'cross_lag_coefficients_json':json.dumps(dict(zip(restricted,beta.tolist())))}


def bidirectional_granger(data,p,hac=6,controlled=False):
    d,cols=granger_design(data,p,controlled)
    rows=[]
    for y,cause,direction in [('m','s','forward'),('s','m','reverse')]:
        row=joint_hac_test(d,y,cols,[f'{cause}_lag{i}' for i in range(1,p+1)],hac)
        rows.append(dict(row,direction=direction,lag_order=p,hac_lags=hac,controls='AVG_CARRY_logVIX' if controlled else 'bivariate'))
    result=pd.DataFrame(rows)
    result['p_holm_two_directions']=multipletests(result.p_two_sided,method='holm')[1]
    return result


def local_projections(data,horizons=range(7),history=3,hac=6):
    """Reduced-form point-horizon associations; no orthogonalized structural shock.

    h>=1 conditions on today's outcome; h=0 conditions on lagged histories only.
    Scaled for a +0.01-unit predictor movement. Confidence intervals are pointwise.
    """
    base=data.reindex(pd.date_range(data.index.min(),data.index.max(),freq='ME')).copy()
    histories=[]
    for lag in range(1,history+1):
        for var in ['m','s']:
            col=f'{var}_lag{lag}';base[col]=base[var].shift(lag);histories.append(col)
    rows=[]
    for direction,cause,outcome in [('forward','s','m'),('reverse','m','s')]:
        for h in horizons:
            d=base.copy();d['outcome_h']=d[outcome].shift(-h)
            controls=[cause,*histories]+([outcome] if h>0 else [])
            fit=calendar_hac_fit(d,'outcome_h',controls,max(hac,h))
            row=fit.loc[fit.term.eq(cause)].iloc[0].to_dict()
            row.update(direction=direction,horizon=h,response_to_001=row['estimate']*.01,
                       ci_low_001=(row['estimate']-stats.norm.ppf(.975)*row['se'])*.01,
                       ci_high_001=(row['estimate']+stats.norm.ppf(.975)*row['se'])*.01)
            rows.append(row)
    result=pd.DataFrame(rows)
    for direction in ['forward','reverse']:
        mask=result.direction.eq(direction)
        result.loc[mask,'p_holm_horizons']=multipletests(result.loc[mask,'p_two_sided'],method='holm')[1]
    return result


def two_way_oos(data,start='2005-01-31',min_obs=60,hac=6,lag_order=1):
    """Forecast both next-month variables vs own-AR benchmark on common rows.

    At formation t, training outcomes end <=t (training formation rows <t).
    """
    d=monthly_design(data)
    histories={'m':['m'],'s':['s']}
    for lag in range(1,lag_order):
        for var in ['m','s']:
            col=f'{var}_lag{lag}';d[col]=d[var].shift(lag);histories[var].append(col)
    d=d.dropna(subset=[*histories['m'],*histories['s'],'next_m','next_s'])
    predictions=[]
    for date,row in d.loc[d.index>=pd.Timestamp(start)].iterrows():
        train=d.loc[d.index<date]
        if len(train)<min_obs: continue
        for direction,y,own,cross in [('forward','next_m','m','s'),('reverse','next_s','s','m')]:
            record={'formation_date':date,'target_date':row.target_date,'direction':direction,'lag_order':lag_order,
                    'actual':row[y],'n_train':len(train),'train_last_target':train.target_date.max()}
            for label,cols in [('own_ar',histories[own]),('augmented',histories[own]+histories[cross])]:
                x=np.c_[np.ones(len(train)),train[cols].to_numpy()]
                b=np.linalg.lstsq(x,train[y],rcond=None)[0]
                record[label]=np.r_[1.,row[cols].to_numpy()]@b
            predictions.append(record)
    predictions=pd.DataFrame(predictions)
    rows=[]
    for direction,g in predictions.groupby('direction'):
        g=g.set_index('target_date')
        e0=g.actual-g.own_ar;e1=g.actual-g.augmented
        adj=e0**2-e1**2+(g.own_ar-g.augmented)**2
        fit=calendar_hac_fit(adj.to_frame('adjusted_loss'),'adjusted_loss',[],hac).iloc[0]
        rows.append({'direction':direction,'nobs':len(g),'start':g.index.min(),'end':g.index.max(),
                     'r2_oos_percent':100*(1-(e1**2).sum()/(e0**2).sum()),'cw_t':fit.t,
                     'cw_p_one_sided':stats.norm.sf(fit.t),'benchmark':f'own_ar{lag_order}','hac_lags':hac,'lag_order':lag_order})
    return predictions,pd.DataFrame(rows)


def longest_complete_block(series):
    s=series.reindex(pd.date_range(series.index.min(),series.index.max(),freq='ME'))
    group=s.isna().cumsum()
    parts=[x.dropna() for _,x in s.groupby(group) if x.notna().any()]
    return max(parts,key=len)


def signal_inputs(available,factors,settings):
    a=available.copy()
    a['working_t']=workings_t(a).where(a.eligible)
    agg=a.groupby('formation_date').agg(share=('spec_share','mean'),working_t=('working_t','mean'),
        n_share=('spec_share','count'),n_working_t=('working_t','count'))
    ar=[]
    for col,name in [('share','share_ar_innovation'),('working_t','working_t_ar_innovation')]:
        history=recursive_innovation(agg[col],settings['ar_min_observations'])
        agg[name]=history.delta_spec
        ar.append(history.reset_index().assign(metric=name))
    agg['share_first_difference']=agg.share.diff()
    vix=pd.read_parquet(ROOT/'data/processed/vix_monthly.parquet').set_index('date')
    assert (vix.observation_date<=vix.index).all()
    frame=factors.rename(columns={'CMOM':'m'}).join(agg).join(np.log(vix.vix.where(vix.vix.gt(0))).rename('log_vix'))
    frame=frame.loc[settings['start']:settings['end']]
    return frame,agg,pd.concat(ar,ignore_index=True),a


def run_directionality(output_dir=None):
    settings=yaml.safe_load((ROOT/'configs/extension1.yaml').read_text(encoding='utf-8'))
    cfg=yaml.safe_load((ROOT/'configs/extension1_directionality.yaml').read_text(encoding='utf-8'))
    out=Path(output_dir or ROOT/'results/extension/extension1_directionality_20261102').resolve()
    out.mkdir(parents=True,exist_ok=True)
    manifest={'status':'running','started_utc':datetime.now(timezone.utc).isoformat(),'settings':settings,'directionality':cfg,
              'versions':{x:importlib.metadata.version(x) for x in ['numpy','pandas','statsmodels','scipy']},'inputs':{}}
    paths=['data/processed/commodity_monthly.parquet','data/processed/cftc_legacy_weekly.parquet','data/processed/vix_monthly.parquet',
           'configs/cftc_map.csv','configs/extension1.yaml','configs/extension1_directionality.yaml']
    for rel in paths:
        p=ROOT/rel;manifest['inputs'][rel]=hashlib.sha256(p.read_bytes()).hexdigest()
    def save(): (out/'run_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    save();all_core=[];all_granger=[];all_lp=[];all_oos=[];stationarity=[]
    try:
        for buffer in cfg['release_buffers_days']:
            case='baseline' if buffer==0 else f'release_buffer_{buffer}d'
            dest=out/case;dest.mkdir(exist_ok=True)
            print('Directionality:',case,flush=True)
            _,_,factors,available,_,cal=build_inputs(settings,buffer)
            data,agg,ar,a=signal_inputs(available,factors,settings)
            data.to_parquet(dest/'monthly_signals.parquet');ar.to_parquet(dest/'recursive_ar_audit.parquet',index=False)
            a.to_parquet(dest/'commodity_positioning_audit.parquet',index=False)
            cal.to_csv(dest/'release_calendar_assumptions.csv',index=False)
            for metric in cfg['metrics']:
                d=data.assign(s=data[metric]);folder=dest/metric;folder.mkdir(exist_ok=True)
                core=[];audits=[]
                for controlled in [False,True]:
                    for hac in cfg['hac_lags']:
                        table,audit=three_step(d,hac,controlled)
                        table=table.assign(case=case,metric=metric,period='full')
                        core.append(table)
                        if hac==cfg['primary_hac_lags']: audits.append(audit.assign(controls='risk_controls' if controlled else 'screenshot'))
                # Same pre-built target/lag alignment; no shift across a removed crisis year.
                for period,mask in [('pre_2011_10',d.index<=pd.Timestamp('2011-09-30')),
                                    ('post_2011_10',d.index>=pd.Timestamp('2011-09-30')),
                                    ('exclude_crisis_years',~d.index.year.isin([2008,2020,2022]))]:
                    subset=d.copy()
                    # Keep calendar but blank excluded months before any shifts. Prevents
                    # targets from excluded years leaking through a prior formation month.
                    subset.loc[~mask,['m','s']]=np.nan
                    table,_=three_step(subset,cfg['primary_hac_lags'],False)
                    core.append(table.assign(case=case,metric=metric,period=period))
                core=pd.concat(core,ignore_index=True);core.to_csv(folder/'three_step_regressions.csv',index=False)
                pd.concat(audits,ignore_index=True).to_parquet(folder/'three_step_sample_audit.parquet',index=False)
                all_core.append(core)
                gc=[]
                for p in cfg['granger_lags']:
                    for controlled in [False,True]:
                        for hac in cfg['hac_lags']:
                            gc.append(bidirectional_granger(d,p,hac,controlled).assign(case=case,metric=metric))
                gc=pd.concat(gc,ignore_index=True);gc.to_csv(folder/'granger_joint_tests.csv',index=False);all_granger.append(gc)
                lp=local_projections(d,cfg['local_projection_horizons'],cfg['lp_history_lags'],cfg['primary_hac_lags']).assign(case=case,metric=metric)
                lp.to_csv(folder/'local_projection_associations.csv',index=False);all_lp.append(lp)
                predictions=[];oos_tables=[]
                for p in cfg['granger_lags']:
                    pred,oos=two_way_oos(d,cfg['oos_start'],cfg['oos_min_observations'],cfg['primary_hac_lags'],p)
                    predictions.append(pred);oos_tables.append(oos)
                pred=pd.concat(predictions,ignore_index=True);oos=pd.concat(oos_tables,ignore_index=True)
                assert (pred.train_last_target<=pred.formation_date).all()
                assert (pred.formation_date<pred.target_date).all()
                pred.to_parquet(folder/'bidirectional_oos_predictions.parquet',index=False)
                oos=oos.assign(case=case,metric=metric);oos.to_csv(folder/'bidirectional_oos_tests.csv',index=False);all_oos.append(oos)
                for var in ['m','s']:
                    block=longest_complete_block(d[var])
                    res=adfuller(block,maxlag=6,autolag=None,regression='c')
                    stationarity.append({'case':case,'metric':metric,'variable':var,'block_start':block.index.min(),'block_end':block.index.max(),'block_length':len(block),'adf_lags':6,'adf_stat':res[0],'p_value':res[1],'interpretation':'longest contiguous block diagnostic; no compressed gaps'})
        core=pd.concat(all_core,ignore_index=True);gc=pd.concat(all_granger,ignore_index=True)
        lp=pd.concat(all_lp,ignore_index=True);oos=pd.concat(all_oos,ignore_index=True)
        core.to_csv(out/'all_three_step_regressions.csv',index=False);gc.to_csv(out/'all_granger_tests.csv',index=False)
        lp.to_csv(out/'all_local_projections.csv',index=False);oos.to_csv(out/'all_oos_tests.csv',index=False)
        pd.DataFrame(stationarity).to_csv(out/'stationarity_diagnostics.csv',index=False)
        key=core[core.focus & core.period.eq('full') & core.controls.eq('screenshot') & core.hac_lags.eq(cfg['primary_hac_lags'])]
        key.to_csv(out/'key_three_step_results.csv',index=False)
        plot_dynamic(lp,out,cfg['primary_metric'])
        write_report(out,key,gc,oos,cfg)
        snap=out/'source_snapshot';snap.mkdir(exist_ok=True)
        files=[Path(__file__),ROOT/'src/project/extension1.py',ROOT/'src/project/portfolios.py',ROOT/'src/project/data.py',ROOT/'src/project/paths.py',
               ROOT/'configs/extension1.yaml',ROOT/'configs/extension1_directionality.yaml',ROOT/'configs/cftc_map.csv',ROOT/'tests/test_extension1_directionality.py',
               ROOT/'scripts/11_extension1_directionality.py',ROOT/'report/extension1_directionality_design.md',ROOT/'notebooks/06_extension1_directionality.ipynb']
        for path in files: shutil.copy2(path,snap/path.name)
        manifest['status']='complete';manifest['finished_utc']=datetime.now(timezone.utc).isoformat();save()
        refresh_inventory(out)
    except Exception as error:
        manifest['status']='failed';manifest['error']=repr(error);save();raise
    return out


def refresh_inventory(out):
    files=[{'file':str(p.relative_to(out)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(out.rglob('*')) if p.is_file() and p.name!='file_inventory.csv']
    pd.DataFrame(files).to_csv(out/'file_inventory.csv',index=False)


def plot_dynamic(lp,out,metric):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for ax,direction,title in zip(axes,['forward','reverse'],['SPEC innovation to CMOM','CMOM to SPEC innovation']):
        for case,color in [('baseline','tab:blue'),('release_buffer_7d','tab:orange')]:
            d=lp[lp.metric.eq(metric)&lp.case.eq(case)&lp.direction.eq(direction)].sort_values('horizon')
            ax.plot(d.horizon,100*d.response_to_001,marker='o',color=color,label=case)
            ax.fill_between(d.horizon,100*d.ci_low_001,100*d.ci_high_001,alpha=.12,color=color)
        ax.axhline(0,color='gray',lw=1);ax.set(title=title,xlabel='Horizon (months)',ylabel='Response (percentage points)');ax.legend(fontsize=8)
    fig.suptitle('Predictive associations per +1pp predictor; pointwise 95% HAC intervals\nNot identified causal impulse responses',fontsize=11)
    fig.savefig(out/'dynamic_associations.png',dpi=180);plt.close(fig)


def write_report(out,key,gc,oos,cfg):
    primary=key[key.metric.eq(cfg['primary_metric'])&key.case.eq('baseline')]
    labels={'contemporaneous':'Contemporaneous association','forward':'Speculation → next-month CMOM','reverse':'CMOM → next-month speculation'}
    lines=['# Extension 1 revision: Speculative activity and momentum in both directions','',
           '**Correction:** Equation (10) in the paper uses noncommercial participation share as its primary measure. Working’s T is the alternative in footnote 14. The earlier description reversed these roles.',
           'The primary specification uses the participation share. Working’s T and the first difference of share provide comparisons. The original Extension 1 directory retains the panel and portfolio results.',
           '', '|Three regressions, primary metric and calendar|Coefficient|HAC t|Two-sided p|Holm p across three tests|Months|','|---|---:|---:|---:|---:|---:|']
    for r in primary.itertuples(): lines.append(f'|{labels[r.direction]}|{r.estimate:.4f}|{r.t:.3f}|{r.p_two_sided:.4f}|{r.p_holm_three_steps:.4f}|{r.nobs}|')
    lines+=['','## Interpretation','',
        'The contemporaneous test measures comovement. The forward test asks whether speculation leads momentum, and the reverse test asks whether momentum leads speculation. All three use the same formation months. Both predictive regressions control for own lags.',
        'Granger tests measure incremental forecast information. Local projections show conditional associations over 0–6 months. Neither identifies a causal impulse response without exogenous variation.',
        'Significance in one direction alone does not establish a difference between directions. CMOM is a long–short return rather than the overall commodity price level. Reverse prediction alone cannot identify commodity-level trend chasing.',
        '', '## Out-of-sample comparison with the same-order own-AR benchmark','', '|Direction|Lag order|OOS R²|One-sided Clark–West p|Forecasts|','|---|---:|---:|---:|---:|']
    for r in oos[oos.metric.eq(cfg['primary_metric'])&oos.case.eq('baseline')].itertuples():
        lines.append(f'|{labels[r.direction]}|{r.lag_order}|{r.r2_oos_percent:.2f}%|{r.cw_p_one_sided:.4f}|{r.nobs}|')
    lines+=['','## Prespecified three-lag joint test with HAC(6)','',
        '|Calendar|Metric|Controls|Direction|Joint p|Two-direction Holm p|Sum of cross-lag coefficients|','|---|---|---|---|---:|---:|---:|']
    for r in gc[gc.lag_order.eq(3)&gc.hac_lags.eq(6)].itertuples():
        lines.append(f'|{r.case}|{r.metric}|{r.controls}|{labels[r.direction]}|{r.p_two_sided:.4f}|{r.p_holm_two_directions:.4f}|{r.sum_cross_lag_coefficients:.4f}|')
    lines+=['','The coefficient sum describes direction. The joint test does not test whether this sum is positive. Individual lags appear in the JSON column. Joint significance alone cannot establish that higher momentum increases speculation.']
    lines+=['','## File index','',
        '- `key_three_step_results.csv`: two release calendars, three signals and three regressions.',
        '- `all_three_step_regressions.csv`: full coefficients, primary and risk-controlled specifications, HAC lags 3/6/12, subsamples and crisis-year sensitivity.',
        '- `all_granger_tests.csv`: bidirectional joint tests at lags 1/3/6, risk controls and Holm adjustment across directions.',
        '- `all_local_projections.csv` and `dynamic_associations.png`: associations at horizons 0–6, pointwise intervals and across-horizon Holm adjustments. Interpret the full sequence.',
        '- `all_oos_tests.csv`: bidirectional expanding forecasts on common training and evaluation samples within each case.',
        '- `baseline/` and `release_buffer_7d/`: signals, release dates, recursive AR estimates, regression samples and monthly forecasts.',
        '- `stationarity_diagnostics.csv`: ADF on the longest contiguous block. Missing months remain gaps.',
        '- `source_snapshot/`, `run_manifest.json` and `file_inventory.csv`: code, settings and input hashes.',
        '', '## Limits of causal interpretation','',
        'AVG, CARRY and log VIX control for observable market states. Supply and demand news, risk appetite and endogenous flows can still confound the estimates. Recursive AR innovations are statistical forecast errors.',
        'Historical release dates partly rely on assumptions, cached data lack first-release vintages, aggregate coverage changes over time and generated AR signals have estimation uncertainty. A one-week buffer assesses sensitivity to timing assumptions.',
        'The paper regresses returns on a historical speculation measure. Here the month-end signal uses available information and recursive AR innovations. This extended-sample comparison follows the same regression form without claiming exact Table 10 coefficients or SDF pricing results.',
        'Causal attribution would require a credible exogenous shock, instrument or quasi-experiment, with appropriate exclusion restrictions and pretrend evidence. Neither release delays nor ordinary AR residuals provide that identification here.',
        '', 'See `source_snapshot/extension1_directionality_design.md` for prespecified settings and equations.']
    (out/'README.md').write_text('\n'.join(lines),encoding='utf-8')
