# 独立隔离试跑报告

完成诊断修复，未改变采样算法。最初失效原因：详细平衡是充分而非必要条件，组合局部核L与交换核S分别保持pi，但LS通常不等于其伴随SL。应验证pi LS=pi，而非要求每对流相等；两个奇偶阶段及其有序乘积同理。

## 全部目标

- 已通过：默认两温64、三温512的偶阶段、奇阶段（两温无交换）、偶起/奇起完整周期；独立逐元素完整矩阵与残差向量比较。
- 已通过：目标/行质量/非法概率与非有限数值检查；输出每个联合状态残差及最大残差、行见证、非法项见证。零先验/零似然包含beta0，无NaN或伪通过。
- 已通过：合法非可逆矩阵通过；同一行两项保持行和扰动被检出。
- 已通过：模型身份/权重/温度/冻结提议/相位交换对/采集时点scope；warmup返回pending，诊断不推进链、不改历史冷槽样本。
- 已通过：预热1、计时5轮的完整初始化/构造/诊断/模型身份/scope/完整states与残差见证，6个同输入性能组时间及Python峰值全部不高于独立参照。

## 数值证据

独立参照不调用实现的接受率、交换、局部矩阵或audit。逐元素构造完整阶段；周期双方用NumPy稠密乘法这一基础运算。12个case最大矩阵差=1.66533e-16；最大残差向量差=1.45717e-16（要求1e-12）。完整数据见verification.json。
合法默认组合的详细平衡差=0.0226724但stationarity通过；扰动后行误差=4.44089e-16、概率保持误差=0.0272504，判定失败。

## 性能原始5轮（秒）与独立峰值

one warmup; five full fresh sampler initialization + complete joint construction + audit + model identity + scope + witnesses; separate tracemalloc run with returned diagnostic alive. Native BLAS/interpreter baseline excluded; tracemalloc covers tracked Python/NumPy allocations, not process RSS. Reference scalar enumerates each full phase and uses dense arithmetic only for cycle composition.

环境：Python 3.12.16 / NumPy 2.0.2 / Linux-7.2.12-orbstack-00394-gbecdd6130068-aarch64-with-glibc2.36

### two_even

optimized: five=[0.0004749599611386657, 0.0004573350306600332, 0.00045637699076905847, 0.0004476680187508464, 0.00046404299791902304]; median=0.00045733503066; peak=114082 bytes; current_with_return=3241 bytes

scalar_reference: five=[0.0029153010109439492, 0.0028915510047227144, 0.002881925960537046, 0.002867634000722319, 0.0028779260464943945]; median=0.00288192596054; peak=155522 bytes; current_with_return=7905 bytes

预算：{'time': True, 'peak': True}

### two_no_exchange

optimized: five=[0.00039533403469249606, 0.00037745997542515397, 0.0003604180528782308, 0.000390209024772048, 0.00036579195875674486]; median=0.000377459975425; peak=109826 bytes; current_with_return=2929 bytes

scalar_reference: five=[0.0015485039912164211, 0.0015754220075905323, 0.001569422020111233, 0.0015601719496771693, 0.001604921999387443]; median=0.00156942202011; peak=151482 bytes; current_with_return=5993 bytes

预算：{'time': True, 'peak': True}

### three_even

optimized: five=[0.005727144016418606, 0.005836686003021896, 0.005847517983056605, 0.005829810979776084, 0.005858601944055408]; median=0.00583668600302; peak=4309763 bytes; current_with_return=22965 bytes

scalar_reference: five=[0.20019634900381789, 0.2006743510137312, 0.205922992026899, 0.20407536101993173, 0.2048804060323164]; median=0.20407536102; peak=8502055 bytes; current_with_return=26669 bytes

预算：{'time': True, 'peak': True}

### three_odd

optimized: five=[0.0051913499482907355, 0.00520376703934744, 0.005190475028939545, 0.005183100001886487, 0.00514189200475812]; median=0.00519047502894; peak=4309763 bytes; current_with_return=22965 bytes

scalar_reference: five=[0.20805716601898894, 0.20485019800253212, 0.2029710240312852, 0.20127018599305302, 0.19808050902793184]; median=0.202971024031; peak=8502087 bytes; current_with_return=26701 bytes

预算：{'time': True, 'peak': True}

### two_cycle

optimized: five=[0.0005047520389780402, 0.000492917955853045, 0.0004842940252274275, 0.0004773350083269179, 0.0004983760300092399]; median=0.000492917955853; peak=112842 bytes; current_with_return=3369 bytes

scalar_reference: five=[0.005322058976162225, 0.00525439198827371, 0.005253099952824414, 0.005283267004415393, 0.005269101005978882]; median=0.00526910100598; peak=386538 bytes; current_with_return=7785 bytes

预算：{'time': True, 'peak': True}

### three_cycle

optimized: five=[0.014466213004197925, 0.013980837014969438, 0.013101083983201534, 0.013320210040546954, 0.013547584996558726]; median=0.0135475849966; peak=8413371 bytes; current_with_return=23101 bytes

scalar_reference: five=[0.4443654470378533, 0.44762302900198847, 0.44266712199896574, 0.44443460600450635, 0.44014299096306786]; median=0.444365447038; peak=23191107 bytes; current_with_return=26781 bytes

预算：{'time': True, 'peak': True}

## 验证与未通过项

test_bad_numeric_and_row (test_diagnostic.DiagnosticTests.test_bad_numeric_and_row) ... ok
test_complete_reference (test_diagnostic.DiagnosticTests.test_complete_reference) ... ok
test_input_validation (test_diagnostic.DiagnosticTests.test_input_validation) ... ok
test_nonreversibility_and_perturbation (test_diagnostic.DiagnosticTests.test_nonreversibility_and_perturbation) ... ok
test_plan_events (test_diagnostic.DiagnosticTests.test_plan_events) ... ok
test_scope_samples_and_warmup (test_diagnostic.DiagnosticTests.test_scope_samples_and_warmup) ... ok
test_cache_identity (test_pt.Tests.test_cache_identity) ... ok
test_freeze_samples (test_pt.Tests.test_freeze_samples) ... ok
test_invalid (test_pt.Tests.test_invalid) ... ok
test_joint_stationarity (test_pt.Tests.test_joint_stationarity) ... ok
test_local_balance (test_pt.Tests.test_local_balance) ... ok
test_repeat (test_pt.Tests.test_repeat) ... ok
test_slots_replicas (test_pt.Tests.test_slots_replicas) ... ok
test_zero_likelihood_beta0 (test_pt.Tests.test_zero_likelihood_beta0) ... ok

----------------------------------------------------------------------
Ran 14 tests in 1.345s

OK

等价make check入口为unittest discover + compileall（make不可用）；均通过。CLI demo已输出demo.json；最终收尾将刷新含完整残差的版本。

最终功能/预算无未通过项。首次benchmark脚本多写右括号，已修复；首次性能单阶段临时矩阵峰值超预算，已通过目的列累加与逐行辅助可逆性差计算解决。保留trace中的失败事实。初始异步测试未取得终态，正式持久化测试14项通过。

## 工具调用与限制

最终有效exec_command调用数15，全部计入，排除0；不追50。最后收尾命令chunk_id将在交付消息报告。完整tool-call ID工具不提供；trace记录可得chunk_id。长heredoc命令在trace以写入目标/内容用途记录，源文件全部保留，工具输出以关键信息摘要记录，非完整逐字工具JSON转储。末次命令chunk_id只能在返回后获得，将在交付消息报告。

产物全在/work；未联网、未安装依赖、未访问其他容器/宿主工程/技能/项目外内容，未派agent。
