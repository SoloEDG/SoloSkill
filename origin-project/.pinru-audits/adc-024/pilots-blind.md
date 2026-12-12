# adc-024 pilot 独立盲审（一轮）

审查边界：只读本容器 /work 的 pilot1.md、pilot2.md、README、ipc 源码、fixture 及测试/生成脚本；未读作者分析、solver结果、宿主项目和其他容器；未修改工程。本报告仅提出最简单方案，不是实现完成声明。未做完整候选实现、预算基准、5轮计时或P6验收，相关项一律pending。

## 第一阶段：只看题面与README的读者复述

### pilot1
现象：Batch credit 随release归还，但消费者缓存的列/子Array仍持有body，未进入额度。输入是README支持类型的真实非压缩IPC及不同字节切分；输出是流顺序原子Batch、与整段参照完全一致的值/null、精确feed已消费字节数。业务必须提供显式数组/子数组持有释放，父释放不能使有效子租约失效。预算覆盖未完成输入、当前字典、消费者依赖及解码存储，同一底层owner去重；旧字典不可被替换或delta改义。额度不足暂停，后缀重送不重不漏；单消息与必需字典根本放不下须确定报错。错误不能发布该消息的部分批次。

预算是一次性解码同时持有全部数组的不同payload存储总量的1倍和2倍。需预热1轮、5轮中位、独立内存峰值，payload/Python/RSS不能混淆；压缩允许明确拒绝，因此原生解压临时区在拒绝路径可报告不适用。

歧义：未完成输入是否含prefix/schema/metadata；预算基数是否含这些暂存；必需字典是否仅当前版本或也含旧消费者固定版本；消息本身可容纳但被旧租约占住时应等待的边界；“错误不得发布部分批次”应指失败消息而非撤销此前已发布批次。

### pilot2
现象：长期delta形成递归Concat，最新字典访问退化甚至栈溢出。输入是初值1个、2048次单值delta、每64次保留Batch并穿插同ID替换的真实IPC；输出要保持字典位置、旧批次快照、嵌套/null及不同切分一致。释放最后历史消费者后独占存储可回收，当前字典继续扩展不能误用释放版本。

参照是逐次完整复制字典，并给每个活跃批次保留独立副本；实现payload峰值、完整解码消费5轮中位均不得超过同消息与同租约计划参照，另报Python峰值。非法delta不能改动已有批次。

歧义：穿插替换的位置及2048计数是否跨替换；基准的复制方式（IPC bytes/Array/Python values）、是否计参照建造成本；何种显式清理/释放操作；回收指可达性解除还是RSS下降。此处需先固定同语义参照。

## 第二阶段：源码与最简单完整方案

### pilot1 最简单方案
用不可变Storage记录实际分配owner、长度及租约；Array只引用Storage切片，并让树/字典显式列出依赖。Decoder及消费者持有租约，release只减相应租约，底层最后依赖消失才归还额度。framing采用已计费的分段存储，避免bytearray转换bytes时未统计双份；至少在消息元数据已知后预留body与需要同时存活的存储，能够容纳但被旧消费者占用时暂停，超过静态可容纳上限时报不可接纳。验证/安装字典/发布Batch采用提交步骤，失败释放临时租约。压缩直接明确拒绝。切分恢复状态必须在已消费边界提交。

工程证据：framing.advance目前 b=bytes(self.pending) 后clear，存在复制期间并存；ownership.materialize的memoryview(body)[off:off+n]使各buffer共享整body owner，不能按buffer长度简单累加；Array.children及dictionary形成依赖树；stream.release将batch.columns置空但外部Array仍可达；decode完整验证后才创建Batch；install以新current映射替换。因此难点确实横跨输入暂存、发布事务及消费者生命周期。

