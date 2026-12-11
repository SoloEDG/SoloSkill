# 模块与冻结链路

所有权和接口详见acceptance.json architecture。7个业务模块都在demo实跑路径，不将model、environment、CLI或测试重复计数。采样端独占环境和随机源，学习器独占模型与动量；唯一发布者位于协调进程。所有训练输入和结果不可变，无跨模块私有状态写入；依赖无环。

```mermaid
flowchart LR
 P[策略发布] --> S[采样进程]
 S --> F[不可变轨迹契约]
 F --> Q[有界跨进程交接]
 Q --> R[片段循环重放]
 R --> C[离策略权重]
 C --> T[终止与截断目标]
 T --> L[循环反向与参数更新]
 L --> P
```

上图为运行数据流循环，非源代码依赖环。源码依赖见acceptance.json：fragments只依赖model，correction与targets无模型所有权，learner依赖前述数值契约，handoff依赖sampling并只传Fragment，CLI串联publication和learner。

逐模块端到端日志：logs/demo.log提供采样PID、行为版本、片段身份、更新版本、loss和theta；logs/baseline-check.log提供behavior_logp、on-policy目标退化、固定目标有限差分、片段连续性、不可变提交及真实双进程集成验证。已知截断末观测和极端比值缺陷见logs/probes.log，未把其修复写回基线。

冻结快照23d5a291c01a24747fa51a6740cce704e4e5a4c453c868ad67bfd1b9e6b5efc8。范围为baseline-manifest.json中18个普通文件，不含__pycache__、空目录、根题面及任何项目外审计。冻结后源码逐文件回读未变；根题面单独哈希。baseline.tar为隔离初始工程，解题副本、参照、测试扩展均在审计，不发布进工程。
