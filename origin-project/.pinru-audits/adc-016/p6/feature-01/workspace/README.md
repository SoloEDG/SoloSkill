# adc-016 延迟标签训练回放台

用同一条输入链路复放曝光、特征发布和延迟到达的二元标签，生成训练行，进行稀疏逻辑回归和观测期内评估。依赖 Python 3.9+、Make 与 C++20 编译器，无需第三方 Python 包或 GPU。

```sh
make check
make bench
make sanitize
python3 -m feedback fixture | python3 -m feedback replay --cutoff 20 --chunk 1
python3 -m feedback fixture | python3 -m feedback train --cutoff 40 --workers 3 --parallel --steps 4
python3 -m feedback fixture | python3 -m feedback train --cutoff 40 --workers 7 --steps 4 --accumulation-mode exposure
python3 -m feedback fixture --size 8000 | python3 -m feedback metrics --cutoff 8100
```

## 数据与计算

- 输入是逐行 UTF-8 JSON。空行跳过，每个记录须以换行终止。损坏或截断的记录报出起始字节。事件 ID 全局唯一，内容相同的重送幂等，冲突重送拒收。
- 特征含实体、业务生效时点和获知时点。输入回放在观测截止前取可见记录。每条曝光按其业务时间选择最近生效的值，同生效时点按获知时点与事件 ID 定序。训练行保留来源。曝光在反馈截止前没有标签时记空。
- 训练为稀疏逻辑回归，一步内各分片使用相同参数，协调者合并梯度并推进 AdaGrad。默认本进程执行各分片，`--parallel` 可启动本机独立进程。报告保留样本次序、损失、更新后的权重和累计统计。
- 指标报告含已有标签的 Brier 损失和对数损失，以及缺标签数量。
- 原生程序提供 `lookup` 和 `rank`。`lookup` 首行是版本和请求行数，随后是“实体 生效时间 获知时间 版本 ID”和“实体 曝光时间”，输入已按一次统一截止过滤。每请求输出版本 ID 或 `-`。`rank` 首行是候选数和结果上限，随后是“候选 ID 分数”；分数降序，同分按输入顺序。

## 坐标累计模式

对某个坐标，令 `g_i` 为第 `i` 条已标注曝光的梯度（该坐标缺失时为零），`N` 为全批已标注曝光数。更新分子始终为 `sum(g_i) / N`，两种模式只改变 AdaGrad 累计量的增量：

- `batch`（默认）：`(sum(g_i) / N)²`。
- `exposure`：`sum(g_i²) / N`。不同曝光的贡献不会在平方前相消；同一曝光内重复坐标先相加，预测、损失和梯度都使用合并后的坐标值。

Python 入口用 `Model(accumulation_mode="exposure")` 启用。自定义稀疏编码可向 `train_step` 和 `predict` 传入同一个 `vectorizer`，返回坐标映射或可能重复的 `(坐标, 值)` 对；多进程下该函数必须可 pickle。续训时保存并恢复 `weights`、`accumulation`、`step` 和 `accumulation_mode`（可用 `dataclasses.asdict` 取出）；不带模式的旧状态按 `batch` 恢复。模型创建后不能重设模式，`train_step` 如显式传入 `accumulation_mode`，必须与模型状态一致。旧累计量无法无损转换；想从旧权重改用新模式，须使用这些权重创建一个累计量为空的新模型。CLI 在 `accumulation_mode` 中报告 `squares` 的统计口径。

测试覆盖逐字节/所有单切点、错码和截断、可见性、冲突重送、真实多进程训练及原生同分边界。`make bench` 固定 seed=16 和 8,000 条曝光，单次预热和七轮测量，核对分片模型状态与原生时点关联，并单独记录 `exposure` 模式七个逻辑分片的单步中位数（上限 30 ms，不含生成、回放和进程启动）。Python 内存记录为 `tracemalloc` 单独一轮，原生调用的父进程跟踪值不含子进程。
