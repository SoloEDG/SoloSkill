# adc-016 延迟标签训练回放台

用同一条输入链路复放曝光、特征发布和延迟到达的二元标签，生成训练行，进行稀疏逻辑回归和观测期内评估。依赖 Python 3.9+、Make 与 C++20 编译器，无需第三方 Python 包或 GPU。

```sh
make check
make bench
make sanitize
python3 -m feedback fixture | python3 -m feedback replay --cutoff 20 --chunk 1
python3 -m feedback fixture | python3 -m feedback train --cutoff 40 --workers 3 --parallel --steps 4
python3 -m feedback fixture --size 8000 | python3 -m feedback metrics --cutoff 8100
python3 -m feedback fixture --followup | python3 -m feedback metrics --cutoff 40 --horizon 6 --chunk 1
```

## 数据与计算

- 输入是逐行 UTF-8 JSON。空行跳过，每个记录须以换行终止。损坏或截断的记录报出起始字节。事件 ID 全局唯一，内容相同的重送幂等，冲突重送拒收。
- 特征含实体、业务生效时点和获知时点。输入回放在观测截止前取可见记录。每条曝光按其业务时间选择最近生效的值，同生效时点按获知时点与事件 ID 定序。训练行保留来源。曝光在反馈截止前没有标签时记空。
- 训练为稀疏逻辑回归，一步内各分片使用相同参数，协调者合并梯度并推进 AdaGrad。默认本进程执行各分片，`--parallel` 可启动本机独立进程。报告保留样本次序、损失、更新后的权重和累计统计。
- 不指定 `--horizon` 的指标报告仍为已有标签的 Brier 损失和对数损失，以及缺标签数量。
- 原生程序提供 `lookup` 和 `rank`。`lookup` 首行是版本和请求行数，随后是“实体 生效时间 获知时间 版本 ID”和“实体 曝光时间”，输入已按一次统一截止过滤。每请求输出版本 ID 或 `-`。`rank` 首行是候选数和结果上限，随后是“候选 ID 分数”；分数降序，同分按输入顺序。

## 固定预测窗口

`metrics --horizon H` 评估曝光后经过 `0` 至 `H`（含端点）是否出现首次正反馈；`H` 是非负整数，单位同事件时间。曝光的 `score` 应是针对该窗口的预测概率。`--cutoff` 是绝对观察截止，只纳入 `seen <= cutoff` 的曝光及跟踪记录；不会因为时钟已跨过窗口，就把未收到的反馈判为负例。原有 `label` 保留给训练和旧指标，不自动转换成跟踪证据。

新增 NDJSON 记录 `followup`，通过 `sample` 引用曝光 ID，`time` 是绝对业务时间，`seen` 是记录可见时间。以下是三种不同曝光的示例：

```jsonl
{"type":"followup","id":"wa","sample":"a","time":14,"seen":15,"status":"positive"}
{"type":"followup","id":"wb","sample":"b","time":16,"seen":20,"status":"complete"}
{"type":"followup","id":"wc","sample":"c","time":12,"seen":13,"status":"censored"}
```

- `positive` 确认 `time` 是首次正反馈；若它晚于窗口末端，则该窗口为负例。
- `complete` 确认已完整跟踪至 `time`（含该时点），期间无正反馈，可用多条记录逐步延长已确认覆盖。
- `censored` 表示跟踪在 `time` 结束，只确认覆盖至该时点（含该时点）。若它早于窗口末端，结果未知；若首次正反馈恰与结束同刻，则记为正例。没有可见跟踪记录也记为未知，且不假定覆盖曝光时点。

窗口报告在各 `cohort` 内用逆 Kaplan–Meier 估计仍被跟踪的概率，再以逆概率加权计算 Brier 损失。同刻先计正反馈、再从剩余风险集中计跟踪终止；正例与窗口结束仍可判定的负例都使用对应时点终止发生前的跟踪概率。每层用原始曝光数作分母，总体也按各层原始曝光数汇总。估计假设同一 `cohort` 内删失与正反馈时间及预测损失独立；稀有长跟踪仍纳入，不截断权重，估计可能因样本少而波动。

`cohorts` 保留各层的曝光、正例、负例、删失计数和窗口末端删失前的跟踪概率 `censor_survival`。若某层在请求窗口之前失去全部跟踪支持，`unsupported_cohorts` 列出受影响层、`unsupported_from` 给出该层第一个无法估计的整数时长，层及总体 `brier` 都为 `null`，不丢弃该层继续汇总。`brier_bounds` 则是把每条结果未知的曝光在 0 和 1 两种结局下的最小、最大平方误差分别纳入得到的样本损失范围，不是置信区间。

测试覆盖逐字节/所有单切点、错码和截断、可见性、冲突重送、真实多进程训练、原生同分边界及固定窗口评估。基准固定 seed=16，针对 8,000 条曝光，单次预热和七轮测量，核对分片模型状态、原生时点关联及固定窗口计算。`window_metrics` 计单窗口指标计算，校验中位数不超过 30 ms；`window_replay_and_metrics` 另外包含从已解析回放中组装跟踪记录的时间。Python 内存记录为 `tracemalloc` 单独一轮，原生调用的父进程跟踪值不含子进程。
