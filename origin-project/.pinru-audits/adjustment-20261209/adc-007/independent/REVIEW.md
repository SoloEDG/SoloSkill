# ADC-007 独立内核复核

未参与007初始内核编写。复核训练、独立参考、计量脚本、TS调度与页面来源说明；未修改候选/旧题面/共享验收。

## 梯度、参考和分批

所有微批次共享原参数，残差梯度及损失均用全批实际N归一，最后一次更新，因此不整除尾批不会放大。独立reference_step按样本前向后按参数列归约，使用fsum；不调用train_step。原测试有每参数中心有限差分与20次训练轨迹。新增完全可手算fixture：tanh(0)=0且导数1，两个样本x=3/5、参数[0,0,2,1]，梯度应为[16,4,0,2]，lr=.25更新为[-4,-1,2,.5]；MB1/2/5均严格相等。

partition-matrix.json新增48组输入/隐藏维度、样本数与微批大小对照，输出/梯度/参数与独立参考误差均<1e-12，分组ID完整且不重不漏。没有把该结果泛化为分布式训练正确性；实现仍是单进程串行CPU实验。

## 确证问题与修复

- 有限输入不保证有限运算结果：b2=1e308可导致loss=inf、梯度含nan、参数含inf，原实现会直接返回。boundary-before.log保留反例。新增测试先失败，后在训练及参考返回处统一检查数值有限性并明确拒绝非有限结果；基准误差也显式检查finite，并用allow_nan=False禁止非法JSON数值。
- 直接构造inputs=0的参数字典绕过initialize校验，train_step会接受。validate现验证正整数维度。
- TS接受有限computeMs=MAX_VALUE但两微批结束时间溢出Infinity，idle/tail为NaN；或极小耗时导致吞吐Infinity。现在拒绝不可表示的结束时间和派生指标。不是将Infinity替换为编造的有限数字。

## 时间与内存口径

原生perf_counter_ns重复计时、tracemalloc另轮测量，避免内存跟踪扰动墙钟。tracemalloc仅覆盖单调用中新分配Python对象（含返回结果和分组），不等于解释器/进程RSS/显存/仅激活峰值；README与UI已有明确说明。本次有限性扫描也计入重新生成的实测。

TS仍是forward-only给定耗时模拟。共享设备按微批次提交顺序串行，可能有可用时间空洞，不承诺最优或work-conserving调度，因此未擅自改算法。新增100组混合设备属性探测，依赖、设备不重叠及最终阶段tail=0通过。阶段idle不是设备idle，激活值仍为假设估算而非实测。

## 验证

- tdd-native-red.log、tdd-ts-red.log：新增边界回归先失败。
- check-final.log：6项原生测试、重生成基准、TS检查、4项TS测试、生产构建全部通过。
- training-benchmark-final.json：新实测及源码哈希；modified-sha256.json绑定修改文件。
- partition-matrix.json、schedule-properties.log：48组数值分批与100组调度属性探测。

未进行浏览器视觉检查，未运行分布式/多设备训练，未声称P5/P6通过。最终全项目冻结由主控执行。
