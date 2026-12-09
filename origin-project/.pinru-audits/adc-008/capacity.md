# ADC-008 当前容量状态

旧15题全部撤回，原容量登记保存在 `/Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-008/historical/capacity.md`。真实内核工程验证通过不证明困难题容量。目标仍为10条0-1、5条Feature、0条Bug，当前合格数0。

| 研究槽位 | 目标 | 状态 |
|---|---|---|
| G1 | 异长小矩阵组成的一次推理请求，输出每个矩阵的 GEMM+Bias+ReLU 结果并降低逐矩阵提交的设备空隙 | capacity candidate; not final prompt；未通过困难验收 |
| G2 | 固定二比四结构稀疏权重推理在保持结果契约下避免零乘和冗余权重存储 | capacity candidate; not final prompt；未通过困难验收 |
| G3 | 权重按输出通道量化后的推理直接消费压缩权重，并约束解量化误差和工作内存 | capacity candidate; not final prompt；未通过困难验收 |
| G4 | 为真实GEMM+Bias+ReLU训练提供输入、权重和偏置梯度，避免完整中间激活副本 | capacity candidate; not final prompt；未通过困难验收 |
| G5 | 超过可驻留设备工作集的大矩阵推理以受限驻留内存完成全部输出 | capacity candidate; not final prompt；未通过困难验收 |
| G6 | 共享同一GEMM结果的两个独立推理分支同时产出结果，避免重复主乘法 | capacity candidate; not final prompt；未通过困难验收 |
| G7 | 深度可分批的残差MLP推理在端到端数值一致的同时限制层间工作集 | capacity candidate; not final prompt；未通过困难验收 |
| G8 | 大量独立小向量请求连续到达时提供有时限的设备推理服务，保证请求结果身份与尾延迟 | capacity candidate; not final prompt；未通过困难验收 |
| G9 | 多个投影共享同一输入时一次执行并输出各自结果，减少重复读取输入的代价 | capacity candidate; not final prompt；未通过困难验收 |
| G10 | 按样本门控选择不同低秩权重增量的推理，避免为每个样本构造完整权重 | capacity candidate; not final prompt；未通过困难验收 |
| F1 | 改善现有单线程CPU GEMM在跨缓存工作集上的吞吐，同时保留尾部和相同数值误差契约 | capacity candidate; not final prompt；未通过困难验收 |
| F2 | 改善现有Metal GEMM的重复全局读取成本，使中等与大型矩阵均满足测量确定的效率目标 | capacity candidate; not final prompt；未通过困难验收 |
| F3 | 将现有FP32 GPU前向扩展为半精度输入输出且保持独立参考可检验的误差边界 | capacity candidate; not final prompt；未通过困难验收 |
| F4 | 现有前向直接消费带行间距的张量视图和转置视图，避免请求级完整拷贝 | capacity candidate; not final prompt；未通过困难验收 |
| F5 | 同一前向在强抵消输入上保持小输出的可用精度，同时约束额外计算和存储 | capacity candidate; not final prompt；未通过困难验收 |

这些条目不是最终题面。缺口操作证据、对应负载常规参考、量化预算、H1–H3反证、全库/平台语义去重及P6轨迹须完成后才可定题。不能将未知CLI参数错误计为能力缺失证据，也不能把内核重建工具调用算入P6。

## 当前提示词文档

项目根目录现有 [10 条 0-1 与 5 条 Feature 提示词](../../adc-008/adc-008_提示词_1209.md)，采用标准可用版式，SHA-256 `55ecf49d1d095c4700239649db9c46c25cac5f36e6bbf492776a8cebfd9262c1`。格式题量已齐；预算、P5、P6 与平台全文排重状态记录在验收文件，尚未计入合格题，TXT 未追加。
