# 架构、依赖与验证

真实能力模块8个。engine只负责调度，不计为第9个；CLI、数据fixture、测试和报告不计模块。

|模块|公开边界|所有权|正确性传播|验证|
|--|--|--|--|--|
|pairs|Registry.add/read_jsonl|发生数据和身份|重复/冲突改变接纳集合|test_registry_identity/test_shared_entity_is_not_retransmission|
|schedule|batches/shard|当前逻辑批及各进程行域|尾批与空分片改变后续全局N与行所有权|test_shards_and_tail/test_reference_multi_step|
|towers|encode/pullback|本地原始向量及激活|返回特征后仍须保留激活直到归回梯度|test_tower_finite_difference/test_reference_multi_step|
|transport|Session.send/receive|步及阶段信封、超时、进程连接|失联必须使本次整步无发布且释放其他进程|test_failed_worker_does_not_publish|
|objective|anchor_loss|锚点所属损失及全局键导数|一个远端锚点给本地编码器带来键梯度|test_objective_finite_difference/test_remote_key_gradients|
|gradients|collect/owned/parameter_sum|贡献完整性和行/参数归属|跨片求和后交回实际编码进程，不按局部loss截断|test_gradient_ownership_validation/test_reference_multi_step|
|state|State/commit|参数、log_scale、Adam两类矩及步号|只有所有参数导数完整有限才产生新状态|test_atomic_optimizer/test_reference_multi_step|
|checkpoint|save/load|完整步持久化及完整性摘要|与旧rank数无绑定，恢复后模型与矩保持同一步|test_checkpoint_new_topology/test_checkpoint_corruption|

调用链：pairs → schedule → towers → transport → objective → gradients → towers.pullback → state.commit → checkpoint。transport与gradients没有反向导入业务模块，engine单向编排。无共享可变跨进程模型；父进程持有输入State，worker仅接收序列化模型快照。状态发布通过新State返回值。

全部模块的端到端证据：logs/check.log、logs/frozen-check-linux.log、logs/demo.json、logs/benchmark.json、logs/gap-probes-linux.json。数值单测用独立中心微扰验证目标及双塔导数，整步分片验证用全批参考；后者共享计算核所以不独立证明目标公式正确，须结合微扰证据。

冻结清单见manifest.json。题面草稿只在pilots/，源工程不含答案。代表试跑隔离清单见logs/*-isolation.json；只挂载只读认证文件，无工作区/技能/审计/其他解题目录。原先仅复制CLI漏了code-mode-host，三个attempt0均未能读取任务、无源码修改，属于环境失败，不计完整试跑、不混入后续调用数。新环境补齐执行宿主后重新从同一冻结基线发起。
