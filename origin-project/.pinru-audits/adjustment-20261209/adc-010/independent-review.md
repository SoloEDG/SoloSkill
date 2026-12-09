# ADC-010 独立原生内核复核

复核者：008重建代理（未参与010初始实现）。范围：native/engine.py、native/test_engine.py、src/domain.ts、src/App.tsx、src/native-baseline.json。

## 已修复

1. 数组dtype未约束导致静默错误：`x`/`weights`为int64且值2**40时，整数乘法溢出，真实输出全0，而正确tanh输出应为1。现在明确只接收声明的float64数值张量，拒绝int64、float32、complex128；回归覆盖两执行模式。
2. 有限大值并不保证有限中间结果：两个1e308输入配相反极大权重，einsum中间溢出，tanh可隐藏为有限错误结果。现在在激活前检查affine有限性，不满足时抛FloatingPointError；不宣称支持极端消减数值目标。
3. JSON补充完整计时范围和数值契约。已用修复后的engine重新生成页面快照，旧快照source hash已失效，主控应刷新最终manifest与外部benchmark副本。

RED记录：independent-red.log；GREEN记录：independent-green.log。新增测试包含实际源设备、目标设备、容量溢出联合断言。

## 独立探测

10个固定seed、4种容量（0/1/5/50）、两种执行模式、31×9输入，共2480行。用Python math.fsum逐标量乘加+tanh oracle核对，最大绝对差1.6653345369377348e-16；三设备间只对成功接纳且非本地输入计算字节，全部逐项匹配。见independent-oracle.json。

## 指标及UI结论

- 真实CPU专家运算存在；串行逐token和分组批量两个路径均执行einsum/tanh，参考测试使用独立math.fsum。
- dispatch_bytes表示实际输入dtype/宽度推导的逻辑单向载荷，过滤本地和overflow；不是实测网络吞吐，页面解释一致。
- native基准计时包括validate、route、专家计算、scatter和逻辑流量统计；输入生成预分配在外。tracemalloc单独采样且页面明确不是RSS/GPU内存，未发现伪造计时。
- 上方六token交互夹具与下方native固定快照分离且页面已明示，未发现控件驱动原生数据的虚假暗示。
- UI五个旧导航仍仅改变同一个面板标题；这不构成五项能力或H2证据，建议主控精简或明确展示职责，不能据标签计模块数。
- UI没有展示新timing_scope字段，建议一句中文补充“耗时包含校验、路由与逻辑字节核算”，避免当作纯GEMM kernel时间。

native测试9项、原TS测试4项、typecheck和build均通过。未进行浏览器视觉巡检。本复核不构成候选P5/P6验收，未修改题面。
