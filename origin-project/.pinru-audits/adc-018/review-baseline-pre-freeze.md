# 冻结前独立基线发现

2026-12-10 初版基线在有限得分和正有限正则强度下可能返回非有限计划，却标 converged=true。已直接运行常规 Python solve 入口。

- 所有成本均为 1e308，2×2，a=b=(0.5,0.5)，epsilon=0.3。
- 成本交错为 1e308、-1e308，其他相同。
- 成本为 ((1,2),(2,1))，epsilon=1e-320。

三例均得到 plan/potentials 全 NaN，value=0，iterations=1，residual=0，converged=true。原生减除/除法先产生非有限值，后续 std::max(residual,abs(NaN)) 保留零，因此有效资格被伪造。已通知出题者在冻结前修复。允许将不可表示问题明确拒绝，完整数值扩展可作为未来题材，但基线不可把 NaN 当成功。

此文件只记录冻结前发现，不决定最终冻结版状态。最终需绑定 manifest 并重测后记录结论。
