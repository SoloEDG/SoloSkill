# ADC-009 独立并发复核

范围：native/queue.hpp、test.cpp、runner.cpp、run.py，前端报告解析、显示与已有测试。复核者未参与009重建。未重复作者已有的ASan/TSan与完整压力矩阵。

## 确认并修复的问题

runner用std::stoull读取数字，但没有要求完整消费参数。例如 `runner atomic 10junk 0 3 0` 成功并测了10个任务；`1.5`也会被截断。这使请求负载与实际计时工作量不一致。现参数仅接收完整十进制数字串，随后保留原有边界检查。

新增native/test-cli.py，覆盖四个字段各自的尾缀、分数、正负符号、空白和空串，共24个非法案例，并验证0任务和非二次幂容量合法输入。回归已接入native/run.py的编译后检查。RED/GREEN分别记录于independent-cli-red.log、independent-cli-green.log。修改后以原生产编译选项编译临时独立runner通过，没有覆盖作者当前二进制和JSON基准。

## WorkDeque结论与边界

- owner独占push/pop，thief仅steal；runner中只有主线程调用push/pop。README和头文件明确是调用前置条件，不是运行时强制验证；不能把它解释成多owner安全。
- 所有索引/slot为seq_cst原子；延迟thief读到复用槽位时，其旧top CAS会失败，调用方仅在steal返回true后使用值。没有观察到普通槽位数据竞争。
- 最后一个任务由top CAS裁决owner/thief；空pop恢复bottom，且只有非空条件下索引slot。索引生命周期上限已声明，不支持回绕；本轮未宣称形式验证或无限期安全。
- 固定数组在join前不释放；不需要假称HP/Epoch。独立ABA夹具真实使用两线程和栅栏，其说明没有将它冒充队列内存回收实现。
- 原测试覆盖容量1/2/64、LIFO/FIFO、重复单任务争抢；它不强制每一轮的具体交错，因此压力通过不是完整状态空间证明。

独立针对性探测使用容量3/5/63、1或3个thief，每组合重复2次，每次20000任务和7轮payload，共240000任务。owner持续发布、满队列时消费，确实跨多轮槽位复用。12次exact-once、checksum、最终worker计数均通过。见independent-reuse-probes.json。没有发现需要修改WorkDeque算法的确证问题。

## 测量与JSON真实性

- 线程创建/结果vector reserve在计时开始前；start位于go释放前，结束在join后。测量确实包括队列、payload、记录和共享completion成本，UI/README说明一致。
- 最终逐ID检查和独立payload checksum在计时之后；RSS在这些检查后读取，属于整个进程高水位，报告没有称为队列独占内存。
- 每个sample通过独立进程执行，源码没有固定吞吐或虚构延迟。独立warmup进程只能预热环境/硬件，不能视为同进程cache状态保证；已有说明明确进程独立和不绑核。
- JSON导出只在所有执行成功后写入；失败后可能留旧JSON，README和UI的导出时间说明这一限制。
- UI当前四个视图分别显示吞吐、压力、ABA和环境，不是重复标题的同一假模块。数字均来自原生报告。

此次仅修改数字CLI校验、必要测试及其运行接入；未改题面、旧验收、WorkDeque或既有性能报告。CLI变化不影响合法负载的执行算法，不因本次审查重复大测。该结论不等于P5/P6通过。
