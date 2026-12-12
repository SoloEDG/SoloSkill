# 原生职责与证据

Storage拥有底层向量、版本、分配/析构；Tensor控制offset/stride和别名写范围；kernels执行有限double原生算子；Graph记录有向依赖及值；backward遍历相关祖先并逆序消费梯度；LeafGradients拥有公开梯度并用候选状态交换保证提交失败不部分可见；Stamp与Graph.get/drop维护保存值版本及重建。合计7真实能力边界，memory计数不是额外凑数模块。

Graph依赖kernels、Tensor、Stamp和LeafGradients，backward调用Graph读取并通过叶子汇合所有者提交；Tensor依赖Storage。没有回指父节点的存储所有权环，节点只引用更早ID，销毁后Storage::live回到基线。源码编译及6测试见final-check-bench.log、linux-baseline.log，版本/外部写与独立根探针见probes.log。端到端demo经过视图→tanh→重复乘法→sum→调度→共享汇合，测试另执行drop激活/重复反向/版本拒绝。

各题从同一baseline.tar独立开始，未把pilot答案写入工程。最终根题面单独哈希；源码后续逐文件比较不得变化。基线的保守版本检查和全Graph消费是公开真实缺口，当前只是可运行研究基线，不声称12题资格容量通过。
