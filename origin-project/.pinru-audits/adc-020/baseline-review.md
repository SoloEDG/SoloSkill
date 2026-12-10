# adc-020 独立工程基线审查

审查日期：2026-12-10。对象：`/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-020`。审查者未参与出题；仅审查工程，不代表任何题目 P5/P6 通过。审查未修改工程源码；执行 Python 产生的 __pycache__ 不属于交付源码。复核绑定 `baseline-review-manifest.json` 中17个源文件 SHA256；后续修正须重新冻结。

## 最终结论（修正后独立复验）

工程基线通过本轮独立审查：真实可运行的8个能力模块成立，无包装层凑数；初审F1/F2均已由主进程修正，复核者重读源码并独立复现实验证明关闭。最终源码绑定 `baseline-review-final-manifest.json`（初审manifest保留作历史证据）。此判定仅为工程基线，不代表逐题P5/P6通过。

复验实际执行 `make check`（13测试通过，无原句柄warning）、`make demo`（真实2进程端到端）、`make bench`，全部退出0，日志为 `reviewer-final-{check,demo,bench}.log`。独立脚本修正版执行退出0，`independent-probe-final.log` 保留结果：Decimal参考误差不变、100随机分块通过、恢复续训一致；save/load/predict/train四入口均拒绝模型/网格维度错误，load专门使用重新计算正确checksum的语义非法payload验证；State/Grid原始列表突变后指纹及嵌套值保持不变。

并行舍入仍存在自然末位差异，README已明确容差契约，新增200观察workers1/3容差测试通过；不将当前特殊样例逐位相等扩大为一般保证。

以下保留初审过程、测量与原始缺陷证据，F1/F2状态现为已修复。

## 实际运行

环境：Python 3.9.6、macOS 26.5.2 arm64；标准库，无额外依赖。命令均在工程根目录运行。

| 检查 | 实际命令及结果 | 留存 |
|---|---|---|
| 编译、单元和集成 | `make check`，退出0，10测试通过 | baseline-check.log |
| 全链路及多进程 | `make demo`，退出0，workers=2，3轮loss 2.5220680744 → 2.5179315345；checkpoint保存恢复成功；联合概率和1 | baseline-demo.log |
| 性能基线 | `make bench`，退出0，2000对象×32段×3原因；预热1次、测5次；中位0.047220916秒；tracemalloc峰值7710784 bytes；概率和1 | baseline-bench.log |
| 独立参照及边界 | `python3 ../.pinru-audits/adc-020/independent_probe.py`，退出0 | independent-probe.log |

基准仅是当前固定负载测量，不支持外推未来题目指标。`make check` 有测试文件未关闭句柄 ResourceWarning，未影响通过；建议用 with open 修整测试。

## 至少6模块实质职责和所有权

| 模块 | 实质能力、输入输出与实际调用 | 验证依据 |
|---|---|---|
| observations | 验证身份/时间/原因/权重；Cohort copy-on-write批次发布、修订冲突回滚；快照为Observation元组 | demo入口；test_cohort_atomic_conflict、test_reject_invalid |
| stream | 持有未完成字节；UTF-8完整行解码、记录大小限制及终止失败状态；完整记录交给Cohort | demo分块读取；全字节单切分测试；独立100组随机切分 |
| timeline | 正时间网格；延迟入组至退出的分段暴露；左段归属事件编译 | demo训练/预测/诊断共同调用；独立Decimal参考含恰落边界事件 |
| objective | 加权负对数似然、完整梯度、样本质量及身份贡献，不持有可变模型 | demo与bench；解析测试、有限差分；60位Decimal参考 |
| training | 真实ProcessPoolExecutor分片计算、父进程质量归一化、动量及单步更新、状态指纹 | demo workers=2；测试workers=4；独立workers=1/3及续训 |
| prediction | 竞争原因共享生存量、条件起点至终点积分联合累计发生概率 | demo；独立5种起止区间Decimal参考及概率守恒 |
| diagnostics | 基于编译暴露计算加权风险暴露/事件量及分段原因MLE；不是格式包装 | demo实际输出；test_diagnostics解析核对 |
| checkpoint | 完整参数/动量/步号/网格序列化，checksum、version、同目录临时文件fsync及replace恢复 | demo；篡改拒绝测试；独立保存恢复后下一步完全一致 |

