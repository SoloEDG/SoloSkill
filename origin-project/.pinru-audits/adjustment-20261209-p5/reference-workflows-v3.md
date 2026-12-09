# ADC-011～015 参考工作流与下一版工程边界

以下资料只校准真实领域语义，不代替本地题目的预算、P5 或 P6。五项目继续保持用户指定题材；允许重建工程形态，但不得把已有标准库能力改名成困难题。

| 项目 | 外部参考 | 本地已运行基线 | 仍缺的业务边界 |
| --- | --- | --- | --- |
| ADC-011 | [PyTorch Distributed Checkpoint](https://docs.pytorch.org/docs/main/distributed.checkpoint.html) 的多 rank 保存和加载时重分片；[优化器状态结构](https://docs.pytorch.org/docs/main/generated/torch.optim.Optimizer.state_dict.html) | 标量与 16 参数梯度、多步动量、设备局部贡献、SQLite 接纳 | 真正的参数/优化器分片及不同拓扑下的拥有者、别名和提交协议；标准重分片本身已存在，不得单独作为新题 |
| ADC-012 | [Tokio 长度帧解析器](https://github.com/tokio-rs/tokio/blob/master/tokio-util/src/codec/length_delimited.rs) 对帧头已消耗但载荷未齐的 EOF 区分；[simdjson On-Demand](https://github.com/simdjson/simdjson/blob/master/doc/ondemand_design.md) 的顺序消费限制 | V2 任意切分、快照、消费回执和完整 JSON 记录 | 结构化载荷的增量可见性、消费确认与解析恢复之间的独立所有权；普通 UTF-8 解码或存帧偏移不是困难核心 |
| ADC-013 | [低位宽矩阵内核研究](https://arxiv.org/abs/2407.10960)强调非整除位宽和分组布局；本地标量参考才是任务阈值的测量源 | 3/4/5 bit、完整与流式层消费、并发请求服务 | 真实多版本层、共享解码状态和数值误差来源；两次调用现有层接口不是双层困难题 |
| ADC-014 | [Arm Neon Intrinsics](https://support.arm.com/documentation/den0018/a/NEON-Intrinsics/Using-NEON-intrinsics) 为硬件边界参考 | 守卫页、合法尾 lane、多工作单元归约、窗口参考和批量视图 | 可变数组版本、真实输入输出别名与并发提交；简单标量掩码或完整输入复制若能满足目标就不能出题 |
| ADC-015 | [OpenTelemetry 指标数据模型](https://opentelemetry.io/docs/specs/otel/metrics/data-model/)规定时间口径、计数和桶边界语义；不同尺度直方图可向低分辨率合并 | 请求级来源、事件时间投影、版本上报和两来源时间线 | 多来源真实故障夹具及盲诊断；题面只能显示统计症状与目标，不能指名故障成因 |

下一批题面前，对每个核心目标都须建立本地反例和同语义参考实测。外部文档用于识别已有直接方案，不能把标准功能重复出成新题。
