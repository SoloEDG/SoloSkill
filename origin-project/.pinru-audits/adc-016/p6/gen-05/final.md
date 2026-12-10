已在当前工程副本实现固定窗口 Brier 评估。新增 `metrics --horizon H`；不传该参数时，旧指标和训练行为不变。

- 新入口区分首次正反馈、完整跟踪无正反馈、提前终止；恰在窗口终点的正反馈算窗口内，缺少跟踪证据不会被当作负例。
- 按 `cohort` 分别估计，再按各层曝光数汇总。若某层缺少观测支持，总体 Brier 返回 `null`，同时报告受影响人群、不可估计的起始时长和损失上下界。
- `make check` 的 18 项测试和 `make sanitize` 均通过。完整跟踪样本与普通 Brier 一致；同刻反馈与终止、稀有长跟踪均通过手算校验，另有 400 组随机样本与独立精确参考实现一致。
- **8,000 条曝光、单窗口计算中位数为 4.70 ms，低于 30 ms 上限**；包含已解析记录的组装为 10.17 ms。

试跑：`python3 -m feedback fixture --followup | python3 -m feedback metrics --cutoff 40 --horizon 6`。输入和输出说明见 `README.md:23`。