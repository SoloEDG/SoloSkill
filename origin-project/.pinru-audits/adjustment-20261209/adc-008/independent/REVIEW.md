# ADC-008 独立复核

复核者未参与008初始实现。完成源码、CLI边界、CPU/Metal差分、计时与内存口径检查；没有浏览器视觉巡检。

## 发现并修复

1. `--shape 1,1,1 --repeats 2` 的CPU融合路径可导出 `[0,0]` ms，前端比值可能为Infinity/NaN。已先新增回归并记录失败（tdd-red.log），再改为真实CPU批量计时：批量次数倍增直至>=0.1ms，按调用数归一化并导出batchIterations。每次调用后编译器屏障防止优化消除重复计算；未伪造或下限截断计时。GPU仍为真实单command buffer耗时。
2. 偶数repeats原来选择上中位数（boundary-before.log有实测反例），现取中间两项平均，CPU/Metal均新增回归。
3. GPU数值校验退出码2原先在benchmark.py归入blocked，现明确硬失败；mock注入退出2测试验证不会覆盖为成功/阻塞报告。
4. 原生Input构造本身不校验尺寸，CLI已拒绝零/负数/超界/整数溢出，但直接库调用存在乘法回绕风险。将1..2048契约前移到分配前；ASan/UBSan覆盖零维、超界及SIZE_MAX/2+1维度。
5. UI新增导出时间；README纠正实际Clang21并更新批量计时和中位数口径。重新生成public/benchmark.json和dist。

## 真实性与独立性结论

CPU确实执行GEMM、Bias、ReLU三段或行内epilogue；Metal分别提交三次或一次dispatch，并取完成command buffer的GPU时间，没有CPU冒充GPU。double参考采用独立输出元素累加，另有人工手算矩阵、修改输入敏感性和重复写入测试，未通过比较同一实现的两个标签制造通过。当前固定有限幅值输入的误差容差合理，但不覆盖任意消减、NaN/Inf或被调用方自行破坏尺寸的Input向量。

逻辑bufferBytes按输入及输出张量容量计算，UI明确不是峰值显存；RSS为macOS getrusage实际整个进程高水位。GPU编译/上传/读取与分配不含在核计时中；CPU批量测量同样不含分配，属于热缓存重复核时间。两后端的耗时口径不同，不宜用页面数字推断端到端跨设备加速。

## 复测证据

- check-final.log：4项原生Python测试、CPU手算/输入敏感性/尾部/尺寸防护的ASan+UBSan、TS检查、前端报告契约、生产构建通过；重生成基准后再次前端测试与构建通过。
- bench-final.log / benchmark-final.json：真实CPU、Apple M4 Metal均measured。
- boundary-after.json：CPU与Metal各验证1×1×1、1×2048×1、2048×1×1、1×1×2048、17×31×19；所有路径参考误差通过、时间为正、偶数中位数正确。
- boundary-before.log：原始负数/零维/超过2048/long溢出均安全拒绝；同一文件保留计时和中位数反例。
- modified-sha256.json：本次修改文件及最终导出哈希。

编译保留Metal fastMathEnabled弃用warning，不是运行失败；未因warning声称数值异常。未更改根题面、TXT、共享acceptance或候选台账。题目能力缺口不能仅凭不存在的CLI选项证明，旧此类probe仅证明选项不支持，不足以标baselineVerified。P5/P6依旧pending。
