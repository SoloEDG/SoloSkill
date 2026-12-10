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

## 第三方曝光 CSV

`replay`、`train` 和 `metrics` 默认仍读逐行 JSON；用 `--input-format csv` 读取 UTF-8 曝光。单批直接重定向标准输入；多批按原字节拼接，并按顺序为每批提供一个 `--csv-batch-bytes`：

```sh
cat batch-a.csv batch-b.csv | python3 -m feedback replay --input-format csv --chunk 1 \
  --csv-batch-bytes "$(wc -c < batch-a.csv | tr -d ' ')" \
  --csv-batch-bytes "$(wc -c < batch-b.csv | tr -d ' ')"
```

- 每批第一条记录是表头；`id,entity,time,seen,cohort,group,score` 必须各出现一次，顺序任意。可添加 `type` 列（值必须是 `impression`）；其他列读过但不进入事件。文本列 `entity`、`cohort`、`group` 可以为空，标识和数值仍按事件规则校验。
- 支持 LF、CRLF 和单独的 CR；引号内的换行保留原样，双写引号还原成一个引号。批尾字段完整时可以没有行尾符。回放输出 `source.start`、`source.end`，为拼接输入中从零开始的半开字节区间，包含原记录行尾符（若有）。幂等重送保留首条事件的来源。
- 坏表头、缺列、非法值或截断记录会在标准错误中报告；本批已交付记录仍参与回放，本批剩余内容不再解析，只在显式下一批边界恢复。批长与输入不符也会报告，不把未声明字节当作新批次。
- 库接口 `feedback.csv_events.CSVEventReader` 逐块调用 `feed(bytes)`，到可信批界时调用 `finish_batch()`；两个接口均须消费完迭代器再进行下一次调用。`read_csv_events()` 从二进制流按批长产出训练入口兼容的曝光事件，可以与现有特征及标签事件一起交给 `Replay`。默认单条 CSV 逻辑记录和单次 CSV 流读取各限 64 KiB；训练和回放自行保存的事件、索引及模型不属于解析缓冲。

测试覆盖逐字节/所有单切点、错码和截断、可见性、冲突重送、真实多进程训练及原生同分边界。基准固定 seed=16，针对 8,000 条曝光，单次预热和七轮测量，分别核对分片模型状态与原生时点关联。Python 内存记录为 `tracemalloc` 单独一轮，原生调用的父进程跟踪值不含子进程。
