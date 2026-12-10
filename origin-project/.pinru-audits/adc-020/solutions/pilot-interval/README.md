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

支持精确事件、右删失、延迟入组，以及复查区间内首次事件。可选字段 `last_clear` 表示首次事件在 `(last_clear, exit]`；必须满足 `entry <= last_clear < exit`，不能为 null。带此字段时，`cause=0` 表示原因未知但事件已经发生，`cause=1..K` 表示已知原因。不带此字段时沿用原有语义（0 为右删失）。重复发作、多状态转移及随访选择机制不在此模型中。
输入数据为本项目合成观察，无现实个体数据。项目源码为本次原创，采用 MIT 许可。模型背景参见 lifelines 的 PiecewiseExponentialFitter / AalenJohansenFitter 文档；未复制其代码。

多进程浮点汇合允许末位舍入差异；固定负载测试以绝对误差 1e-13 对照集中训练，不承诺跨分片逐位相同。


区间观察示例及一次更新：

```sh
python3 -m survival data/interval.jsonl --ends 1,2,4 --causes 3 --steps 1 --workers 2
python3 benchmarks/interval.py
```

令每段总强度为 R，候选原因强度为 q（已知原因取该原因强度，未知原因取 R）。区间与某段交集为 `(a,b]` 时，其概率贡献为
`exp(-H(entry,a)) * q * (1-exp(-R*(b-a))) / R`。
各段贡献相加得到条件于入组时无事件的观察概率，负对数即损失。
实现用 `expm1`、对数求和及小参数展开，避免相近生存概率相减；极小概率即使不能表示为浮点概率，也可输出有限的对数似然。
梯度为后验期望暴露乘各原因强度，减去对应段及原因的后验事件概率。
已知原因的其他原因归属严格为零；未知原因在每段按原因强度比例分配。

`objective.evaluate(grid.compile(rows), log_rates)` 返回加权损失、全部对数强度梯度及权重总和。
`objective.likelihood(compiled, log_rates)` 仅计算加权负对数似然，不计算梯度。
`objective.event_posterior(compiled_row, log_rates)` 返回条件于该观察及入组无事件的段×原因联合归属；事件观察总和为 1，删失观察全为 0。
CLI 的 `observations` 输出初始模型下每条观察的加权损失、梯度、联合归属及段/原因边缘归属；`observation_model` 标明初始模型指纹。
`log_rates`、`velocity`、`step` 输出训练后的状态，`history` 保留各步加权平均损失。
区间事件时间是潜变量，因此混合队列的 diagnostics 不输出虚假的精确暴露 MLE（相应字段为 null），并单独报告区间事件数。

验证包括独立 50 位 Decimal 数值积分、独立中心微扰、跨段及 1e-8 区间、极小概率、区间可加性、归属归一化、拒收后的版本/步号不变，以及 2000 条观察在重排和真实 3/4 进程下的更新对照。
`benchmarks/interval.py` 在计时前构造及编译指定的 32 段、3 原因、2000 条观察，只计时五轮纯似然计算，并检查中位耗时不超过 80 ms。
