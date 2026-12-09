# ADC-008 服务基线实施审计

本记录绑定 `service-implementation-manifest.json` 的九个工程文件 SHA-256；冻结前旧 bench 源码哈希不再适用。未修改根题面、TXT 或当前 acceptance。原 Metal fused 核从 `bench.mm` 提取到共享头，`service.mm` 和原 bench 使用同一源码；新增长驻 JSONL、独立生产/消费线程、有界 FIFO、固定权重单向量请求、真实 Metal command buffer 批提交与读回、id 回填、失败/拒绝终态、EOF 排空和可重复回放。已接纳输入与模型各有 SHA-256 摘要。服务观测计时从实际接纳到 GPU 完成且输出复制到 host；JSON 序列化/写 stdout 不在逐请求延迟中。`--verify` 用 double 参考，稳态性能测量不启用。

`npm run test:all` 退出 0：原 native 4 项、新服务 5 项、CPU Sanitizer、前端类型/单测/构建。新服务测试覆盖在线 stdin 未结束即返回、两个不同向量的独立数值参考、重复 id/非法长度、突发和稀疏完整回放、输入摘要跨批上限一致、验证开关与资源字段。完整输出见 `service-final-full-check.log`。构建仍报告既有 `fastMathEnabled` 在当前 SDK 上弃用警告；不改变其数值选项。

同一最终源码在 macOS 26.5.2 / Apple M4 / Apple clang 21 上，每种配置独立进程重复 5 次，原始逐请求/批时间样本在 `service-replay-raw.json`，汇总在 `service-replay-summary.json`，执行脚本为 `measure_service.py`：

| 回放 | 批上限 | p95 中位数 | 吞吐中位数 | 自有 Metal 分配峰值 |
| --- | ---: | ---: | ---: | ---: |
| 128 请求、计划 0.025 ms 间隔 | 1 | 28.295 ms | 3905/s | 8704 B |
| 同上 | 16 | 1.707 ms | 35428/s | 14464 B |
| 20 请求、计划 1 ms 间隔 | 1 | 1.079 ms | 1025/s | 8704 B |
| 同上 | 16 | 1.058 ms | 1025/s | 14464 B |

20 次运行均全部完成、零拒绝；同轨迹在批上限 1/16 时输入与模型摘要分别相同。两条回放用 `--verify` 另跑参考校验，最大 scaled 误差分别为 7.62599518e-7、5.302714784e-7，见 `service-reference-verified.json`。设备采样分配高水位在这些运行中均为 475136 B；进程 RSS 约 14.2–14.35 MB，详见原始结果。三个资源字段口径不同：自有 MTLResource 的 `allocatedSize` 合计、`MTLDevice.currentAllocatedSize` 事件点采样、进程 RSS 高水位；均非物理 GPU 驻留峰值。等待和处理在真实主机调度下波动，既无产品 SLO 也未设题面阈值；这些测量只构成后续同语义方案的参考。

设计影响：G8 原“新增请求服务”核心现已进入基线，必须撤回作为 0-1 候选；对有来源期限的调度扩展可另立 Feature 方向，不能沿用旧证据。G1/G4/G9 的旧简单方案反证仍有效，其余研究目标均须以此新快照重测缺口、强常规参考、H1/H2/H3 与 P6。当前未生成任何合格题。

范围限制：模型固定 K=64、N=32 与一套权重；还没有取消、截止期调度、热更新、异形组、低精度或适配器。JSONL 进程在 EOF 后排空退出；运行期间保存 id 集与原始时延样本，空间随本次已接纳请求数增长，因此它是有界队列的实验服务，不宣称无限时长固定空间运行。`--summary-only` 省略成功结果正文，但保留原始测量样本；队列容量拒绝是显式结果。平台历史查重、逐题 P5/P6 与整套 10+5 容量仍待独立验收。
