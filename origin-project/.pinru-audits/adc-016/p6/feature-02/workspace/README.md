# adc-016 延迟标签训练回放台

用同一条输入链路复放曝光、特征发布和延迟到达的二元标签，生成训练行，进行稀疏逻辑回归和观测期内评估。依赖 Python 3.9+、Make 与 C++20 编译器，无需第三方 Python 包或 GPU。

```sh
make check
make bench
make sanitize
python3 -m feedback fixture | python3 -m feedback replay --cutoff 20 --chunk 1
python3 -m feedback fixture | python3 -m feedback train --cutoff 40 --workers 3 --parallel --steps 4
python3 -m feedback fixture | python3 -m feedback train --cutoff 40 --steps 6 --decay 0.01 --freeze 15273 2 4 --freeze 15273 5 6
python3 -m feedback fixture --size 8000 | python3 -m feedback metrics --cutoff 8100
```

## 数据与计算

- 输入是逐行 UTF-8 JSON。空行跳过，每个记录须以换行终止。损坏或截断的记录报出起始字节。事件 ID 全局唯一，内容相同的重送幂等，冲突重送拒收。
- 特征含实体、业务生效时点和获知时点。输入回放在观测截止前取可见记录。每条曝光按其业务时间选择最近生效的值，同生效时点按获知时点与事件 ID 定序。训练行保留来源。曝光在反馈截止前没有标签时记空。
- 训练为稀疏逻辑回归，一步内各分片使用相同参数，协调者合并梯度并推进 AdaGrad。默认本进程执行各分片，`--parallel` 可启动本机独立进程。报告保留样本次序、损失、更新后的权重和累计统计。
- 指标报告含已有标签的 Brier 损失和对数损失，以及缺标签数量。
- 原生程序提供 `lookup` 和 `rank`。`lookup` 首行是版本和请求行数，随后是“实体 生效时间 获知时间 版本 ID”和“实体 曝光时间”，输入已按一次统一截止过滤。每请求输出版本 ID 或 `-`。`rank` 首行是候选数和结果上限，随后是“候选 ID 分数”；分数降序，同分按输入顺序。

## 冻结与衰减

- `--freeze COORD START STOP` 可重复使用，对同一坐标的区间取并集。全局步从 1 起算，`START` 冻结、`STOP` 恢复。Python 调用可用 `Model(freeze_intervals={15273: [(2, 4), (5, 6)]}, decay=0.01)`。坐标 `0` 是偏置，`1` 是特征值，实体坐标是 UTF-8 实体名的 8 字节 BLAKE2b 整数取模 `65536` 后加 `2`。示例中的 `15273` 对应“上海”；哈希冲突的实体共享坐标和策略。
- 同一步的预测、损失、梯度都读步初权重，包含被冻结的权重。步末，活跃坐标先将旧权重乘以 `1 - decay`，再减去本步 AdaGrad 更新；没有梯度的已登录活跃坐标也会衰减。冻结时既不衰减，也不写入权重或累计量。启用冻结或正衰减时，无标签批次也推进全局步；无配置时保留原有行为。
- `model.weights[key]`、`predict` 和 `dict(model.weights)` 都读取截至当前已完成步的权重。衰减只在访问单个坐标时补算漏过的未冻结步；训练和分片只读取本步用到的坐标。CLI 在最后一次性导出完整权重。

测试覆盖逐字节/所有单切点、错码和截断、可见性、冲突重送、真实多进程训练及原生同分边界。基准固定 seed=16，针对 8,000 条曝光，单次预热和七轮测量，分别核对分片模型状态与原生时点关联。Python 内存记录为 `tracemalloc` 单独一轮，原生调用的父进程跟踪值不含子进程。

`make bench` 的 `sparse_training` 额外计时 65,536 个初始权重、20 步、每步最多 128 个坐标（单进程、3 个分片），包含模型初始化、训练和每步一次预测，不含全模型导出；七轮整段中位耗时上限为 45 ms。计时结束后逐坐标校验未触及权重。
