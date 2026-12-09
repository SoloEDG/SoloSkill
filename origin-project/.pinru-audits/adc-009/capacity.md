# ADC-009 当前容量状态

旧15题全部撤回，原容量登记保存在 `/Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-009/historical/capacity.md`。真实内核工程验证通过不证明困难题容量。目标仍为10条0-1、5条Feature、0条Bug，当前合格数0。

| 研究槽位 | 目标 | 状态 |
|---|---|---|
| adc-009-G1 | 依赖图任务执行：仅当前置任务结果就绪时运行后继，并交付与串行拓扑执行一致的输出 | research-only-pending；未通过困难验收 |
| adc-009-G2 | 嵌套任务的作用域完成：父任务返回后仍等待其动态创建的全部后代 | research-only-pending；未通过困难验收 |
| adc-009-G3 | 取消任务组：取消生效后未领取任务不执行，已领取任务结果按明确契约收敛 | research-only-pending；未通过困难验收 |
| adc-009-G4 | 延迟就绪任务：等待期间不占用执行线程，到期后进入可执行工作集 | research-only-pending；未通过困难验收 |
| adc-009-G5 | 动态容量：运行中超出固定容量的突发可继续入队，读者不接触失效存储 | research-only-pending；未通过困难验收 |
| adc-009-G6 | 整批准入：一次提交的任务组全部被接收或全部拒绝，不留下部分生效任务 | research-only-pending；未通过困难验收 |
| adc-009-G7 | 任务崩溃后的磁盘持久恢复 | rejected；未通过困难验收 |
| adc-009-G8 | 有时限任务的优先执行：持续短任务流下仍履行已接收长任务的等待上限 | research-only-pending；未通过困难验收 |
| adc-009-G9 | 多个独立生产线程并行提交到工作池，仍保证每项只执行一次 | research-only-pending；未通过困难验收 |
| adc-009-G10 | 携带独占资源的任务：领取、拒绝和异常退出时资源恰好销毁一次 | research-only-pending；未通过困难验收 |
| adc-009-F1 | 降低现有原子队列内存序成本而保持相同任务语义 | rejected；未通过困难验收 |
| adc-009-F2 | 间歇突发时让空闲窃取线程休眠且新任务到达可可靠唤醒 | research-only-pending；未通过困难验收 |
| adc-009-F3 | 将完成记录占用压到与并发度相关的固定空间 | rejected；未通过困难验收 |
| adc-009-F4 | 一次窃取领取连续一批任务，批内任务仍恰好执行一次 | research-only-pending；未通过困难验收 |
| adc-009-F5 | 长任务处理途中让出剩余计算，避免短任务长期等待 | research-only-pending；未通过困难验收 |

这些条目不是最终题面。缺口操作证据、对应负载常规参考、量化预算、H1–H3反证、全库/平台语义去重及P6轨迹须完成后才可定题。不能将未知CLI参数错误计为能力缺失证据，也不能把内核重建工具调用算入P6。

## 第二轮题面草案状态

项目根目录现有 [10 条 0-1 与 5 条 Feature 提示词文档](../../adc-009/adc-009_提示词_1209.md)。它是完整待验草案，SHA-256 `77183bea7b75a402a843963c04db142214fd55de422b18065e82ee36fe0239e7`；预算、P5、P6 与平台全文排重未完成，不计成文候选或合格题，TXT 未追加。
