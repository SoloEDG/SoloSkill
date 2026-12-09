# ADC-009 原生重建记录

状态：原生基线可编译、运行、测量；题集仍待重新设计，禁止标为困难题已验收。

## 真实内核

C++20固定容量Chase-Lev，单owner、多thief、原子槽与索引，保守seq_cst；mutex与无同步串行参考使用相同任务和payload。环形槽在所有线程join前不释放。HP/Epoch均未实现，UI不再伪称策略支持。独立双线程A-B-A原子令牌夹具验证旧CAS接受/带代次CAS拒绝，不混入任务集合。

旧TS文本模拟及断链模型被移除。页面直接读取public/native-results.json并分开显示吞吐、36组exact-once矩阵、ABA夹具与编译环境。

## 已运行证据

- tdd-red.log：先写队列边界/单项争抢测试，因缺少真实原生接口编译失败。
- tdd-green.log：实现后相同测试通过；后增加thief FIFO检查，最终check-final.log通过。
- check-final.log：完整原生编译与测试、36组0/1/100000任务×0/1/4/8 thieves×1/2/64容量压力、10配置各5次基准、TypeScript检查、3项报告验证测试、Vite生产构建均退出0。
- asan.log/native-asan.json：ASan+UBSan真实运行，36组quick矩阵（大任务改10000）及10配置各3次基准通过。
- tsan.log/native-tsan.json：ThreadSanitizer相同quick范围通过。不是形式化内存模型证明。两个sanitizer报告在最终新增FIFO断言前生成；队列/runner实现相同，最终普通构建包含FIFO断言。
- native-results.json：最终正常构建实测；snapshot-sha256.json绑定源文件和导出。环境/编译参数在每份JSON内。

计时包含记录任务和共享完成计数，RSS是包含校验数组的进程峰值。结果不是裸队列性能上限。未测NUMA、跨架构、生产任务、数天持续运行；未做浏览器视觉巡检。没有承诺原子路径总能快于mutex。

|路径|thief|payload轮数|中位tasks/s|
|---|---:|---:|---:|
|serial|0|0|272851000|
|serial|0|64|19953600|
|mutex|1|0|24407900|
|mutex|1|64|8809760|
|atomic|1|0|19907900|
|atomic|1|64|11417300|
|mutex|4|0|9370350|
|mutex|4|64|4715910|
|atomic|4|0|8334900|
|atomic|4|64|7657480|

## 候选容量

candidate-goals.json提供10+5个研究槽位和真实入口拒绝证据（probe-*.log），不是15道成品。3项已明确淘汰，其余没有新负载参考预算及最简单方案反证，可信困难已通过数量为0；P5/P6全部pending，P6实测调用数0。普通互斥/计时器/RAII等方案可能完整满足目标，必须先运行参考后才能保留。未实装这些未来核心能力。

已读取复核报告和指定技能三文件。根据全库结构化副本检索与并发相关历史，主动排除旧1173-1187中的重放、生命周期展示、保护集合、策略对比等核心，发现NUMA绑定已有1114而未将其作为新题。此局部比对不替代主控全1202条语义去重；F5与G2重叠风险已标注。未改旧根题面、TXT或共享acceptance。
