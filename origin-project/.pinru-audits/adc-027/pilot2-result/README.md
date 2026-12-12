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

已有重计算入口是drop_activation，只支持tanh节点，取消该节点自身的值持有；后续get/backward可从其输入递归重建。其他视图或外部Tensor仍持有同storage时并不会实际释放。基线没有自动内存预算规划、跨算子重计算区域、复用重算缓存、原地写隔离快照或任意图导入导出。丢弃激活后仍要维持相关来源版本语义，不允许用被修改输入生成另一个forward的导数。

七个实际职责：Storage分配/版本/析构计量；Tensor范围与别名视图；forward有限原生算子；Graph动态记录和节点依赖；backward相关子图调度和局部反向；accumulate共享叶子及重复边汇合；Stamp与get/drop激活保存、版本校验和重建。它们通过公开值/依赖交接，无共享可变模型或隐式线程。Storage的实际分配回收是生命周期证据，不另将统计包装计一个模块。源码目前单线程，不能宣称并行或线程安全。

基准输入65536个sin(i*.1)*.2，32层tanh及sum，分别全保存和丢弃tanh自身激活；预热1次，5次完整建图、反向、求梯度checksum及Graph销毁，取中位，输出不在计时段内。-O3 -DNDEBUG -std=c++17，禁fast-math。Storage::live/peak覆盖实际底层double向量大小，不含vector容量冗余、输入副本、局部梯度vector、图元数据、堆分配器及RSS；共享owner只计一次，峰值从重置时当前live开始。这个指标不能被称为总内存预算；各题如要求总峰值须另计梯度、临时数组和RSS。不同语义扩展必须另建同语义参照，不能继承这组数字。

梯度对照采用独立Autograd的平滑损失sum(tanh(x[::2])²)，并在非原地、无不可微点的固定输入上做中心差分。原地写版本错误应按契约拒绝，不把错误forward状态拿去做差分。double参考容差见题目，不承诺跨平台逐位相同。

新增纯查询：`g.vjp(roots, seeds, leaves)`返回按leaves顺序排列的double向量，根必须标量、查询对象必须叶子；允许重复根、重复选择叶子、空根及不连通叶子。先统一验证参数与相关祖先版本，再按联合拓扑执行反向，重复边和零步长视图贡献按逻辑位置累加。公开grad、图值、图消费状态均不改变；局部非叶子梯度使用后释放。原有backward的累积和retain=false消费契约保留。

`make vjp-check vjp-bench CXX=g++`覆盖查询边界/有限差分和65536元素、32层tanh/mul/add共享残差链、16标量根、8叶子、重叠及零步长视图。参照按每个根重新建立完整独立等价图，调用原有backward再按种子加权；逐图析构，比同时保留16张图更节省内存。预热包括首次、重复、参数错误后恢复查询，随后五轮完整建图、求导、checksum、析构，中位计时不含输出。

基准重载new/delete计量实际请求堆字节，涵盖double梯度、容量、输入/临时向量、节点/边/版本记录及共享控制块，不含malloc元数据、计量头、栈和RSS。Memory::double_observer是可选顺序计量回调（默认空），在已审查的double分配点标记数据缓冲；测量基准逐次分配头记录真实字节，移动不重计、析构扣减。这里只声称本基准路径的完整double缓冲计量，不声称追踪任意用户自行创建的向量。Storage峰值另外报告，它只覆盖值owner，不能代替完整double预算。详见report.md及validation.log。
