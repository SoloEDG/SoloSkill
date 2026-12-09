# ADC-007 可执行两阶段数值链扩容验收记录

## 边界

获准后的工程改动限于新 `native/pipeline.py`、`native/pipeline_benchmark.py`、对应两份原生测试、`package.json` 脚本、`README.md` 和生成的 `public/pipeline-benchmark.json`。原 `native/training.py` 的数学与已有测试未改；根题面、唯一 TXT、技能及共享 acceptance 未改。新入口实际计算隐藏阶段和输出阶段的逐微批前向/反向，在一个全局训练步只使用初始参数版本，全部微批完成后更新一次，并保留事件顺序和样本身份。它是**单进程 CPU 的交错事件顺序**，不代表物理并行、跨进程吞吐或完整 1F1B 服务。

## 源码与环境

- macOS 26.5.2 arm64，Apple T8132；Python 3.9.6；Node 24.18（项目环境）；5/7 轮重复计时。
- `native/training.py` SHA-256 `b67b5eba02b44e0010cfa35676d76553eb2b46ebb6c27c8d97ebd57de6f73b88`，保持冻结版本。
- `native/pipeline.py` SHA-256 `4c76c7a2b7a48ce5ea9e06687ea68f37cc43d2fb553d017fd00617c0436940ce`。
- `native/pipeline_benchmark.py` SHA-256 `ba7eb3c63a8b40d813723bde0a92458c04044cace2c864636297867cfc112ae2`。
- 基准 JSON 自带上述三项源码哈希、数据/参数种子与运行环境。计时使用预热后 `perf_counter_ns`，Python 分配峰值由另轮 `tracemalloc` 采样，不含输入、初始参数和解释器，也不是进程 RSS/显存。

## 红绿验证

先写 `native/test_pipeline.py`。入口缺失导致 `implementation-red.log`，随后用最小占位入口让手算、尾批、20 步和非法输入行为失败（`implementation-red-behavior.log`）；实现后 `implementation-green-pipeline.log` 4/4 通过。手算例的梯度 `[16,4,0,2]`、更新 `[-4,-1,2,.5]`，且第 1 个微批的阶段 0 前向发生在第 0 个微批的阶段 0 反向之前。

先写 `native/test_pipeline_benchmark.py`；基准入口不存在时 `implementation-red-benchmark.log` 失败，实现后 `implementation-green-benchmark.log` 通过。该测试实际启动 CLI，校验输出文件包含重复测量、独立参考误差、事件数、参数版本和源码哈希。

## 运行命令与原始结果

在 `/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-007` 中执行，所有命令退出码 0：

| 命令 | 原始日志 | 结果 |
| --- | --- | --- |
| `npm run test:native` | `implementation-all-native.log` | 11 项通过 |
| `npm run typecheck` | `implementation-typecheck.log` | 通过 |
| `npm test` | `implementation-frontend-test.log` | 4 项通过 |
| `npm run benchmark:pipeline` | `implementation-benchmark-default.log`，`public/pipeline-benchmark.json` | N=129，MB=16，7 轮 |
| `python3 native/pipeline_benchmark.py --samples 1025 --microbatch 64 --repeat 7 --output /Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-007/qualification/implementation-benchmark-large.json` | `implementation-benchmark-large.log` 与 `.json` | N=1025，MB=64，7 轮 |
| `npm run build` | `implementation-build.log` | 生产构建成功 |

| 负载 | 数值对原同步入口 | 对独立整批参考最大误差 | 新入口中位墙钟 / Python 分配峰值 | 原入口中位墙钟 / Python 分配峰值 |
| --- | --- | ---: | ---: | ---: |
| N=129，MB=16 | 输出/梯度/参数完全一致 | 输出 `5.55e-17`；梯度 `2.08e-17`；参数 `8.67e-19` | `2.091083 ms` / `24,312 B` | `2.117458 ms` / `22,976 B` |
| N=1025，MB=64 | 输出/梯度/参数完全一致 | 输出 `6.94e-17`；梯度 `5.55e-17`；参数 `1.39e-17` | `16.551292 ms` / `105,204 B` | `16.407875 ms` / `102,320 B` |

两组分别有 9/17 个微批，对应 36/68 条阶段事件；每条事件的参数版本均为 0，在途微批激活最多为 2 组。时间差处于短时单机波动范围，不能声称新入口有加速或物理流水线吞吐改善。数值误差阈值 `1e-12` 沿用项目原 `native/benchmark.py` 内置小规模 float64 参考门槛，并非新题的性能/资源预算。

## 剩余限制与容量

当前实现为可运行的两阶段数值链和可复核基准，尚无进程并行、设备通信、队列等待、真实 RSS/显存、跨训练步异步版本或弹性检查点。`src/domain.ts` 的前向耗时模拟仍不驱动数值内核。下一阶段若出现真实吞吐或拓扑目标，再以该数值链为 oracle 扩展双进程与故障路径；不为填满题量提前堆功能。当前 10+5 困难题容量仍未得到证明，P5/P6 逐题验收数仍为 0；本次工程验证不能继承为任何候选题的 P5/P6 通过。

## 页面只读卡片接入

`src/App.tsx` 现单独读取 `./pipeline-benchmark.json`，展示命令生成的样本量、微批大小、阶段事件数、在途微批、墙钟中位数、Python 分配峰值与独立参考误差；README 已写明这是静态快照。卡片明确标注单进程 CPU 数值执行，与上方四阶段 forward-only 模拟分离，也不宣称物理并行或 1F1B 吞吐。页面数据卡不响应模拟控件。

验证：`npm run typecheck`（`ui-typecheck.log`）和 `npm run build`（`ui-build.log`）退出码均为 0。浏览器打开本地 Vite 页面后，卡片显示 N=129、MB=16、36 条阶段事件、最多 2 个在途微批、2.091 ms、24,312 bytes、输出误差 `5.55e-17`、梯度误差 `2.08e-17`、参数误差 `8.67e-19`，与 `public/pipeline-benchmark.json` 逐项一致。点击“调整微批次”使模拟数从 4 变 6、模拟总时间从 19.3 变 25.5 ms，而数值卡片数据未变化。当前 `src/App.tsx` SHA-256 `9a7b7ecf8f2f9bdb13402cb39a75d67a4ffb5028525660daa1450657eb3bb97e`，静态 JSON SHA-256 `94b65a903b8f729236a4648022cd400992e34d5500baab2993785f4bed1357e6`。
