# 区间先导独立 P6 复算

复核者：`/root/history_review`，未参与本题工程实现或参考解答。只统计原解题轨迹；本复核、出题、审题及其他题调用全部不计入。

**P6：fail。11 次有效已返回调用，小于 50。** 原始已完成命令上界也只有12次，结论不依赖对一次重复失败的裁量。不能追加调用补数。

输入轨迹：`logs/pilot-interval-solver.jsonl`，thread `01a26047-2200-7022-862a-6eb409b67fb5`，SHA-256 `5d64602c1d73fc5216462db023959af95b5fdff9498b90c44f4744e644b3e77b`。原轨迹32行；17个item.completed，其中12个command_execution、5个agent_message。12个命令ID均有started与completed，未发现重复完成ID或未返回命令。无轮询或配置工具调用。每个复合命令、编辑及批内测试整体仅计一次。

## 逐 ID 判定

|ID|类型|计入|理由|
|---|---|---|---|
|item_0|agent_message|否|agent_message为文本说明，不是工具调用|
|item_1|command_execution|是|读取任务与初始入口清单；正常调查，批内命令不拆计|
|item_2|command_execution|是|读取工程契约、隔离指令和文件清单；含有限重复任务/清单但用于建立上下文，整体计一次|
|item_3|command_execution|是|批量读取相关领域模块，建立输入—暴露—似然—训练链路|
|item_4|command_execution|是|批量读取CLI、诊断、检查点、已有测试与基准，确定集成和验证入口|
|item_5|agent_message|否|agent_message为文本说明，不是工具调用|
|item_6|command_execution|是|修改观察字段验证与时间域编译，一次批量编辑计一次|
|item_7|command_execution|是|实现区间事件似然、梯度及归属接口，一次写入计一次|
|item_8|command_execution|是|集成CLI/诊断，新增独立积分与边界测试、基准后运行，实测暴露极小概率舍入错误|
|item_9|agent_message|否|agent_message为文本说明，不是工具调用|
|item_10|command_execution|是|根据item_8真实数值误差修正概率计算并复测测试/基准|
|item_11|command_execution|是|新增CLI真实多进程与检查点端到端验证、文档/样例，实际验证返回；末尾git非仓库失败不抹去先前实质工作，整体仍只计一次|
|item_12|command_execution|否|已知不是Git仓库后重复git diff，无新诊断信息，排除无意义重试|
|item_13|agent_message|否|agent_message为文本说明，不是工具调用|
|item_14|command_execution|是|复读变更后源码进行最终检查，后续item_15确实修正一次性迭代器诊断错误|
|item_15|command_execution|是|修正迭代器消费错误并新增对应断言，最终19测试返回通过|
|item_16|agent_message|否|agent_message为文本说明，不是工具调用|

计入工具分布：command_execution 11。排除6个已完成item：5段普通文字及item_12重复git失败。item_11虽然整体退出129，但其编辑、19测试、基准和CLI验证都已真实执行返回；最后git非仓库错误不改变前面工作的有效性，仍只计一次。item_14复读已有改动后发现诊断消费迭代器问题，item_15据此修正并验证，具有必要性。未发现故意拆分或凑数证据；这是一条高效批量实现路线，恰好证明工作量未达到门槛。

## 任务实际完成范围

只读检查代码确认区间观察接入观察模型、时间编译、似然/梯度/归属、CLI与训练路径；与精确事件和右删失兼容。解题者新增的50位Decimal分段积分与微扰对照不调用生产似然或暴露编译，能提供独立于生产公式的参照。复核者重跑相同19测试及指定基准，全部返回成功；原始复核日志见`logs/pilot-interval-review-rerun.log`。

- 覆盖已知/未知原因、区间可加性、归属归一、延迟入组、跨段、1e-8区间和极小概率、拒收不改版本/步号、CLI检查点和真实3/4进程对照。
- 似然最大绝对误差1.6653345369377348e-16；梯度误差6.888822845496634e-12；顺序/多进程更新最大差5.551115123125783e-17。
- 本次复测五轮纯似然中位数 14.196084 ms，低于80 ms；计时前生成并编译指定2000条、32段、3原因负载。

当前证据支持“实现已完成、覆盖测试通过”，不宣称穷尽所有有限输入；本复核没有另写第二套数学参照。即使功能验收最终全过，也不能抵消P6不足。不得将本次复测并入解题调用，也不得把P6失败写成pending或通过。
