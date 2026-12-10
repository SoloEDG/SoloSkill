# adc-018 双边质量匹配学习台

用户指定 0-1 6 条、Feature 6 条，四方向。选用 Python 标准库与 C++20，Mac16,10 ARM64 16 GiB 实测工具链可用。

核心用途是以两组嵌入、边际质量及成本做连续概率质量匹配，产生双边守恒耦合、正则目标和学习更新。adc-010 按 Token 选择专家并溢出回填，不产生双边连续质量矩阵；adc-017 是有顺序符号目标的潜在时间路径，不求两组边际耦合；adc-016 是迟到特征和反馈的时点关联。本轮没有时间路径、推测解码、梯度压缩残余迁移或普通检查点规划。其他 006–015 的布局、调度、GEMM、掩码、通道、位权重和延迟桶均不能替代本工作流。全库 16 事件/12 项目逐项核对另有独立预审。

来源为 POT 用户指南 https://pythonot.github.io/user_guide.html 及 GeomLoss API https://www.kernel-operations.io/geomloss/api/pytorch-api.html ，2026-12-10 读取。前者指出成本矩阵、质量矩阵的二次内存及小批目标不同，后者描述质量平衡和可微损失。采用自行实现的微型数值工程，不复制其源码。

平台正反样本 26 条完整原文已读。只迁移可观察错误、正确结果和可测边界的组织方式。#54659、#53412、#53414 的撤销/分支/整理不重提，#54654 异步旧贡献不重提。#54658 全局梯度限制和 #54655 残余迁移不重提。

平台当前 UI 再核 816 条总记录，724 通过、81 废弃、11 待返修，与 adc-017 的同账号全量列表数量相同，7 条已转通过。传输关键词 9 条，匹配关键词 15 条，最近的多段飞机身份分配是离散时序航程/安全距离目标，和概率质量耦合训练实质不同。旧全列表/筛出正文作为带时间快照参与比对，不宣称本轮重抓全平台详情。

研究槽位依照实际数值链路设置，逐题预算、终端探针、P5/P6 保持待验，达到困难资格后再登记题目库。

## 冻结后的逐题支撑与证据范围

- gen-01，0-1代码生成。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为fce38c8b99a785fcf5e7fb34a538249ff9948efeb65aa8614ea72bd13287d33d。
- gen-02，0-1代码生成。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为509df806d84df7d4432556740de2764c9daf315c7e86f203e967e75f4b2ea5cd。
- gen-03，0-1代码生成。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为a57533fa3be23d5dd7ae38f2939546262aedf7ecd1a6d4bcc6436938677b5ac8。
- gen-04，0-1代码生成。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为d3cdf2efc40480d4a94cd654fba0cfa39bac2e49cc9c6201e9f9e7877c8ecefa。
- gen-05，0-1代码生成。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为d2a84fc504866913b892219d79e8eb4f8c05f89a60e113202c398b3bfbd1b52d。
- gen-06，0-1代码生成。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为ae943ed5910ed2fa1f69af4fe346fb38319942d46da1f63f9fe35d415cd1118c。
- feature-01，Feature迭代。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为d7f8e74f56ccb7eaa81989cff87797ec983144a2ab0d139040449b5741e801d6。
- feature-02，Feature迭代。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为e3c65a09a925f8836c38b9c3982dd64aba0a6c85b3aab69599ca626e88f1c3f3。
- feature-03，Feature迭代。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为519d4a6809cc43e97ba58fb08efb2f12d3ebede524ca281a5773b7f47c2e803c。
- feature-04，Feature迭代。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为460df743fc5b3888d182c825f5669f6634be24584db6258eb823aa08db9615f6。
- feature-05，Feature迭代。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为bf34b52943fa02fe4e58bc8a07ff5bf858cb156072ad3fc00e7034f13136db85。
- feature-06，Feature迭代。正常基线输出与实际拒收见probes.json，原型三轮实测见reference-measurements.json，后续判断见probes-round2.json。当前预算仅覆盖题面指定阶段，完整资格以review-p5.json为准。正文SHA-256为430b9d1473d9723df62cfb6df404ac6eef08851a3542bba5ab24b026ce7a8f43。

冻结快照为e3b8ac5ca8abceeee70850af9cebe3f013edda183b003ec8193156fdfd3f3bb1。基线通过9项单测及6项原生Sanitizer检查，早期5项的登记原因属于写入时计数，最终日志为6项。首次创建空目录发生在预留失败之后，未写源码，已清除并在reserved成功后重新创建。原始失败和纠正写入均保留topic-bank.log与日志。

gen-04预算后续更正为7.09ms，证据distributed-reference.json，最终正文hash以prompt-manifest为准。更正前版本和旧实跑仅作历史，不继承为最终通过。
