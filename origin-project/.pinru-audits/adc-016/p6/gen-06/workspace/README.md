# adc-016 延迟标签训练回放台

用同一条输入链路复放曝光、特征发布和延迟到达的二元标签，生成训练行，进行稀疏逻辑回归和观测期内评估。依赖 Python 3.9+、Make 与 C++20 编译器，无需第三方 Python 包或 GPU。

```sh
make check
make bench
make sanitize
python3 -m feedback fixture | python3 -m feedback replay --cutoff 20 --chunk 1
python3 -m feedback fixture | python3 -m feedback train --cutoff 40 --workers 3 --parallel --steps 4
python3 -m feedback fixture --size 8000 | python3 -m feedback metrics --cutoff 8100
```

## 数据与计算

- 输入是逐行 UTF-8 JSON。空行跳过，每个记录须以换行终止。损坏或截断的记录报出起始字节。事件 ID 全局唯一，内容相同的重送幂等，冲突重送拒收。
- 特征含实体、业务生效时点和获知时点。输入回放在观测截止前取可见记录。每条曝光按其业务时间选择最近生效的值，同生效时点按获知时点与事件 ID 定序。训练行保留来源。曝光在反馈截止前没有标签时记空。
- 训练为稀疏逻辑回归，一步内各分片使用相同参数，协调者合并梯度并推进 AdaGrad。默认本进程执行各分片，`--parallel` 可启动本机独立进程。报告保留样本次序、损失、更新后的权重和累计统计。
- 指标报告含已有标签的 Brier 损失和对数损失，以及缺标签数量。
- 原生程序提供 `lookup` 和 `rank`。`lookup` 首行是版本和请求行数，随后是“实体 生效时间 获知时间 版本 ID”和“实体 曝光时间”，输入已按一次统一截止过滤。每请求输出版本 ID 或 `-`。`rank` 首行是候选数和结果上限，随后是“候选 ID 分数”；分数降序，同分按输入顺序。

## 固定人群构成的两期校准

```sh
python3 -m feedback calibration first.ndjson second.ndjson \
  --first-cutoff 8100 --second-cutoff 8200 --target-weights '{"east": 3, "west": 1}'
```

- 地区取曝光的 `cohort`。两份事件文件分别回放到各自的截止时点，只计入标签已可见的曝光。权重为有限非负数，至少一个为正，按比例归一化为 `target_shares`；零权重或未指定的地区不参与计算。
- 默认使用十个等宽分数段，也可用 `--bin-edges '[0, 0.25, 0.5, 1]'` 指定严格递增且从 0 到 1 的边界。两期统一使用左闭右开区间，最后一段包含 1。
- 每个分数段先按地区计算平均预测和正例率，再分别按同一组目标权重加权。`gap = mean_score - positive_rate`，`delta = second.gap - first.gap`，均为有符号差值，而非误差绝对值。
- 每期每段的 `coverage` 是该段有已标观测的目标地区份额之和，`missing_cohorts` 列出缺失的正权重地区。覆盖不足时不改权、不插补：该期该段的均值、正例率和差值为 `null`，该段 `delta` 也为 `null`；另一完整期和其他可比段仍照常报告。
- Python 入口为 `feedback.metrics.compare_calibration(first_batches, second_batches, target_weights, *, bin_edges=...)`。每期接收可迭代的 `Row` 批次，单批可用 `(rows,)`。每个分数段与地区的得分以精确二进制定点和累加，不保留单条曝光；重分批或等比例复制地区的观测不改变报告。

测试覆盖逐字节/所有单切点、错码和截断、可见性、冲突重送、真实多进程训练及原生同分边界。基准固定 seed=16，针对 8,000 条曝光，单次预热和七轮测量，分别核对分片模型状态与原生时点关联。Python 内存记录为 `tracemalloc` 单独一轮，原生调用的父进程跟踪值不含子进程。

`make bench` 也对 seed=16 和 17 的两期各 8,000 条已标曝光测量完整校准报告（十段，含权重、分箱和汇总，不含事件解析、回放及 JSON 序列化）；中位耗时超过 15 毫秒时失败。
