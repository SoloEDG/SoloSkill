# 竞争风险生存训练台 · adc-020
Python 3.9+，仅标准库，CPU本机及真实多进程训练。

```sh
make check
make demo
make bench
```

记录为 UTF-8 NDJSON，每行一名观察对象：id、entry、exit、cause（0为右删失，1..K为互斥原因）、weight（默认1）、revision（默认0）。每条记录以换行结束。完整记录才发布；同身份更高修订替换旧观察；冲突拒收。
时间段是 (前端点,后端点]；恰落分界的事件属于左段。入组以前不计暴露，观察到退出时终止。模型参数是每段每原因的对数发生强度。似然以无事件生存到退出、并在已知事件退出时发生该原因解释观察；训练按观察权重平均。预测条件为起始时刻仍无事件；各原因共享生存量，生存加全部累计发生概率为1。

职责与所有权：observations 的不可变观察及 Cohort 发布版本；stream 持有尚未完成记录；timeline 负责时间域及暴露编译；objective 产生不可变似然贡献；training 持有不可变模型/动量与步号并由父进程完成一次更新；prediction 计算联合概率；diagnostics 负责风险暴露/事件量及MLE；checkpoint 负责完整训练状态和时间口径的校验恢复。CLI把这些能力连成同一链路。各模块只通过返回值/公开方法交接，无共享可变模型。

当前支持精确事件、右删失、延迟入组、固定段强度及已知事件原因。不会把检查区间、重复发作、多状态转移或随访选择机制当作精确事件。研究扩展应保持既有契约兼容。
输入数据为本项目合成观察，无现实个体数据。项目源码为本次原创，采用 MIT 许可。模型背景参见 lifelines 的 PiecewiseExponentialFitter / AalenJohansenFitter 文档；未复制其代码。

多进程浮点汇合允许末位舍入差异；固定负载测试以绝对误差 1e-13 对照集中训练，不承诺跨分片逐位相同。

### 完整组 Gamma 共享风险

新增 `survival.frailty`，不改变原有独立对象接口。组记录增加 `group`（组身份）和
`roster`（完整成员 id 名单，每条记录都携带）；成员身份为 `(group, id)`，名单顺序无关。
`GroupCohort` 可接入原有 `RecordStream`，保留原始修订及冲突证据。
`assemble(shards, causes)` 汇合各进程分片后，取每名成员的最高修订，去除完全相同的副本。
缺人、最高修订内容冲突、名单不一致的组整体隔离，原因列在 `rejected`；其他完整组继续训练。
更高修订可解决旧版本冲突。不得先在各分片筛掉未完整组，否则会丢失全局组信息。
组模式要求成员权重为 1，避免将任意加权伪似然误认为所声明的概率模型。

令 `V ~ Gamma(shape=1/theta, rate=1/theta)`，均值 1、方差 theta。
`A` 是完整名单所有成员从 0 到各自 entry 的累计基础风险之和；`B` 是 entry 到 exit
的风险之和；`D` 是非零 cause 的数量。每组训练概率为

```
prod(event intensities) * E[V**D exp(-V*(A+B))] / E[exp(-V*A)]
```

分母明确属于**训练的共同入组选拔条件**，不能只对 post-entry 风险套总体 Gamma 分布。
实现用 `log1p`、有限乘积和小参数级数，避免小 theta 时 Gamma 函数相减造成误差。
`compile_groups(grid, batch, causes)` 预编译暴露；
`evaluate_groups(compiled, log_rates, theta, gradient=True)` 返回总负对数似然、对数强度梯度、
直接对 theta 的梯度、组数和身份。`gradient=False` 为预载纯似然路径。

```python
from survival.training import FrailtyState
from survival.frailty import train_group_step, predict_group

state = FrailtyState(log_rates, velocity, theta=0.5)
state, report = train_group_step(state, grid, shards, workers=3)
p = predict_group(state, grid, complete_group_records,
                  target="a", cutoff=3.0, stop=10.0)
```

一次更新在父进程执行原有动量规则，按**完整组数量**平均梯度；同时更新 theta 及其动量，
theta 投影到 `[1e-6, 2]`。父进程先汇合真实工作进程读取的分片，再分派完整组计算。
按组身份排序后用 `fsum` 归约，输入排列及实际分片分配不改变结果。
没有可用组时返回原 state 对象（包括步号和动量），报告 loss 为 `None`。
`FrailtyState` 的指纹和版本 2 检查点包含 theta 及其动量；版本 1 检查点仍兼容。
独立对象接口拒绝组数据/组模型，防止无意退回独立训练或预测。

预测要求完整一致名单、所有 entry 不晚于 cutoff，目标被观察为无事件直至 cutoff。
目标在 cutoff 当时发生事件也不再适用。其他成员只贡献 `min(exit, cutoff)` 以前的暴露，
只有 `exit <= cutoff` 的非零 cause 才贡献事件；删失只贡献到删失时的生存暴露。
共同入组证据贡献 A **一次**，目标自身及其他成员的截止观察另贡献 B_known。
后验为 `Gamma(1/theta+D_known, 1/theta+A+B_known)`。分段积分后验生存量的下降，
按该段原因强度比例分配 CIF，返回 survival 和各原因 incidence。
截止以后发生的事件、原因或退出时刻不会影响预测。
`prediction_evidence(...)` 可单独调用，返回不可变的 `selection_members`、
每名成员 `(id, entry, observed_until, known_cause, revision)`、两类暴露及事件数；
此证据也附在预测结果中，可独立于似然数值审计其范围。

CLI 使用 `--theta 0.5` 开启组模式，输入为上述带名单的 NDJSON；可指定
`--target-group g --target a --cutoff 3 --stop 10` 输出组预测及证据，
`--workers` 和 `--checkpoint` 同样适用。不指定预测目标时只输出训练报告。

验证：`make check` 包括独立 45 位 Decimal 数值 Gamma 积分、积分阶数收敛、
独立微扰梯度、预测积分、单独的证据范围测试、隔离/修订/流输入、真实多进程分配和检查点。
`python3 benchmarks/frailty.py` 对题定 500×4、32 段、3 原因数据执行五轮预载纯似然测量，
报告全部计时及中位数，并在超过 35ms 时失败。实现及验证均仅使用 Python 标准库。
