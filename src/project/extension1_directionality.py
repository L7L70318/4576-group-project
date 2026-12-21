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
    labels={'contemporaneous':'同期关联','forward':'投机 → 下月CMOM','reverse':'CMOM → 下月投机'}
    lines=['# Extension 1 修订：投机活动与动量的双向关系','',
           '**更正：原文正文式(10)的主指标是非商业持仓占比；Working’s T 是脚注14的替代指标。此前对两者主次的描述不正确。**',
           '本版保留正文占比为主规格；Working’s T 和份额一阶差分为对照。原始 Extension 1 的面板/组合结果保留在原目录。',
           '', '|截图中的三步（主指标、主日历）|系数|HAC t|双侧p|三项Holm p|月份数|','|---|---:|---:|---:|---:|---:|']
    for r in primary.itertuples(): lines.append(f'|{labels[r.direction]}|{r.estimate:.4f}|{r.t:.3f}|{r.p_two_sided:.4f}|{r.p_holm_three_steps:.4f}|{r.nobs}|')
    lines+=['','## 如何解释','',
        '同期检验回答“是否同时变化”；正向检验回答“投机信息是否领先动量”；反向检验回答“动量表现是否领先投机”。三式使用同一组形成月份，正反向均控制自身滞后。',
        '格兰杰检验是增量预测检验，不是结构因果识别。局部投影展示0–6个月的条件动态关联，未使用外生工具变量，不称为因果冲击响应。',
        '单个方向显著、另一个不显著，不构成两个方向效应存在统计差异的检验；不能据此宣布唯一因果方向。CMOM是多空组合收益，不等于商品价格整体上涨；反向结果也不能直接证明交易者逐品种追涨杀跌。',
        '', '## 样本外：相对于同阶自身AR基准','', '|方向|滞后阶数|R² OOS|Clark–West单侧p|预测数|','|---|---:|---:|---:|---:|']
    for r in oos[oos.metric.eq(cfg['primary_metric'])&oos.case.eq('baseline')].itertuples():
        lines.append(f'|{labels[r.direction]}|{r.lag_order}|{r.r2_oos_percent:.2f}%|{r.cw_p_one_sided:.4f}|{r.nobs}|')
    lines+=['','## 预设3阶联合检验（HAC6）','',
        '|日历|指标|控制|方向|联合p|双向Holm p|交叉滞后系数和|','|---|---|---|---|---:|---:|---:|']
    for r in gc[gc.lag_order.eq(3)&gc.hac_lags.eq(6)].itertuples():
        lines.append(f'|{r.case}|{r.metric}|{r.controls}|{labels[r.direction]}|{r.p_two_sided:.4f}|{r.p_holm_two_directions:.4f}|{r.sum_cross_lag_coefficients:.4f}|')
    lines+=['','系数和仅描述方向，联合检验不检验“系数和为正”。各滞后系数保存在JSON列，不能把联合显著直接解读成动量越好、投机越多。']
    lines+=['','## 文件索引','',
        '- `key_three_step_results.csv`：两种公布日口径 × 三种信号 × 截图三步。',
        '- `all_three_step_regressions.csv`：完整系数、主/风险控制规格、3/6/12阶HAC、子样本和危机年敏感性。',
        '- `all_granger_tests.csv`：1/3/6月双向滞后联合检验，含风险控制和双向Holm调整。',
        '- `all_local_projections.csv` / `dynamic_associations.png`：0–6月动态关联、逐点区间、跨期限Holm调整；不得只挑显著期限。',
        '- `all_oos_tests.csv`：双向扩展窗口预测；各案例内共同训练/评估样本。',
        '- `baseline/`、`release_buffer_7d/`：信号、公布日、递归AR参数、回归实际样本和逐月预测。',
        '- `stationarity_diagnostics.csv`：最长连续区间ADF；没有把缺失月份压缩连续。',
        '- `source_snapshot/`、`run_manifest.json`、`file_inventory.csv`：代码、设置、来源输入哈希。',
        '', '## 因果解释的边界','',
        '风险控制加入AVG、CARRY、log VIX，减少可观测共同市场状态的混淆；没有控制所有供需新闻、风险偏好或内生资金流。递归AR创新是统计预测误差，不是外生投机冲击。',
        '历史公布日部分为假设、缓存非首发历史版本、聚合覆盖随时间变化、AR生成变量估计误差仍在。额外延迟一周可检验对日期假设的敏感性，不能消除这些限制。',
        '原文同期回归使用历史投机指标；本版使用当时可获得的月末指标和递归AR创新，因此是同形式的扩展样本对照，不声称严格复刻Table10系数或SDF定价检验。',
        '要确立因果效应，需要另有可信的外生冲击/工具变量或准实验，并论证排除限制及前趋势；本版不把CFTC公布延迟或普通AR残差冒充外生工具。',
        '', '详细预设与公式见 `source_snapshot/extension1_directionality_design.md`。']
    (out/'README.md').write_text('\n'.join(lines),encoding='utf-8')