H1：pending（当前题面有预算可满足性歧义）。排除该歧义后，严格峰值/精确消费/不可接纳和暂时背压的联合状态推理有成为困难题的基础；但不能把标准refcount本身当硬推理证据。
H2：pass（跨职责正确性结构达困难候选）。必须同时修改framing存储移交、ownership owner去重、Array/字典依赖、stream租约与原子提交；仅修Batch计数不能满足。证据为上述实际对象链与复制点。
H3：fail（未建立两种合理完整方案及困难补偿）。题面只约束payload峰值，没有强制两种架构真正冲突的延迟/吞吐/元数据上界；统一owner账本配分段输入与事务提交就是最直接方案。复制和共享的常规权衡、refcount或速度差异不够成为H3。
预算/P6：pending，未实现未实跑。

必须先消除的具体口径冲突：对nested，数组依赖的两份body合计368字节（184*2），schema metadata为408字节，每批metadata为424字节。若未完成输入包含metadata，而1x基数只算数组依赖的body，现有全metadata暂存架构在schema阶段即超额，后面任何租约算法都无法补救。可明确metadata是否属于额度，或把真实解码暂存峰值加入基数；若坚持原定义则必须明确要求流式元数据解析，并说明允许的元数据对象存储口径。此证据不能直接推导不存在所有可能实现。

### pilot2 最简单方案
把递归Concat替为扁平不可变chunk tuple与累计长度数组，len缓存，value用bisect定位chunk再访问。每次delta新建tuple但共享原Array payload，旧Batch继续引用其版本。完整替换直接新建版本，Python可达性自然释放不再被当前或旧Batch引用的chunk；清理不得删除当前字典仍必须使用的初始值。若要显式业务可观察性，提供owner存活/释放计数，批次释放继续用原release。重复字符串不去重。非法消息先完整验证，再install。此方案无需自定义GC、树旋转或复杂压平算法。

工程证据：Dictionaries.install目前value=Concat((current[key],array))；Concat.__len__递归sum，value逐层len/递归value；Array.dictionary直接绑定当时对象；stream.release已删除active引用并清空columns。扁平tuple的历史版本虽复制O(n) Python引用，但不复制payload；题面只要求报告Python峰值而没有上界，因此这一简单方案没有被排除。能否同时满足时间参照必须实际运行，不能凭分析保证。

H1：fail（当前约束不足以排除常规扁平分段索引解）。困难现象真实，但递归改扁平、累计长度二分即可消除，2048规模不自动构成困难推理。
H2：pending/未达困难证据。字典版本和批次持有者确实跨职责，但现有不可变快照与Array强引用已承担主要正确性，最小实现主要局限arrays.Concat/dictionary.install。没有证据需要新跨模块协议，普通引用生命周期不能直接计为困难。
H3：fail。完整复制与分段共享不是两种在本题约束下各有困难补偿的合理方案：给出的payload/时间上界几乎自然偏好分段共享，未约束其Python版本索引空间；缓存或速度差不能补足H3。
预算/P6：pending，未实现未实跑。

## 实际工具与结果

1. exec读取目录、pilot题面及README：exit 0。
2. exec读取arrays/dictionary/ownership/stream：exit 0。
3. exec读取framing/layout/fixture生成器/benchmark/tests：exit 0。
4. 只读Python探针：exit 0。复用Framer解析fixture消息尺寸，输出(kind,metadata,body)：
   - nested stream1656：[(1,408,0),(3,424,184),(3,424,184)]。
   - replacement stream896：[(1,144,0),(2,168,24),(3,136,24),(2,168,24),(3,136,24)]。
   - delta stream896：[(1,144,0),(2,168,24),(3,136,24),(2,176,16),(3,136,24)]。
   - 用单元素Leaf构造2048层源码Concat：len与value(2048)均输出RecursionError: maximum recursion depth exceeded。此为数据结构缺陷探针，非2048真实IPC验收。

既有fixture只有两批nested/替换/delta；随机切分既有测试只对lz4做，长期delta真实负载和数组租约预算验收尚不存在。当前没有可以报告的候选解时间、payload峰值、RSS或P6通过结论。

综合：pilot1有真实困难正确性链路，但H1口径待清、H3不通过；pilot2最简单方案过于直接，H1/H3不通过，H2未证明困难。因此两题当前均不能判为三项分别达困难。以上只做一次必要审查，不扩审，不要求作者为凑难度引入无业务必要的限制。
