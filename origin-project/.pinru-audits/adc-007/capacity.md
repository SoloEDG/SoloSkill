# ADC-007 当前容量状态

旧15题全部撤回，原容量登记保存在 `/Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-007/historical/capacity.md`。真实内核工程验证通过不证明困难题容量。目标仍为10条0-1、5条Feature、0条Bug，当前合格数0。

| 研究槽位 | 目标 | 状态 |
|---|---|---|
| G1 | 全局批统计归一化层在流水线微批训练中的前反向等价 | research_only；未通过困难验收 |
| G2 | 跨微批正负样本对的对比学习梯度 | research_only；未通过困难验收 |
| G3 | 流水线共享参数多次使用时合并完整反向贡献 | research_only；未通过困难验收 |
| G4 | 不同分段下随机失活训练的逐步数值一致性 | research_only；未通过困难验收 |
| G5 | 深层密集训练的受限激活重算 | research_only；未通过困难验收 |
| G6 | 低精度阶段边界传输时的训练误差反馈 | research_only；未通过困难验收 |
| G7 | 真实1F1B执行下参数版本与前反向一致 | research_only；未通过困难验收 |
| G8 | 跨阶段梯度惩罚的二阶训练 | research_only；未通过困难验收 |
| G9 | 逐样本隐私裁剪后的密集训练更新 | research_only；未通过困难验收 |
| G10 | 跨层残差连接的分段反向训练 | research_only；未通过困难验收 |
| F1 | 现有CPU微批训练内核批量化加速且保留float64参考 | research_only；未通过困难验收 |
| F2 | 现有MSE训练扩展为多目标缺失标签的联合更新 | research_only；未通过困难验收 |
| F3 | 现有串行微批训练扩展为跨进程流水执行 | research_only；未通过困难验收 |
| F4 | 现有密集训练支持参数子集按训练阶段冻结和解冻 | likely_insufficient_difficulty；未通过困难验收 |
| F5 | 现有平方损失训练支持极端目标尺度的稳健可导损失 | likely_insufficient_difficulty；未通过困难验收 |

这些条目不是最终题面。缺口操作证据、对应负载常规参考、量化预算、H1–H3反证、全库/平台语义去重及P6轨迹须完成后才可定题。不能将未知CLI参数错误计为能力缺失证据，也不能把内核重建工具调用算入P6。

## 当前提示词文档

项目根目录现有 [10 条 0-1 与 5 条 Feature 提示词](../../adc-007/adc-007_提示词_1209.md)，采用标准可用版式，SHA-256 `6ecbb9cc26e11ef860b5a0dddf424c1fa269ea8f3839ee64c865430bf82c3702`。格式题量已齐；预算、P5、P6 与平台全文排重状态记录在验收文件，尚未计入合格题，TXT 未追加。
