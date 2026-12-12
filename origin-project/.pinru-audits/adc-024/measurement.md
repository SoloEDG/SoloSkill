# 测量记录及局限

基线预注册口径：固定fixture，100独立stream；输入预生成不计，完整feed/解码/物化所有返回值，预热1，5轮取中位；独立tracemalloc测到结果仍存活。MacOS arm64 Python3.9.6基线5轮约24.560、24.538、24.952、24.619、24.541毫秒，中位24.560毫秒，Python峰563496B。PyArrow21同语义100stream/200batch参照中位2.875毫秒，Python峰380183B；Arrow池峰0（此输入buffer包裹/复制行为不一定由池统计），不能当总内存0或RSS。这两个scope不用于证明所有扩展预算。

先导1：Linux Python3.12、独立副本，12测试通过但完整题失败；原先预算B只含数组body：nested368B/replacement96B/delta88B，metadata本身可更大。1x均确定错误；2x nested和replacement暂停，delta确定错误。中位0.027975249s/100nestedstream，payload792B、Python661401B、RSS16572416B、无原生解压。不能以单个成功输入证明预算。最终题面改为包含metadata的同语义直接参照生命周期峰值，未重跑，不继承旧试跑通过。

先导2：Linux独立副本，真实2048delta流和嵌套字段，10功能测试通过；solver报告完整复制参照中位1.162732265s、候选0.112321765s；Python峰7917947B/1846496B；采样payload740893B/23078B。初版观测器在baseline逐值循环采样导致负载失真，旧进程与后续计时并发，均保留原始记录和修订原因。旧基准进程已由父agent在测量后明确终止；没有重跑干净五轮，因此时序、严格全生命周期payload和RSS仍pending，不能把采样低值或上述比值作为达标。参照与候选含不同物理representation，最终每个预算仍需核验计量一致性。

P6：pilot1 solver报告10返回，pilot2最终18返回其中17有效/1日志专用；有少数chunk ID，但不是完整原始tool-call ID日志，且完整目标/预算未通过。正式effectiveCalls=null，不能算已完成P6；父agent出题、建项目、审题、容器配置与轮询均不计。其他10题没有独立解题，记录not_executed。

最终题面的全部资源目标、预算可信来源和最终完整实跑仍待验。任一基线/题面语义变化后应重跑受影响证据；本次仅修订题面歧义，没有修改冻结源码或用旧结果宣称新题已过。
