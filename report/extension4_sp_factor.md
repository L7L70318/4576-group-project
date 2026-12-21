# Extension 4｜CFTC 跨期价差持仓压力（SP）

参考 Gong、Gozluklu 和 Kim 的 [Spreading Pressure and the Commodity Futures Risk Premium](https://warwick.ac.uk/fac/soc/wbs/subjects/finance/phd/candidates/yujinggong_jmp.pdf)。周度 SP 为 Legacy CFTC 非商业价差持仓除以总未平仓量。月度版本按每个商品在形成时点前 52 个日历周内已公布的有效周报等权平均。至少需要 45 份报告，最新有效报告最多滞后 35 天。取月末工作日与合约入场报价日期两者较早者作为截止日，排除同日公布的数据。此外使用额外 7 天的 CFTC 公布缓冲。历史公布日使用项目已有的重建日历。

每月等权做多 SP 最低的五个商品、做空最高的五个，持有下一月。排序只使用已公布持仓及形成时点已选中的合约。若任一组合腿缺少应有的收益，整月因子收益记为缺失。因子是按 SP 排序的商品期货收益，CFTC 价差持仓本身是排序信号。

沿用严格符号 C5、单位权重定价矩和 2011 年 9 月时间切分。三因子、三因子加 SP 与三因子加 POSITION 全部使用相同的 90 个训练月和 150 个评估月。训练期估计的因子中心和 SDF 载荷在评估期固定。第二组设计用九个排序组合估计，在后期评估未参与拟合的农业、畜牧和金属组合。

| 样本外定价 RMSE（年化百分点） | 原三因子 | 加 SP | 加 POSITION |
|---|---:|---:|---:|
| 12 个资产，基准 | 3.79 | 4.61 | 5.32 |
| 12 个资产，额外延迟 7 天 | 3.79 | 4.57 | 4.28 |
| 3 个预留行业，基准 | 2.99 | 6.19 | 5.37 |
| 3 个预留行业，额外延迟 7 天 | 2.99 | 6.74 | 3.71 |

四因子减三因子的 SP 误差差值在全部资产上分别为 +0.82 和 +0.77 个百分点。在预留行业上分别为 +3.20 和 +3.75。以训练参数为条件的 12 日历月配对区块自助法 95% 区间均包含零。

SP 在评估期的算术年化平均收益为 4.90%（额外延迟后 5.09%），年化 Sharpe 为 0.24（0.25）。相对原三因子的年化 alpha 为 5.46 个百分点（HAC p = 0.306），额外延迟后为 5.65（p = 0.294）。正的平均收益和增量定价价值是分别检验的结果。所测月度 SP 未在本样本内带来增量样本外定价改善。组合收益未扣交易成本。

从项目目录运行 `python scripts/20_extension4_sp_factor.py`。POSITION 对照读取 Extension 1 的历史输出。详见[定价结果](../results/extension/extension4_sp_factor/pricing_summary.csv)、[因子收益与 alpha](../results/extension/extension4_sp_factor/factor_profiles.csv)及信号日期审计（在本地重建后生成 `results/extension/extension4_sp_factor/signal_audit.parquet`）。
