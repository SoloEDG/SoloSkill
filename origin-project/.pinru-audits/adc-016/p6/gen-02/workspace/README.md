# adc-016 延迟标签训练回放台

用同一条输入链路复放曝光、特征发布和延迟到达的二元标签，生成训练行，进行稀疏逻辑回归和观测期内评估。依赖 Python 3.9+、Make 与 C++20 编译器，无需第三方 Python 包或 GPU。

```sh
make check
make bench
make bench-archive
make sanitize
python3 -m feedback fixture | python3 -m feedback replay --cutoff 20 --chunk 1
python3 -m feedback fixture | python3 -m feedback train --cutoff 40 --workers 3 --parallel --steps 4
python3 -m feedback fixture --size 8000 | python3 -m feedback metrics --cutoff 8100
```

## 压缩归档接入

```sh
python3 -m feedback replay --archive-manifest manifest.json --cutoff 20 < archive.gz
```

`replay`、`train`、`metrics` 均支持 `--archive-manifest`；不传时仍从标准输入读取原始 NDJSON。清单示例：`{"segments":[{"offset":0,"length":120},{"offset":120,"length":98}]}`。每个范围是归档中零基、左闭右开的压缩字节范围（`offset` 与 `length`），按偏移递增、不得重叠。每个范围必须恰好包含一个完整 gzip 成员；未列入范围的字节不参与解码。

每段以固定大小的缓冲区解压到临时文件，整个声明范围和 gzip 校验尾部通过后才解析事件文本。连续有效段按字节拼接，允许一行或一个 UTF-8 字符跨段。坏段、截断段和范围内的多余字节会向 stderr 报告段号和声明范围，不阻止输出后续完整记录。每次坏段都会丢弃已有半行，并在后续有效文本中跳过第一个换行及之前的内容；如果一直没有可信换行，就一直跳过。校验通过的文本仍采用严格 NDJSON 规则，解析错误的偏移以已验证的明文字节为准，不计坏段的未知明文。

归档模式下 `--chunk` 仍可控制传输切分，单次读取最多 64 KiB。临时文件的磁盘空间取决于单段解压大小，退出时自动清理。`make bench-archive` 以独立进程验证单段约 8 MiB、每行 24 KiB 的输入（高压缩率和无压缩两种），分别报告输入处理的峰值 RSS 增量和 Python 分配峰值、回放事件驻留、构建峰值和行导出开销。输入测试只计数，不保留已交付事件，也不构造结果行。

## 数据与计算

- 输入是逐行 UTF-8 JSON。空行跳过，每个记录须以换行终止。损坏或截断的记录报出起始字节。事件 ID 全局唯一，内容相同的重送幂等，冲突重送拒收。
- 特征含实体、业务生效时点和获知时点。输入回放在观测截止前取可见记录。每条曝光按其业务时间选择最近生效的值，同生效时点按获知时点与事件 ID 定序。训练行保留来源。曝光在反馈截止前没有标签时记空。
- 训练为稀疏逻辑回归，一步内各分片使用相同参数，协调者合并梯度并推进 AdaGrad。默认本进程执行各分片，`--parallel` 可启动本机独立进程。报告保留样本次序、损失、更新后的权重和累计统计。
- 指标报告含已有标签的 Brier 损失和对数损失，以及缺标签数量。
- 原生程序提供 `lookup` 和 `rank`。`lookup` 首行是版本和请求行数，随后是“实体 生效时间 获知时间 版本 ID”和“实体 曝光时间”，输入已按一次统一截止过滤。每请求输出版本 ID 或 `-`。`rank` 首行是候选数和结果上限，随后是“候选 ID 分数”；分数降序，同分按输入顺序。

测试覆盖逐字节/所有单切点、错码和截断、可见性、冲突重送、真实多进程训练及原生同分边界。基准固定 seed=16，针对 8,000 条曝光，单次预热和七轮测量，分别核对分片模型状态与原生时点关联。Python 内存记录为 `tracemalloc` 单独一轮，原生调用的父进程跟踪值不含子进程。
