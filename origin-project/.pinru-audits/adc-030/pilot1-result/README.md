# 多温度并行MCMC采样诊断 · adc-030

Python3.12，采样引擎仅标准库，完整矩阵诊断使用NumPy（本环境2.0.2）。有限8状态的多峰似然，按不同温度局部移动并交换副本，输出目标温度样本及诊断证据。源码原创MIT许可；不依赖旧emcee的PTSampler。算法背景见[emcee2.2.1 PT文档](https://emcee.readthedocs.io/en/v2.2.1/user/pt/)，当前emcee3.1.6已移除PTSampler，实际API核实记录在项目外。

```sh
make check
make demo
make bench
```

有限模型由同长度prior/base非负权重表定义。先验权重为prior，似然权重为base的四次方；beta为逆温度，只作用似然，beta0保留先验且零似然不会在该端排除状态。默认prior=(1,3,2,1,2,1,2,1)，base=(5,2,1,2,4,2,1,2)，包含两个主要峰。betas严格递减且首项为1，默认(1,.25)，支持末端0。每个温度槽的目标是相应先验与温度化似然的归一化乘积。联合目标是各槽目标的乘积，replica标签不改变目标概率；本项目不含连续空间、Hamiltonian动力学或大规模集群。

局部提议有hold、全局均匀移动和环上左右移动，clockwise可不等于.5，正反概率包含所有生成同一候选的路径；接受使用实际目标及正反提议概率。每个完整step先按槽顺序局部更新，再按step奇偶安排不重叠相邻槽交换，交换之后才采集。两槽时偶步交换、奇步不交换；精确诊断须明确阶段或完整周期。温度属于slot，物理state、未温度化Energy及身份属于replica，交换后一起移动。模型不可变，Cache只缓存无温度log prior/log likelihood并绑定模型身份。

Streams按seed/slot/purpose拥有随机源，replica交换不会带走slot随机流。默认初始化从各槽精确目标独立抽取，亦可提供合法initial状态。相同种子、模型和调用计划可重复；不承诺修改提议、温度梯度或采样时序后路径不变。随机流复现只是测试工具，不能证明联合不变量正确。

Warmup只按槽调整global_mix，betas保持固定，调节有界且在warmup步数到达后冻结。第0..W-1步属于暖机，第W步开始生产；W0立即冻结。生产时使用冻结的mixtures，样本逐项携带绝对step、slot、replica、state、beta及model_id。只记录交换后beta1槽，每生产step一条，拒绝移动也正常记录当前状态，不能仅记录接受事件。Sampler.run会返回从创建起累计的生产摘要，不重置已有样本。

exact.local_matrix及joint按模型和固定mixtures显式计算实际局部与交换的有限矩阵；joint最多1024联合状态，默认两槽64状态。audit输出完整联合目标的pi K-pi残差向量、最大残差及其目的状态见证、行和误差及行见证、非法数值/概率见证。passed要求目标合法、转移非负有限且行和及概率保持误差达标；balance_error仅为可逆性辅助指标，不决定passed。局部更新后交换通常不可逆，但仍保持目标。Collector.summary给概率及stderr，统计使用全部记录行；调用者仍需核验误差定义、时间相关性和适用范围。

七个真实职责：density拥有不可变目标和能量缓存；streams拥有槽位用途随机流；proposal生成候选并解释正反概率；state拥有不可变Replica和接受状态；exchange搬移完整副本并记录事件；warmup拥有槽位自适应及冻结；collect拥有交换后冷槽样本和统计。engine协调这些契约，exact提供有限转移诊断。只通过返回值与公开方法交接，无跨模块直接写私有状态。当前是本机顺序执行多温度链，不冒称实际多进程/多节点吞吐。

基线没有状态相关交换对选择、随机密度估计、延迟接受、提升方向变量、多副本协同提议、证据积分和严格相关误差校准。不能将不支持的新机制按当前固定核矩阵解释。模型变更需要新Sampler，不支持运行中直接变更密度表；生产期不继续自适应。不包含通用恢复/随机流配置题，以避免仅用身份/缓存/复现换名替代统计不变量目标。

基准固定seed30：warmup100、总10100step、2槽；精确基准固定64联合状态、mixtures(.25,.25)、单个偶阶段。预热1次，计时5次完整初始化/执行/收集或矩阵构造中位；独立tracemalloc测到返回Sampler/矩阵仍持有时的峰值，不含解释器底座。统计和精确矩阵不同语义，不能互相外推预算。扩展需建立同语义独立参照并保留全部样本；随机检查预先给出种子与检验口径，不在看到结果后挑种子或只比较均值。

诊断修复的复现入口（无需make）：

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q pt tools tests
python3 -m pt.cli
python3 tools/diagnostic_benchmark.py
```

`joint(..., phase=0)`与`joint(..., phase=1)`分别表示完整偶/奇step，后者在两槽时仍有局部移动但无交换。`kernel(..., phases=(0,1))`与`(1,0)`为各自起始奇偶的有序完整周期，矩阵按行分布右乘；不混合阶段。`diagnose(sampler, phases=None)`默认描述下一step的相位，显式传周期可审计完整周期；只能在warmup冻结后通过。返回scope包括模型指纹及权重表、温度、冻结mixtures、提议参数、阶段与交换对、冻结时点、采集位置、状态数及阈值，states与stationarity_residuals逐项对应。没有将适应期核当作固定核结论。诊断只读且不推进Sampler或改动历史样本。

独立参照`tools/reference_diagnostic.py`逐元素枚举完整阶段矩阵，独立计算MH/交换/目标与标量概率保持；完整周期组合双方均用同一基础稠密矩阵乘法。性能文件`performance.json`保存每种输入预热1次后5轮完整初始化/构造/诊断/身份/scope/见证计时与独立tracemalloc峰值，返回结果仍持有；峰值不含解释器底座或进程RSS。参照与优化均输出完整有序状态和概率残差。
