# Extension 1 修订：投机活动与动量的双向关系

**更正：原文正文式(10)的主指标是非商业持仓占比；Working’s T 是脚注14的替代指标。此前对两者主次的描述不正确。**
本版保留正文占比为主规格；Working’s T 和份额一阶差分为对照。原始 Extension 1 的面板/组合结果保留在原目录。

|截图中的三步（主指标、主日历）|系数|HAC t|双侧p|三项Holm p|月份数|
|---|---:|---:|---:|---:|---:|
|同期关联|0.5230|1.099|0.2719|0.5439|298|
|投机 → 下月CMOM|-0.0537|-0.107|0.9144|0.9144|298|
|CMOM → 下月投机|0.0103|1.407|0.1593|0.4779|298|

## 如何解释

同期检验回答“是否同时变化”；正向检验回答“投机信息是否领先动量”；反向检验回答“动量表现是否领先投机”。三式使用同一组形成月份，正反向均控制自身滞后。
格兰杰检验是增量预测检验，不是结构因果识别。局部投影展示0–6个月的条件动态关联，未使用外生工具变量，不称为因果冲击响应。
单个方向显著、另一个不显著，不构成两个方向效应存在统计差异的检验；不能据此宣布唯一因果方向。CMOM是多空组合收益，不等于商品价格整体上涨；反向结果也不能直接证明交易者逐品种追涨杀跌。

## 样本外：相对于同阶自身AR基准

|方向|滞后阶数|R² OOS|Clark–West单侧p|预测数|
|---|---:|---:|---:|---:|
|投机 → 下月CMOM|1|-0.81%|0.8186|238|
|CMOM → 下月投机|1|-0.24%|0.3498|238|
|投机 → 下月CMOM|3|-1.72%|0.6361|228|
|CMOM → 下月投机|3|0.41%|0.0318|228|
|投机 → 下月CMOM|6|-5.59%|0.5089|213|
|CMOM → 下月投机|6|-1.77%|0.2722|213|

## 预设3阶联合检验（HAC6）

|日历|指标|控制|方向|联合p|双向Holm p|交叉滞后系数和|
|---|---|---|---|---:|---:|---:|
|baseline|share_ar_innovation|bivariate|投机 → 下月CMOM|0.9178|0.9178|-0.2218|
|baseline|share_ar_innovation|bivariate|CMOM → 下月投机|0.0031|0.0062|-0.0156|
|baseline|share_ar_innovation|AVG_CARRY_logVIX|投机 → 下月CMOM|0.8742|0.8742|0.3000|
|baseline|share_ar_innovation|AVG_CARRY_logVIX|CMOM → 下月投机|0.0224|0.0449|-0.0189|
|baseline|working_t_ar_innovation|bivariate|投机 → 下月CMOM|0.1087|0.1675|-0.4728|
|baseline|working_t_ar_innovation|bivariate|CMOM → 下月投机|0.0838|0.1675|-0.0399|
|baseline|working_t_ar_innovation|AVG_CARRY_logVIX|投机 → 下月CMOM|0.1139|0.2278|-0.3892|
|baseline|working_t_ar_innovation|AVG_CARRY_logVIX|CMOM → 下月投机|0.2674|0.2674|-0.0534|
|baseline|share_first_difference|bivariate|投机 → 下月CMOM|0.8962|0.8962|-0.4838|
|baseline|share_first_difference|bivariate|CMOM → 下月投机|0.0018|0.0035|-0.0192|
|baseline|share_first_difference|AVG_CARRY_logVIX|投机 → 下月CMOM|0.9201|0.9201|0.0649|
|baseline|share_first_difference|AVG_CARRY_logVIX|CMOM → 下月投机|0.0175|0.0351|-0.0205|
|release_buffer_7d|share_ar_innovation|bivariate|投机 → 下月CMOM|0.7925|0.7925|0.4188|
|release_buffer_7d|share_ar_innovation|bivariate|CMOM → 下月投机|0.0098|0.0197|-0.0112|
|release_buffer_7d|share_ar_innovation|AVG_CARRY_logVIX|投机 → 下月CMOM|0.7243|0.7243|0.7840|
|release_buffer_7d|share_ar_innovation|AVG_CARRY_logVIX|CMOM → 下月投机|0.0608|0.1216|-0.0145|
|release_buffer_7d|working_t_ar_innovation|bivariate|投机 → 下月CMOM|0.0349|0.0699|-0.5059|
|release_buffer_7d|working_t_ar_innovation|bivariate|CMOM → 下月投机|0.2180|0.2180|-0.0428|
|release_buffer_7d|working_t_ar_innovation|AVG_CARRY_logVIX|投机 → 下月CMOM|0.0334|0.0668|-0.4390|
|release_buffer_7d|working_t_ar_innovation|AVG_CARRY_logVIX|CMOM → 下月投机|0.1983|0.1983|-0.0623|
|release_buffer_7d|share_first_difference|bivariate|投机 → 下月CMOM|0.8854|0.8854|0.1634|
|release_buffer_7d|share_first_difference|bivariate|CMOM → 下月投机|0.0048|0.0097|-0.0160|
|release_buffer_7d|share_first_difference|AVG_CARRY_logVIX|投机 → 下月CMOM|0.8388|0.8388|0.5450|
|release_buffer_7d|share_first_difference|AVG_CARRY_logVIX|CMOM → 下月投机|0.0338|0.0676|-0.0175|

系数和仅描述方向，联合检验不检验“系数和为正”。各滞后系数保存在JSON列，不能把联合显著直接解读成动量越好、投机越多。

## 文件索引

- `key_three_step_results.csv`：两种公布日口径 × 三种信号 × 截图三步。
- `all_three_step_regressions.csv`：完整系数、主/风险控制规格、3/6/12阶HAC、子样本和危机年敏感性。
- `all_granger_tests.csv`：1/3/6月双向滞后联合检验，含风险控制和双向Holm调整。
- `all_local_projections.csv` / `dynamic_associations.png`：0–6月动态关联、逐点区间、跨期限Holm调整；不得只挑显著期限。
- `all_oos_tests.csv`：双向扩展窗口预测；各案例内共同训练/评估样本。
- `baseline/`、`release_buffer_7d/`：信号、公布日、递归AR参数、回归实际样本和逐月预测。
- `stationarity_diagnostics.csv`：最长连续区间ADF；没有把缺失月份压缩连续。
- `source_snapshot/`、`run_manifest.json`、`file_inventory.csv`：代码、设置、来源输入哈希。

## 因果解释的边界

风险控制加入AVG、CARRY、log VIX，减少可观测共同市场状态的混淆；没有控制所有供需新闻、风险偏好或内生资金流。递归AR创新是统计预测误差，不是外生投机冲击。
历史公布日部分为假设、缓存非首发历史版本、聚合覆盖随时间变化、AR生成变量估计误差仍在。额外延迟一周可检验对日期假设的敏感性，不能消除这些限制。
原文同期回归使用历史投机指标；本版使用当时可获得的月末指标和递归AR创新，因此是同形式的扩展样本对照，不声称严格复刻Table10系数或SDF定价检验。
要确立因果效应，需要另有可信的外生冲击/工具变量或准实验，并论证排除限制及前趋势；本版不把CFTC公布延迟或普通AR残差冒充外生工具。

详细预设与公式见 `source_snapshot/extension1_directionality_design.md`。