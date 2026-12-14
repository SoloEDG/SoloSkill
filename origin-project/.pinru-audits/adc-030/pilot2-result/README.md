# 多温度并行MCMC采样诊断 · adc-030

Python3.12，采样引擎使用标准库；精确有限长度频率诊断和对应验证使用NumPy。有限8状态的多峰似然，按不同温度局部移动并交换副本，输出目标温度样本及诊断证据。源码原创MIT许可；不依赖旧emcee的PTSampler。算法背景见[emcee2.2.1 PT文档](https://emcee.readthedocs.io/en/v2.2.1/user/pt/)，当前emcee3.1.6已移除PTSampler，实际API核实记录在项目外。

```sh
make check
make demo
make bench
```

有限模型由同长度prior/base非负权重表定义。先验权重为prior，似然权重为base的四次方；beta为逆温度，只作用似然，beta0保留先验且零似然不会在该端排除状态。默认prior=(1,3,2,1,2,1,2,1)，base=(5,2,1,2,4,2,1,2)，包含两个主要峰。betas严格递减且首项为1，默认(1,.25)，支持末端0。每个温度槽的目标是相应先验与温度化似然的归一化乘积。联合目标是各槽目标的乘积，replica标签不改变目标概率；本项目不含连续空间、Hamiltonian动力学或大规模集群。

局部提议有hold、全局均匀移动和环上左右移动，clockwise可不等于.5，正反概率包含所有生成同一候选的路径；接受使用实际目标及正反提议概率。每个完整step先按槽顺序局部更新，再按step奇偶安排不重叠相邻槽交换，交换之后才采集。两槽时偶步交换、奇步不交换；精确诊断须明确阶段或完整周期。温度属于slot，物理state、未温度化Energy及身份属于replica，交换后一起移动。模型不可变，Cache只缓存无温度log prior/log likelihood并绑定模型身份。

Streams按seed/slot/purpose拥有随机源，replica交换不会带走slot随机流。默认初始化从各槽精确目标独立抽取，亦可提供合法initial状态。相同种子、模型和调用计划可重复；不承诺修改提议、温度梯度或采样时序后路径不变。随机流复现只是测试工具，不能证明联合不变量正确。

Warmup只按槽调整global_mix，betas保持固定，调节有界且在warmup步数到达后冻结。第0..W-1步属于暖机，第W步开始生产；W0立即冻结。生产时使用冻结的mixtures，样本逐项携带绝对step、slot、replica、state、beta及model_id。只记录交换后beta1槽，每生产step一条，拒绝移动也正常记录当前状态，不能仅记录接受事件。Sampler.run会返回从创建起累计的生产摘要，不重置已有样本。

exact.local_matrix及joint按模型和固定mixtures显式计算实际局部与交换的有限矩阵；joint最多1024联合状态，默认两槽64状态。audit输出行误差、目标加权的逐对流差、平稳性误差及passed；passed检查行和与平稳性，逐对流差只表示详细平衡。顺序局部更新再交换通常非可逆，详细平衡失败不等于联合目标不平稳。该诊断口径是当前可运行基线的已有行为，不能仅凭一个布尔值、均值或图形认定整段运行有效；题目可能要求调查其与采样观测不符的情形。Collector.summary给全部记录行的频率；stderr明确不可用，iid_stderr仅为忽略相关性的参考。精确有限周期误差见下面API。

七个真实职责：density拥有不可变目标和能量缓存；streams拥有槽位用途随机流；proposal生成候选并解释正反概率；state拥有不可变Replica和接受状态；exchange搬移完整副本并记录事件；warmup拥有槽位自适应及冻结；collect拥有交换后冷槽样本和统计。engine协调这些契约，exact提供有限转移诊断。只通过返回值与公开方法交接，无跨模块直接写私有状态。当前是本机顺序执行多温度链，不冒称实际多进程/多节点吞吐。

基线没有状态相关交换对选择、随机密度估计、延迟接受、提升方向变量、多副本协同提议、证据积分和严格相关误差校准。不能将不支持的新机制按当前固定核矩阵解释。模型变更需要新Sampler，不支持运行中直接变更密度表；生产期不继续自适应。不包含通用恢复/随机流配置题，以避免仅用身份/缓存/复现换名替代统计不变量目标。

基准固定seed30：warmup100、总10100step、2槽；精确基准固定64联合状态、mixtures(.25,.25)、单个偶阶段。预热1次，计时5次完整初始化/执行/收集或矩阵构造中位；独立tracemalloc测到返回Sampler/矩阵仍持有时的峰值，不含解释器底座。统计和精确矩阵不同语义，不能互相外推预算。扩展需建立同语义独立参照并保留全部样本；随机检查预先给出种子与检验口径，不在看到结果后挑种子或只比较均值。


## 固定核的完整周期频率误差

```python
from pt import Sampler, Proposal
s = Sampler(seed=30, warmup=0, proposal=Proposal(hold=.9))
s.run(1024)
r = s.cycle_frequency(state=0)
print(r)  # 512 observations; frequency, center, variance, stderr, deviation, z
```

每个step先局部更新再交换；第0步使用偶交换，第1步使用奇交换。
观测仅取完整周期的第1、3、...步交换后冷槽；拒绝仍占一个时刻。
若最后只有一个额外偶step，不增加观测数。原始1024行全部保留；
这些行上的全频率与512个周期末频率是不同观测时序，不能混用误差。
无完整周期时available=False且频率、中心与误差均为None。

记两阶段行随机矩阵为P0、P1，周期末核K=P0 P1，联合平稳分布π为各槽目标的乘积。
对于f(x)=1{x冷槽=0}，μ=πf，h=f-μ，γ(k)=sum_x π(x)h(x)(K^k h)(x)。
512次频率均值的精确有限长度方差为
[n γ(0)+2 sum_{k=1}^{n-1}(n-k)γ(k)]/n²。
逐次矩阵向量乘给出γ(k)，不保存n×n时刻协方差表；不要求K可逆。
中心μ来自精确目标，不用观测频率代替；stderr=sqrt(variance)，z=(frequency-μ)/stderr。
这是给定模型与初始化条件下的理论标准误，不是随机拟合的ESS、置信区间或通用连续链估计器。

Sampler API仅接受无暖机、默认独立精确目标初始化且生产核未变化的运行。
显式initial和暖机后分布不保证平稳，因此拒绝这些运行。诊断不消耗随机流，
不改样本、step或冻结状态；前后继续推进的路径与未调用诊断的同种子副本一致。
假设调用者不直接篡改公开的replicas、collector样本或step；低层cycle_frequency要求调用者保证平稳初始化。
有限联合状态上限1024仍适用。

验证与同语义基准：`python -m unittest discover -s tests -v`、
`python -m compileall -q pt tools tests`、`python tools/frequency_check.py`。
后者独立从原始权重与提议路径枚举完整周期核，并以显式每对时刻协方差表汇总核对。
16个预定种子30..45的结果保存在evidence.json，全部原始样本保存在samples/。
16次外观与平均值不是确定性证明；确定性核验是有限矩阵与方差的独立计算。
性能两边使用完全相同矩阵准备、全样本和返回输出；一个预热，5次完整诊断，
另开tracemalloc测Python峰值。参考显式保存每对记录时刻的协方差后再汇总；
矩阵独立枚举用于正确性核验，不把不同矩阵实现混入性能比较。
