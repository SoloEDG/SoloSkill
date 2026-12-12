# 原生张量视图与重计算自动微分 · adc-027

C++17、CPU double；有限算子集，无第三方原生运行依赖。不是PyTorch接口兼容实现。参考[PyTorch2.15 Autograd mechanics](https://docs.pytorch.org/docs/2.15/notes/autograd.html)，原创代码，MIT许可。

```sh
make check
make bench
make sanitize
# 独立数值核对（先保证build/demo是当前可执行文件）
python3 -m pip install autograd==1.8.0
python3 tools/reference.py
```

Storage独占double向量，Tensor持有共享owner、offset/length/stride；图ID表示逻辑值，不等于storage身份。一维slice支持正步长和零步长读视图，长度可空；共享视图反向汇合到父逻辑位置，零步长读重复贡献相加。重叠零步长写拒绝；assign是无梯度记录的外部写，递增共享storage版本，不提供可微原地算子。没有负步长、广播、矩阵乘、随机算子、设备迁移或二阶反向。

Graph支持leaf/view/add/mul/tanh/sum，同形状逐元素算子，scalar root及double种子。记录只指向先前节点，无图环；共享子图和重复输入按边贡献汇合。backward默认retain=true，每次局部梯度从零开始，成功后累积叶子grad；zero_grad只清公开叶子梯度。retain=false释放非叶子图持有的Tensor并把整个Graph标为consumed，之后拒绝再次反向；这也限制同Graph的其他独立根，是待扩展边界。外部Tensor仍持有storage时释放图不会使其悬空。

保存版本以弱storage身份和forward时version记录，相关子图反向前统一校验，外部写导致版本不符时，在改变公开grad前拒绝。基线采用保守的所有节点输入及输出检查，不宣称实现PyTorch全部合法原地更新语义；当前get会检查节点自身保存版本，外部assign后连读取叶子或建立新分支也可能拒绝，这是实际保留的待修缺口。版本记录不复制数据；无法从已修改数据中重建旧前向。

Graph(size_t budget=SIZE_MAX, bool direct=false)在线记录实际调用，申请前按owner去重检查预算，按旧节点优先逐出缓存，支持所有现有算子和视图重建；没有预先扫描整图。drop_activation可释放任意非叶子，drop_all可释放全部非叶子缓存。预算限制引擎持有的非叶子double有效载荷，叶子、外部显式持有owner单列；每次公开事务入口以shared_ptr引用数量识别外部owner，内部重建使用独立入口避免误分类。外部owner从不覆盖。预算拒绝不发布节点，但可逐出先前缓存。仍维护弱owner保存版本，反向先统一校验，成功后提交公开梯度。单线程，不支持与外部并发读写。

direct=true是直接参照：所有非叶子不缓存，每次需要值从叶子完整递归重建。Gradient是带分配计量器的double vector，grad返回其只读引用；迭代器与原有向量用法兼容。GradientMemory报告所有局部、公开、事务提交副本的double容量峰值。

七个实际职责：Storage分配/版本/析构计量；Tensor范围与别名视图；forward有限原生算子；Graph动态记录和节点依赖；backward相关子图调度和局部反向；accumulate共享叶子及重复边汇合；Stamp与get/drop激活保存、版本校验和重建。它们通过公开值/依赖交接，无共享可变模型或隐式线程。Storage的实际分配回收是生命周期证据，不另将统计包装计一个模块。源码目前单线程，不能宣称并行或线程安全。

基准输入65536个sin(i*.1)*.2，32层tanh及sum，分别全保存和丢弃tanh自身激活；预热1次，5次完整建图、反向、求梯度checksum及Graph销毁，取中位，输出不在计时段内。-O3 -DNDEBUG -std=c++17，禁fast-math。Storage::live/peak覆盖实际底层double向量大小，不含vector容量冗余、输入副本、局部梯度vector、图元数据、堆分配器及RSS；共享owner只计一次，峰值从重置时当前live开始。这个指标不能被称为总内存预算；各题如要求总峰值须另计梯度、临时数组和RSS。不同语义扩展必须另建同语义参照，不能继承这组数字。

梯度对照采用独立Autograd的平滑损失sum(tanh(x[::2])²)，并在非原地、无不可微点的固定输入上做中心差分。原地写版本错误应按契约拒绝，不把错误forward状态拿去做差分。double参考容差见题目，不承诺跨平台逐位相同。

在线验证：make check 包括6项原生及5项在线场景。make bench 对65536元素32层tanh链及末端共享 mul(a,a)/add(a,m) 分支，先测直接全重建和全保存激活峰值，再以两者作为预算，各预热一次、计时五轮。JSONL逐项输出，完整梯度写入/work/{chain,branch}_{0,1,2}_gradient.txt。mode0直接参照，mode1低预算，mode2全保存预算。计时含构图至Graph析构与校验和，数值交叉核验和文件输出在计时外。

内存边界：激活/叶子/梯度的指标为底层double容量；不包含分配器头部、RSS页粒度。metadata_capacity_bytes包含长期节点、依赖、版本戳、弱owner注册表、公开梯度容器容量，但不包含反向遍历临时索引、shared_ptr控制块、unordered_map桶与分配器开销，不能称为完整元数据峰值。RSS为同一进程累计高水位，不能与各类峰值相加；外部结果梯度副本及参照向量也在RSS里。完整结果与未通过项见report.md。
