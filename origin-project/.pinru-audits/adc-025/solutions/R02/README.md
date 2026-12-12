# XML流式选择与子树提取引擎 · adc-025

Python3.9+，仅标准库，CPU真实XML字节流。`make check`；`make bench`；例如 `printf '<r><item>ok</item></r>' | python3 -m xmlstream --query '//item' --chunk 1`。

支持XML1.0的UTF-8及带声明/BOM的UTF-16输入；增量解码和词法由Expat承担，不自行仿造XML词法。DTD、外部实体/网络资源全部拒绝；支持内置实体、字符引用、CDATA；提取结果保留元素、属性与文本，注释、处理指令和原始词法拼写不作为结果契约。引号样式、CDATA边界、空元素写法可规范化；不是原文切片或完整XPath实现。

查询子集严格限定：绝对路径，child `/`、任意深度后代 `//`，ASCII起始的QName或 `*` 名称测试，以及每步至多一个 `[@QName='常量']` 或双引号同义谓词；常量不能包含引号。静态前缀映射由Engine构造时显式提供，无前缀查询名表示无命名空间，和输入默认命名空间无关；无前缀属性总是无命名空间。其他表达式明确拒绝，不能默默降级。查询例：`//n:item[@id='7']` 配合 `{'n':'urn:items'}`。不支持位置、文本、子元素、兄弟轴、聚合、动态变量等。

`Engine({query_id:expression}, bindings)`；`feed(bytes)`返回本次可交付结果列表，`finish()`结束并验证文档。Result包含节点开始序号、query_id、展开名、独立可解析的逻辑子树和confirmation。全局结果按节点开始顺序，同节点多个查询按注册顺序；同查询同节点只报一次。父节点候选未闭合会阻塞晚开始的已闭合后代。返回的 `subtree_closed` 只代表局部子树已闭合，不承诺整文档有效；只有finish成功且document_valid为true才确认整文档。后续畸形输入使解析器终止，清理内部待定结果，已经返回的结果仍仅有其原来的局部确认，不能当作整文档提交。结束后或失败后不接受继续输入。结果由调用者领取后负责释放；引擎不保存交付历史。

命名空间以URI字符串逐字比较，不进行URL归一化或网络访问。进入元素时先应用其声明，再解析元素和全部属性；验证未绑定前缀、保留绑定及展开名重复属性。抽取根补齐当时有效的命名空间声明，内部声明保持各自作用域。不会解释普通属性值中的QName，也不会自动物化祖先xml:base/xml:lang/xml:space；这是明确保留的扩展空间。

真实模块及所有权：lexer维护不完整词法和终态/错误；namespaces管理绑定栈与展开名；structure维护合法元素帧及展开属性唯一性；query编译静态表达式；matching针对活跃祖先链执行路径；retention拥有被选中子树的序列化片段及存活字节量；results拥有结果候选、已闭合但受顺序阻塞的载荷及确认顺序。Engine只编排事件，不计第八个模块。多个查询命中同一节点共享其当前结果载荷，不同嵌套选中根共享有界字节块，不重复保存后代文本。没有完整DOM，也没有补入未来内容谓词、磁盘溢写、动态查询或检查点答案。

基准固定负载由benchmarks/run.py生成，预热1次、测5次，保留全部轮次，耗时取中位数，峰值取每轮tracemalloc实际峰值；包括驱动持有的当前输入块和尚未返回的结果，已交付且立即消费的结果不留历史，生成器不预存整份大输入。另测完整ElementTree作为集中参照，二者都处理同一输入语义，不能以进程RSS替代追踪分配，也不把CPU测量外推为生产SLO。

参考规范：Namespaces in XML1.0 https://www.w3.org/TR/xml-names/ 及XPath3.1 https://www.w3.org/TR/xpath-31/ 。只实现上述明确子集。源码原创，合成夹具，MIT。


新增共享句柄接口：`Engine(queries, bindings, handles=True)` 的 `feed` / `finish`
返回按原有顺序排列的 `ResultHandle` 列表，不物化全部结果文本。句柄保留
`node_id`、`query`、`expanded_name`、`confirmation`；`iter_bytes(chunk_size=16384)`
返回独立的 UTF-8 字节迭代器（块界限可能切开 UTF-8 字符）。每次调用都从头读取，
且调用时就取得读取租约。`release()` 幂等释放句柄，后续新读取抛出 `ValueError`；
已有迭代器继续完整读取，也可调用其 `close()` 提前释放租约。句柄支持 `with`，
丢弃句柄也可回收。`xml` 是显式物化单个结果的便捷属性。默认 `handles=False`
维持原有 `Result` / CLI 行为，资源测量使用句柄接口。

`cancel_query(identity)` 停止该查询并丢弃其未交付结果，返回因此解除排序阻塞的结果；
不影响已交付句柄、其他查询或其读取器。`Engine.close()` 放弃输入并清除待定结果，
已交付句柄仍可读取。后续解析失败也遵守此规则；失败的同一次 `feed` 内尚未交付的
候选全部丢弃。句柄的 `subtree_closed` 永不自动升级，整文档确认仍须检查成功
`finish()` 后的 `document_valid`。

内部正文按至多 16KiB 块共享，根开始标签单独补齐命名空间；句柄只保存范围和块引用。
块在最后一个选择/句柄/读取租约释放时回收，共享块边缘的无用字节最多保留至该块释放。
`retention.bytes_live` / `peak_bytes` 统计所有这些所有权下实际保留的 XML 字节
（含已交付句柄及读取器、根标签、块边缘），同一块只计一次；Python 对象、块容量余量、
索引和解析器分配另由 tracemalloc 全部计入。取消不再使用的查询可解除未闭合祖先的保留。

`python3 benchmarks/overlap.py` 执行 TASK 的固定 24 层 / 256KiB / 4 查询负载，
两种方式均完整消费 96 个结果，预热一次测五次，对照完整 ElementTree 后逐个序列化，
断言载荷上限及峰值分配上限；保留每轮时间、峰值、字节数和内容散列。
