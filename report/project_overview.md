# 商品期货风险定价项目总报告

我们复现了 Bakshi、Gao 和 Rossi（2019）的商品三因子模型，并将样本延长至 2025 年，检验模型在滚动窗口中的稳定性。论文样本期内，三个因子可以较好地解释 12 个测试组合的平均收益。滚动窗口中最明显的定价偏差集中在两个现货溢价组合 P1、P2。改变测试组合的入选规则能大幅缩小两者的误差差距，而用季节性 Carry 替换定价因子，对整体拟合的改善有限。

## 数据和复现

月末按合约通知日或最后交易日选择可安全持有的合约，用同一合约的入场和退出价格计算下月收益。主面板有 15,076 个品种月观测，其中 14,937 个有有效收益。与论文数据可逐品种、逐月配对的 10,373 个观测覆盖 27 个品种，月收益平均绝对差约 30.55 个基点。早期历史和原 Propane 合约缺失限制了复现覆盖率。[数据方法](data_methodology.md) · [合约选择代码](../src/project/preparation.py)

| 复现对象 | 结果与解读 | 实现 |
|---|---|---|
| Carry 构造 | 每月做多斜率最低的五个品种，做空最高的五个。最终生成表中 447 个月的年化均值为 12.95%（早期审计记为 13.42%），论文为 501 个月、16.34%。强制两端斜率异号后仅余 318 个月。 | [组合构造](../src/project/portfolios.py) · [差异审计](../src/project/carry_discrepancy.py) |
| Table 3 / Figure 2 | 12 个测试组合与三因子同时可用的样本为 427 个月。横截面 OLS / GLS R² 为 91.91% / 98.42%，两步 GMM J 检验 p=0.586。年化平均绝对定价误差为 1.80%，论文为 1.84%。 | [复现报告](asset_pricing_replication.md) · [估计代码](../src/project/asset_pricing.py) |
| Table 8 | 用 19 个国家股指构造全球股票波动变化代理变量。447 个月内 Carry 对波动变化的回归斜率为 −2.725，说明股票波动上升时 Carry 收益倾向于下降。 | [结果与代理变量定义](equity_volatility_replication.md) · [复现入口](../scripts/03_replicate.py) |

## 扩展研究

以下 P2−P1 指两个组合的有符号定价误差之差，单位为基点/月。各项实验的配对条件不同，数值应在同一实验内比较。

| 研究问题 | 主要发现 | 结果与代码 |
|---|---|---|
| 模型什么时候被拒绝？ | 常规 J 检验在 40 个十年窗口中拒绝 21 次，在 35 个十五年窗口中拒绝 15 次。剔除 P1、P2 后分别降到 5 次和 6 次。未发现显著的单一永久断点。 | [滚动检验与分解结果](../results/extension/README.md) · [窗口估计](../src/project/extension_analysis/stability.py) |
| 小样本和组合集中度有多大影响？ | 原组合使用零假设下的分块自助法后，拒绝数降至 5/40 和 8/35。将全截面按斜率分四组后，同一校准下为 0/40 和 0/35。VIX 分组下，原组合的结论对阈值敏感。 | [结果与图表索引](../results/extension/README.md) · [稳健检验](../src/project/extension_analysis/robust_framework.py) |
| 改变 GMM 权重或加入其他斜率信息是否有效？ | 组合集中度 HHI 能预测定价矩的方差，但 HHI–PCA 相对普通 PCA 的样本外 RMSE 改善中位数仅 0.16 个基点，区间跨零。斜率曲率和状态筛查未发现明确解释，基差动量也未消除 P2 的正误差。 | [权重结果](../results/extension/tables/06_hhi_shrinkage/README.md) · [权重代码](../src/project/extension_analysis/hhi_shrinkage.py) · [斜率结果](../results/extension/tables/07_slope_screen/README.md) · [筛查代码](../src/project/extension_analysis/slope_screen.py) |
| 误差是否主要来自近端合约？ | 在截至 2003 年 9 月至 2014 年 2 月的十年窗口中，配对近端合约的平均误差差距为 143.02，下一可用合约仍有 142.94。下一合约缺报价会影响样本覆盖。 | [期限归因](../results/extension/08_maturity_phase1/README.md) · [代码](../src/project/extension_analysis/maturity_phase1.py) |
| 调整组合的入选和排序规则会怎样？ | 在这组十年窗口中，配对原始信号的差距为 159.91。减去各品种过去十年的中位数后降至 58.31，按同一日历月调整后为 37.37。单独改变入选规则、保留原始排序，使用全月中位数即可降至 35.25。季节性排序的额外收益在全样本中估计不精确。 | [季节调整](../results/extension/09_seasonality_phase1/README.md) · [代码](../src/project/extension_analysis/seasonality_phase1.py) · [入选与排序分解](../results/extension/10_seasonality_factorial/README.md) · [代码](../src/project/extension_analysis/seasonality_factorial.py) |
| 用季节性 Carry 替换因子会怎样？ | 固定原始 12 个测试组合并重新估计模型后，延长样本的 545 个配对月份中，原始 Carry 的定价 RMSE 为 17.54，历史调整和季节调整分别为 19.84 和 19.57。改变因子未改善该样本的整体拟合。 | [替换因子结果](../results/extension/11_seasonal_carry_models/README.md) · [代码](../src/project/extension_analysis/seasonal_carry_models.py) |

2003–2014 年这一组窗口由前序检验识别，且窗口高度重叠。因此，期限与季节性分解可以描述误差集中在哪里；它们对库存、稀缺性等经济机制的因果解释仍有限。

## 如何运行

在仓库根目录安装项目依赖并备齐处理后的输入后，可运行以下两条命令分别生成复现和扩展结果。参数及数据前提见[仓库说明](../README.md)，各扩展步骤的调用顺序见[扩展流水线](../src/project/extension_analysis/pipeline.py)。

```bash
python run_all.py --results-only --offline --replication-only
python run_all.py --results-only --offline --extension-only
```

扩展流水线目前覆盖到第 07 项斜率筛查。第 08–11 项各有独立入口，在上述结果就绪后按顺序运行：

```bash
python -m project.extension_analysis.maturity_phase1
python -m project.extension_analysis.seasonality_phase1
python -m project.extension_analysis.seasonality_factorial
python -m project.extension_analysis.seasonal_carry_models
```
