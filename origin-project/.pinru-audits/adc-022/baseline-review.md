# adc-022 基线工程复核（作者侧）

冻结快照：`snapshot.json`，`snapshotSha256=211345615feb29af6d83e62ee593cb175b954eceb12efcedcb1bbc24e857478f`，27 个源文件；题面单独冻结，`promptSha256=d8f0135dd0d5c1a46128064791c959b19f46c33b184da91620fbce4d083ed5a7`（题面在后续复核中可能修订，届时更新哈希并重跑受影响验证）。

## 1. 环境与运行入口

- macOS 26.5.2 ARM64，10 核；Python 3.9.6；NumPy 2.0.2；标准库 `unittest`；多进程用 `multiprocessing` spawn。
- `make check`：compileall + 26 个单测，含真实 2 进程副本；结果 OK（`logs/check.log`）。
- `make demo`：8 步训练，保存检查点并审计；ε 与参数范数见 `logs/demo.log`。
- `make bench`：同语义负载基准，见 `logs/bench.log`：
  - `grad_loop_ms=2.59`（128 样本 × 8224 参数），`grad_peak_mb=8.93`
  - `step3_ms=14.21`（3 步，批 128），`step_peak_mb=17.71`
  - `rdp_1000_steps_ms=1.16`，`ckpt_save/load=0.31/0.12 ms`
- 单步墙钟（`logs/step-time.log`）：replica 1 进程 0.8 ms；2 进程 78 ms；4 进程 87 ms；shard 2 进程 172 ms；shard 4 进程 177 ms（spawn 启动占主要部分，预算须含启动）。
- 参考实现：中心差分、Decimal 高精度 RDP、dense clipped mean；与主实现误差在测试与探针中记录。

## 2. 能力模块与端到端调用

9 个模块的职责、公共接口、状态所有权与依赖见 `architecture.json`。真实调用链是
`plan → grads → norms → clip → merge → noise → commit → account`，`state` 读写快照。
CLI 与测试只是调用方，不计模块。每个模块至少在下列一处有真实运行证据：

| 模块 | 运行证据 |
|---|---|
| plan | `tests TestPlan` 3 项；demo 每步 batch 64 |
| grads | `TestGradients` 中心差分；bench grad_loop_ms |
| norms | `TestGradients.test_clip_factors`；shard 等价测试 |
| clip | `TestAccumulation` 2 项；gaps chunks 1/3/7 |
| noise | `TestNoise` 3 项；gaps2 噪声重复/幅度 |
| merge | `TestMerge` 2 项；gaps workers 2/3/4 |
| commit | `TestOptimizer`；gaps2 失败注入 |
| account | `TestAccounting` 4 项；bench rdp_1000_steps_ms |
| state | `TestCheckpoint` 2 项；demo audit |

## 3. 已实测的基线与缺口（内部证据，不进入题面）

| 主题 | 命令/负载 | 观察 | 对应槽位 |
|---|---|---|---|
| 物理切分 | 批 64，chunk 1/3/7，σ=0 | chunk 3 与 chunk 0 最大差 2.29e-2；chunk 7 差 6.48e-2；chunk 1 与 0 相同 | Bugfix-1 |
| 进程划分 | 批 64，workers 1/2/3/4 | 3 进程与单进程差 9.02e-4；2/4 进程差 1e-17 | Bugfix-1 |
| 噪声键 | 512 条、批 64（8 步/epoch） | 第 0 步与第 8 步 local_step 同为 0，噪声向量逐位相同 | 诊断-1 |
| 噪声幅度 | 乘子 0.1、裁剪 1.0、批 64 | 实测平均更新噪声标准差 8.86e-2，账本口径应为 1.56e-3（σC/B），系数差 64 倍 | Bugfix-3 |
| 检查点恢复 | 5 步后保存，重载后续跑 | 恢复后第 6 步与不中断第 5 步差 4.19e-1；账本 attempted 重置 | 功能-3、迁移-1 |
| 失败原子性 | 参数更新后注入失败 | attempted 由 0 变 1，ε 0→107.35，参数已改变 | Bugfix-2 |
| 参数分片 | shard 2 与 replica 单进程 | 更新差 1.39e-17，说明分片数值路径本身正确 | 基线正确性 |
| 缺失能力 | CLI/API | 无 Poisson 抽样、无共享参数模型、无逐提交账本、无贡献幂等键、无目标 ε 校准、无累积窗口、无 v2 迁移 | 功能-1/2/4/5/6/7、迁移-1 |

缺口探测脚本：`probes/gaps.py`、`probes/gaps2.py`、`probes/step_time.py`、`probes/budget_probe.py`；原始输出在 `logs/`。

## 4. 最简单完整方案的前置挑战

- 直接调用 Opacus：其 `PrivacyEngine`、`GradSampleModule`、`DPDataLoader` 可覆盖 Poisson 抽样、逐样本裁剪、噪声与基本 RDP 记账；但本项目题面要求的“重试同一步幂等”“跨进程贡献围栏”“换分片数恢复后同一步等价”“按已提交步逐条账本”“目标 ε 校准 + 失败步语义”“累积窗口只释放一次”“旧格式保守迁移”不是其公开入口的直接语义，需要引擎状态层。故不因“已有库”整体淘汰，但每个槽位若被现成入口直接满足即淘汰；先导实跑时验证。
- 纯 NumPy 最短路径：固定批采样器 + 线性模型已能跑通 DP-SGD 主干；Poisson 抽样、共享参数、累积窗口和校准各自可以在百行内实现，因此这些槽位不能只靠“功能缺失”成立。它们的 H1/H2/H3 证据必须落在跨模块契约上：样本身份如何进入合并与账本、净贡献如何跨分片、窗口失败时噪声/账本/模型的三者一致性。不能用“新增一个函数”作难度。
- Bugfix/诊断槽位的最短路径确实很短（计权、噪声键、噪声尺度各是局部改动）。是否达到 P6 与 H3，必须由先导实跑与独立复核决定；若不足 50 次有效调用或 H3 不成立，按技能换目标，不为凑数拆命令。

## 5. 模块耦合审查

- 无循环依赖；`state` 只序列化其他模块的公开快照，不直接读写私有字段。
- 可变状态只有 `SGD`（参数/动量）与 `Accountant`（attempted 计数），二者都由 `Engine` 编排，worker 进程只读参数快照并通过不可变 `Contribution`/字典返回。
- 多进程路径与单进程路径共享 `grads/norms/clip` 纯函数，数值差异只来自求和顺序与进程启动，测试以 1e-12 断言。
- 已知耦合风险：replica 路径的“按 worker 均值再平均”与 clip 的“按 chunk 均值再平均”是同一权重缺陷的两个入口，修 Bugfix-1 必须同时覆盖，否则 worker 划分仍会漂移。