依赖与数据交接：CLI → stream → observations；CLI → timeline；training → timeline、objective（worker只返回Contribution）；prediction → timeline；diagnostics → timeline；checkpoint → State/Grid。未发现跨模块直接修改私有成员、依赖环、共享全局可变模型。CLI、测试、README、benchmark不另计能力模块。上述每个模块都由 baseline-demo.log 对应的同一真实端到端链路覆盖。

## 独立数值和边界结果

独立脚本以固定种子20261210生成200个加权、延迟入组、已知原因/右删失观察，4段×3原因，含恰落段尾的事件。参考用60位Decimal，直接以区间谓词计算事件归属，不调用工程的compile或duration计算参考值。

- 负对数似然绝对误差：0。
- 梯度最大绝对误差：2.842170943040401e-14。
- 5种起止区间的生存/各原因概率最大误差：1.1102230246251565e-16；总概率守恒误差小于1e-14。
- 20行、多原因NDJSON的100种随机小块分割全部输出20个观察；原测试还覆盖中文UTF-8逐切分及无尾换行截断。
- 保存恢复模型后再训练一步，与未保存恢复路径逐位一致。
- 1/3 workers：loss相等、log_rates相等，但velocity有末位差异，因此整体State不逐位相等。加权浮点分组归约存在自然舍入；现无文档硬性宣称逐位相等，不将此认定为阻断错误，建议明确容差。

## 需要修正的发现

### F1 已修复（初审严重度中）：不可变State/Grid接受可变列表，所有权契约可绕过

位置：`survival/training.py:10`、`survival/timeline.py:7`。

最小复现：`lr=[[-2.]]; s=State(lr, [[0.]]); before=s.fingerprint; lr[0][0]=2.`，State接受构造，之后log_rates变2、fingerprint改变。`ends=[1.]; g=Grid(ends); ends[0]=-1.`则已通过验证的Grid变成负端点。frozen dataclass只阻止字段赋值，不保证嵌套列表不可变；类型标注不执行运行时约束。README明确宣称不可变模型/状态与无共享可变模型。

必要修正：在构造时复制并归一化为tuple-of-tuples及tuple，或一致拒绝非tuple输入；覆盖外部原始列表突变不会改变State/Grid的测试。嵌套tuple内的list也必须处理。

### F2 已修复（初审严重度中）：检查点缺少模型/网格维度一致性校验，预测静默忽略多余模型段

位置：`survival/checkpoint.py:5`及`:23`；`survival/prediction.py`按duration遍历而未检查State段数。

最小复现：`bad=State(((-2.,),(-1.,)),((0.,),(0.,)))`，与`Grid((1.,))`一起save后load均成功。predict返回survival=0.8734230184931167、incidence=[0.12657698150688337]，第二段参数被静默丢弃。模型与时间语义不一致却通过所谓完整训练状态和时间口径的校验恢复。

必要修正：save和load检查State段数等于Grid段数；prediction也需入口校验，防止直接调用绕过checkpoint。训练已有evaluate暴露长度检查但错误暴露较晚；建议在训练入口同样统一检查。使用load测试时应包括“校验和正确但语义维度错误”的payload，避免只测单纯checksum损坏。

## 范围与后续

未修改基线。未检验候选题目标、预算来源、最简单正确方案、H1/H2/H3及完整P6解题轨迹。先导研究（区间发生未知原因、共享Gamma组风险/延迟选择校正）均不在当前已实现能力里；本报告不代替其专属缺口和独立题目验收。模块数通过不代表题目容量或困难度通过。
