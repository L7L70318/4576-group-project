# Extension 1｜商品投机活动与动量的双向关系

**主要发现：赢家商品的非商业多头占比相对输家在排序当月上升，周度路径在排序后约第 2 至 3 周见顶，至第 8 周显著回落。已公布的持仓变化未能显著预测之后的赢家收益、赢家减输家收益或次月 CMOM。反向预测存在一定样本内和分期线索，结果对指标和公布时点敏感。**

## 研究问题与原文基准

Bakshi、Gao 和 Rossi（2019）§6.2 的 Table 10 Panel A 以同期投机活动创新解释 CMOM 以及赢家、输家两条腿的收益。原文报告 CMOM 的斜率为 0.996（p = 0.02），赢家腿为 0.941（p = 0.01），输家做空腿为 0.055（p = 0.86）。作者也从单个商品的非商业多空持仓出发，考察过去表现好的商品是否吸引更多投机参与。Panel B 另检验投机活动创新能否为动量排序组合定价。[原论文](https://doi.org/10.1287/mnsc.2017.2840)

我们把该经济解释拆成两个可检验的问题：

1. **市场整体的跨月预测。** 已公布的投机变化是否有助于预测下月 CMOM？过去的 CMOM 是否有助于预测后续投机变化？
2. **商品层面的持仓调整。** 赢家相对输家的非商业多头占比是否在排序当月上升，是否延续到次月？这种模式在期初投机参与度较高的商品里是否更强？

CMOM 是按过去六个月收益选出的五个赢家与五个输家的下一月收益差。市场层面的投机指标是各商品非商业多空持仓占比的等权平均，其主规格用递归 AR(1) 预测误差衡量创新。Working’s T 和持仓占比的一阶差分用于稳健性检验。商品层面的多头占比是非商业多头合约数除以两倍总未平仓量，空头占比定义类似。

## 1. 市场整体层面：双向预测

在 298 个共同形成月份上，同期关系、投机创新预测下月 CMOM、CMOM 预测下月投机创新的 HAC p 值分别为 **0.272、0.914、0.159**。加入 AVG、CARRY 和 log VIX 后，三项仍未达到 5% 显著水平。主指标的 1、3、6 阶正向样本外 R² 均为负。

反向三阶联合检验给出较强的样本内线索，双向 Holm 校正后 p = 0.0062，加入风险控制后 p = 0.0449。但再增加 7 天的 CFTC 公布缓冲并保留风险控制后，校正 p 升至 0.122。主指标三阶反向样本外 R² 全期仅为 +0.41%，增加缓冲后转为约 −0.78%。三个交叉滞后系数有正有负，联合检验反映的是增量预测信息，系数方向无法支持单调的追涨解释。

另按 Table 10 Panel A 的结构，以相同月份分别回归三条收益序列。基准日历下，赢家腿同期斜率为 **+0.894（p = 0.0095）**，但公布缓冲使 p 升至 0.106。全期 CMOM 的同期斜率为 +0.614（p = 0.204），滞后一月的投机创新斜率为 −0.081（p = 0.875）。该对照使用本地 2000 年以来样本、递归创新与固定 HAC(6) 带宽。原论文基准为 1986–2011 年，并使用自动 Newey–West 带宽。这里的同期赢家腿结果只提供对照，Table 10 Panel B 的横截面定价留在本扩展范围之外。

## 2. 分期检验：反向预测改善集中在哪一段？

以原论文样本终点 2011 年 9 月划分两个时期。下表是相对同阶自身 AR 基准的样本外 R²。正值表示加入另一变量后预测平方误差下降。

| 预测方向 | 截至 2011 年 9 月 | 自 2011 年 10 月起 | 两期交叉滞后系数相同的 Wald p 值 |
|---|---:|---:|---:|
| 投机 → CMOM，1 阶 | −1.68% | −0.42% | 0.994 |
| 投机 → CMOM，3 阶 | +2.52% | −3.45% | 0.188 |
| CMOM → 投机，1 阶 | −1.52% | +0.44% | 0.829 |
| CMOM → 投机，3 阶 | −2.30% | **+1.86%** | 0.716 |

后期三阶反向模型的 +1.86% 基于 158 个预测月份，Clark–West 单侧检验经 Holm 校正后 p = 0.034。延迟 7 天后，后期样本外 R² 仍为 +1.77%，但校正 p = 0.245。早期三阶正向模型的 +2.52% 在延迟 7 天后变为 −0.85%。因此，**后期反向预测改善是样本表现，2011 年的系数断点仍缺乏支持**。滚动系数和滚动样本外 R² 作为描述性证据。

## 3. 商品层面：固定赢家与输家，跟踪投机持仓

主规格沿用原文思路取动量最高和最低各五个商品，固定同一批组员，配对比较从上月末到排序月末、从排序月末到次月末的多头占比变化。基准与额外 7 天缓冲的整体对照分别有 296 和 293 个完整形成月份。双重分组先按排序前一个月可见的总投机参与度分成高低两组，再在组内各取两个赢家和两个输家。

| 非商业多头占比变化（百分点） | 基准估计 | Holm p 值 | 额外延迟 7 天 | Holm p 值 |
|---|---:|---:|---:|---:|
| 排序当月：赢家减输家 | **+0.248** | 0.0033 | **+0.229** | 0.0136 |
| 次月：赢家减输家 | −0.353 | <0.001 | −0.087 | 0.536 |
| 次月差值减当月差值 | **−0.601** | <0.001 | **−0.315** | <0.001 |
| 次月赢家减输家的差值：高投机组减低投机组 | −0.376 | 0.0122 | −0.375 | 0.0311 |

最稳健的是**同一批商品的赢家减输家差值从排序当月到次月下降**。基准下赢家当月自身的多头占比增加 0.127 个百分点，原始 p = 0.058。在 2000 年至 2011 年 9 月的重叠样本里，这个增幅只有 0.010 个百分点（p = 0.911）。因此，主结论应表述为扩展样本里的**相对多头占比变化**。当月总投机占比的赢家减输家差值为负，说明多头与空头合计会掩盖方向差异。

额外延迟后，次月整体负差不显著，报告中应避免将其写成普遍的次月反向调仓。高投机组的次月相对差值比低投机组更低，证据与“追涨集中在高参与度商品”的假设方向相反。早期按截面中位数划分赢家与输家的结果可作为替代分组，M5 极端分组与配对比较作为正文口径。

**周度跟踪补充。** 在固定每月赢家和输家后，相对多头占比的路径在排序后约第 2 至 3 周见顶。至第 8 周，相对月末下降 0.924 个百分点，延迟日历下下降 0.595 个百分点。持仓分解显示下降来自多头合约数的相对变化，未平仓量贡献部分抵消了下降。[周度持仓检验](extension1_weekly_positioning.md)

**周度收益检验。** 月末至第 2 周已经公布的多头占比变化，对随后 1、2、4 周赢家收益和赢家减输家收益均没有显著预测力。[周度收益检验](extension1_weekly_price_feedback.md)

## 报告中可直接使用的英文结论

> We extend Bakshi, Gao, and Rossi (2019) by tracking speculative positioning around commodity momentum formation and testing its predictive content. Winners display a relative increase in noncommercial long share in the formation month. The weekly winner–loser positioning differential peaks about two to three weeks after formation and declines by week eight under both release calendars. The relative decline is driven primarily by changes in long contract counts. Published positioning changes do not significantly predict subsequent one-, two-, or four-week winner or momentum-spread returns in our exploratory tests. The monthly analysis likewise finds little robust evidence that speculative innovations predict future CMOM. Lagged CMOM offers some predictive information about subsequent positioning, particularly after 2011 in the baseline specification, but the evidence is sensitive to the measure and release calendar.

排序当月的持仓变化与六个月动量信号重叠，结果描述同期关联。多头占比同时受多头合约数和未平仓量影响，不能据其下降推断投机者卖出了合约。CFTC 日历部分重建，历史持仓也缺少完整首发版本。以上证据支持区分**当月相对持仓变化**与**次月预测能力**，但无法识别投机活动的因果价格效应。

## 结果与复跑索引

| 用途 | 方法与结果 | 脚本 |
|---|---|---|
| 原始正向预测和持仓组合补充 | [初版方法](extension1_design.md) · [结果](../results/extension/extension1_20261102/key_results.csv) | [10_extension1.py](../scripts/10_extension1.py) |
| 双向预测、Granger 式检验、局部投影和样本外结果 | [方法](extension1_directionality_design.md) · [结果说明](../results/extension/extension1_directionality_20261102/FINDINGS.md) | [11_extension1_directionality.py](../scripts/11_extension1_directionality.py) |
| 分期和滚动检验 | [方法](extension1_time_stability.md) · [分期结果](../results/extension/extension1_time_stability/oos_by_period.csv) · [滚动图](../results/extension/extension1_time_stability/time_stability.png) | [13_extension1_time_stability.py](../scripts/13_extension1_time_stability.py) |
| 中位数分组的追涨对照 | [方法](extension1_trend_chasing.md) · [结果](../results/extension/extension1_trend_chasing/contrasts.csv) | [14_extension1_trend_chasing.py](../scripts/14_extension1_trend_chasing.py) |
| 原文思路下的极端分组和分腿回归 | [方法](extension1_paper_mechanism.md) · [持仓结果](../results/extension/extension1_paper_mechanism/positioning_tests.csv) · [分腿结果](../results/extension/extension1_paper_mechanism/factor_leg_tests.csv) | [15_extension1_paper_mechanism.py](../scripts/15_extension1_paper_mechanism.py) |
| 周度持仓路径和合约数拆解 | [方法](extension1_weekly_positioning.md) · [区间结果](../results/extension/extension1_weekly_positioning/weekly_intervals.csv) | [16_extension1_weekly_positioning.py](../scripts/16_extension1_weekly_positioning.py) |
| 周度持仓与后续收益 | [方法](extension1_weekly_price_feedback.md) · [回归结果](../results/extension/extension1_weekly_price_feedback/weekly_return_tests.csv) | [17_extension1_weekly_price_feedback.py](../scripts/17_extension1_weekly_price_feedback.py) |

从 `project/` 目录运行这些脚本。脚本 13–15 使用脚本 11 生成的月度信号或预测记录。脚本 17 读取脚本 16 的周度成员与持仓输出。脚本 10 是独立的初版补充分析。
