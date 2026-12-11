# 分布式对比学习训练引擎 · adc-021

Python 3.9+ / NumPy 2.0.2，CPU 实际独立进程。`make check`、`make demo`、`make bench`；先 `python3 -m pip install -r requirements.txt`。合成数据，无现实个人数据，原创实现，MIT。

当前语义是每次成对发生各有一个正配对。不同发生即使两侧实体名称重复也保留各自的位置；只有同一 occurrence、相同内容的重传由登记器去重，冲突拒绝。不是默认的实体级多正样本目标。JSONL 每行包含 occurrence/left_id/right_id 三个非空身份，left/right 为有限浮点向量；两侧维数分别一致。一条发生的左右输入总是一起分派。

双塔为独立两层全连接：第一层仿射及 tanh，第二层线性，输出除以平方和加 1e-12 后的平方根。参数采用 float64。log_scale 为可训练的对数逆温度，支持 [-12,12]；初值1。得分是两侧编码向量内积乘 exp(log_scale)。每个方向的目标是每次发生正确搭档的负对数归一概率，各方向对全部实际发生取平均，再平均两方向。所有发生都参与负样本集合；填充位置不存在。空批不执行更新，空进程仍参与协议。分片是同一批发生的连续片段，可任意不等长。

Adam 无权重衰减，默认 lr=.001，beta1=.9，beta2=.999，epsilon=1e-8，偏差修正按实际更新步计数。所有参数及log_scale、两类矩和步号一起形成新状态；输入旧State不原地改变。浮点归约不承诺逐位相同：公开验证以绝对误差1e-11核对参数/梯度，微扰梯度按1e-6中心差分核对。测试的更小例可收紧误差，但不扩展公开模型定义。

职责及所有权：pairs保存接受的发生及冲突规则；schedule划分逻辑批和真实分片；towers拥有本地编码激活与反向导数；transport管理步/阶段消息与公共超时边界；objective为本进程锚点产生全局键导数；gradients合并导数并取回所属输入行；state维护完整Adam候选并提交；checkpoint持久化完整步的自校验状态。engine连接它们，CLI不是独立能力模块。

worker_traced_peak_bytes 从接收本步原始输入和模型后开始，覆盖编码、交换、目标、导数回传及参数梯度生成的全部Python/NumPy分配，初始输入/模型不计入。返回前停止，缓存释放后才接受下一步；不等同于RSS。父进程工作集须由调用方从 step 调用前开始单独追踪。

每个工作进程编码自己的原始输入；向协调进程发布特征。协调进程向各进程分发完整特征，进程只计算自己的锚点损失，但为全局键产生导数。协调进程合并后将各行导数传回拥有编码激活的进程，该进程再反传到参数。原始输入由入口调度，交换阶段不再传播原始向量。参数导数最终汇合才执行一次更新。进程失败不返回部分更新，回收整组工作进程，下一步重新建立连接。整步检查点支持更换进程数恢复；不支持步内状态迁移。

发生级接口继续保持原语义；新增实体级接口见下方。

基准口径固定单线程数值后端；预热一次，记录五轮，中位数。进程启动不计入热训练计时。tracemalloc包含Python和NumPy追踪的分配，只表示对应进程被追踪的工作集，不是整机RSS；RSS单独报告且macOS单位为字节、Linux为KiB。不得把父进程峰值当作全进程峰值。所有原始轮次保留，不挑最快一次。本机CPU结果不能推称论文GPU成绩。

背景：[DisCo-CLIP](https://arxiv.org/abs/2304.08480)。只参考领域思想，未复制官方代码。项目不要求访问作者审计、技能或历史答案。

## Entity graph mode

`contrastive.entities.EntityTrainer(world=3).step(state, pairs, counts=None,
crash_rank=None, owners=None)` is a separate opt-in API. `Trainer` and the existing
CLI retain occurrence semantics. Use a `with EntityTrainer(...) as trainer:` block
inside a guarded Python entry point (`if __name__ == '__main__':`) for spawn.

Entity mode ignores occurrence labels, sorts side-specific entity IDs, validates
one finite vector per identity, and deduplicates `(left_id, right_id)` edges.
Each anchor averages negative log probabilities equally over its distinct
neighbors; each direction averages over its unique anchors, and the total loss
averages the two directions. Every opposite-side entity is a candidate.

`counts` partitions the supplied records, including duplicates; it may be uneven
or contain zeros. By default an entity belongs to the first shard containing it.
To specify encoding ownership independently of record placement, pass
`owners={'left': {left_id: rank, ...}, 'right': {right_id: rank, ...}}` covering
exactly every entity. Workers execute their own entities' forward and backward
passes once. Global feature derivatives include all anchor and key contributions
before routing to those owners. Score blocks contain at most 32 anchors.

The return is `(new_state, report)`. Reports include `loss`, `directional_losses`
(left-to-right, right-to-left), all `gradients`, `scale_gradient` (with respect to
`log_scale`), actual `worker_pids`, per-rank `encoded_ids`,
`worker_traced_peak_bytes`, `wire_bytes_sent`, and `seconds`. Empty graphs skip
Adam. Conflicting vectors reject before dispatch; failures publish no state and
worker failures close the group, allowing retry. Existing checkpoint functions
also handle entity-trained states.

`entity_reference(state, pairs)` independently computes the dense full graph
objective and update. Run `python3 benchmarks/entities.py` for the public
seed-121, 512/768-entity, 1536-record, hidden-32/embedding-16, three-process
measurement with one warmup and five consecutive updates. It asserts the fixed
25,680,464-byte per-process allocation bound and 1e-11 absolute numerical bound.
Parent tracing begins before entry and ends after the full state/report returns;
worker tracing begins after model/input receive and covers exchange buffers,
output serialization, gradients, and the parent's completed Adam update.
Raw measured results are in `benchmarks/entity_results.json`.
