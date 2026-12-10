# adc-018 审计索引

根目录为[双边质量匹配学习台](../../adc-018/README.md)，[题面文档](../../adc-018/adc-018_提示词_1210.md)按0-1六条、Feature六条写齐。[验收JSON](acceptance.json)显示真实资格和未完成项，格式完整仅记录于formattedPrompt。

- [容量与题材比较](capacity.md)、[写前逐题查重](dedup.md)、[唯一TXT全量索引及近邻](history-scan.json)、[平台实时核对范围](platform-check.md)。
- [题材库登记原始日志](topic-bank.log)、[冻结基线清单](manifest.json)、[基线归档](baseline.tar.gz)、[题面哈希](prompt-manifest.json)、[格式检查](format.log)。
- [基线测试、基准和Sanitizer](baseline.log)、[独立基线复核](review-baseline-probe.json)。
- [同语义参考原型](reference.py)、[实际测量](reference-measurements.json)、[三持有者真实IPC参照](distributed-reference.json)、[第一轮正常入口与数值缺口](probes.json)、[第二轮因果比较](probes-round2.json)。原型未覆盖的完整链路与适用范围留作待验。
- [独立P5审查](review-p5.md)、[独立P6计数](review-p6.md)及每题p6目录中的meta、prompt、trace保留精确正文绑定和工具返回。报告按最终题面哈希绑定，独立原始ID计数持续写入验收JSON。

工程之外的原型、答案及执行轨迹均留在本审计目录。终端调用只按真实返回ID独立统计，参考测量和审题调用不并入解题次数。

gen-04初版预算基于集中参照，已按真实IPC更正。初版正文保留historical-drafts/gen-04-before-ipc-budget.txt与旧manifest，最终P6使用p6-corrected/gen-04。其余11题使用p6，最终哈希见prompt-manifest。

执行器默认模型配置快照见[executor-provenance.json](executor-provenance.json)，每条实际启动命令、隔离目录与运行标识在对应meta及trace。基线正常CLI续训对照见[baseline-integrated.json](baseline-integrated.json)。

## 最终结果

完整题面为0-1六条、Feature六条，成文候选与合格均为零。P5为1通过、7不通过、4待验，12条P6均已结束且低于50次有效调用。终端探针及预算适用范围以独立记录为准。

| 题目 | 独立P5 | P6有效调用 |
| --- | --- | ---: |
| gen-01 | pending | 7 |
| gen-02 | fail | 11 |
| gen-03 | pending | 7 |
| gen-04 | pending | 10 |
| gen-05 | pending | 10 |
| gen-06 | fail | 7 |
| feature-01 | pass | 11 |
| feature-02 | fail | 16 |
| feature-03 | fail | 10 |
| feature-04 | fail | 8 |
| feature-05 | fail | 9 |
| feature-06 | fail | 5 |

题目TXT保持1202条，本次新增0。项目题材TXT共13个项目、20次事件，adc-018最新revision4为baseline_ready。前后哈希、字节前缀验证及当前状态见acceptance.json和topic-bank.log。[交付闭环核验](delivery-verification.log)已核对快照归档、题量、最终哈希、独立报告和TXT状态。
