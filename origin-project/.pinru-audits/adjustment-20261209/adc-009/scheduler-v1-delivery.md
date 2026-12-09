# ADC-009 v1 任务图调度基线交付记录

状态：工程基线已扩容；新成文题 0，合格题 0。未改根题面、唯一 TXT、共享 acceptance 或其他项目。2026-12-09；源码及导出哈希见 `scheduler-v1-manifest.json`。

## 实现与可观察契约

- `native/scheduler.hpp` 在原 `WorkDeque` 之上实现静态 DAG 调度。任务 ID 以拓扑顺序定义，可有多个前置；每个任务只在全部父任务完成后就绪。每个 worker 独占自己队列的 push/pop，其余 worker 只 steal；多生产者经调度器受锁保护的准入入口。容量限制同时在途的 blocked/ready/running 任务，满时返回 backpressure，不静默丢任务。
- 任务最终状态为 completed、cancelled、rejected；等待中的任务可取消并传播到尚未运行后代，已运行的原子任务完成后保留其结果，但尚未运行后代取消。已在队列中的取消任务在领取时排空，不重复提交结果。关闭拒绝未提交任务，已准入任务继续收敛；`join()` 先关闭再等待。空闲 worker 用条件变量与受锁保护的谓词等待，发布、完成、取消和关闭会唤醒。
- `native/scheduler-runner.cpp` 提供独立/树/双父分层图、固定种子下的短长计算混合、并行生产者和预取消周期。全部完成任务逐项与串行拓扑结果比对。输出吞吐、就绪到领取 p99、进程 CPU、RSS、窃取次数、完成/取消/拒绝数及 checksum；小负载还输出每项状态、结果、worker 和等待时间。
- `native/run.py` 将调度器测试、两组逐任务示例及三组预热后五次独立进程基准接入原项目 `npm run check`。`public/native-results.json` 升为 schema 2；`src/domain.ts` 校验逐项/汇总守恒，页面增加“任务图调度”视图。原队列、ABA 夹具和旧队列基准仍在报告中。

## 验证命令与结果

| 检查 | 命令/日志 | 结果 |
| --- | --- | --- |
| 完整工程 | `npm run check` → `scheduler-v1-check.log` | 退出 0；36 组原队列压力、10 组队列基准、2 组调度详情、3 组调度基准；TypeScript 检查、4 项前端报告测试和 Vite 构建通过 |
| 调度器 ASan+UBSan | `clang++ -std=c++20 -O1 -g -pthread -fsanitize=address,undefined -fno-omit-frame-pointer native/scheduler-test.cpp ...` → `scheduler-final-asan.log` | 退出 0；依赖、取消、容量、关闭、各 1 万项独立/树形并发参考通过 |
| 调度器 TSan | `clang++ -std=c++20 -O1 -g -pthread -fsanitize=thread -fno-omit-frame-pointer native/scheduler-test.cpp ...` → `scheduler-final-tsan.log` | 退出 0；同一检查通过且无 TSan 报告 |
| 重复竞争与取消 | `native/scheduler-test` 10 次；`native/scheduler-runner independent/tree/layered 10240 4 128 4 0 64 17 1` 各 5 次 → `scheduler-v1-stress.log` | 10×2 万任务结果逐项一致；15 次预取消压力均 `exactOnce=true`、`mismatches=0`、checksum 相等。树形固定取消 2979 项，分层固定取消 10124 项，重复结果集合一致 |
| 页面标题收尾后复验 | `npm run typecheck && npm test && npm run build` → `scheduler-v1-ui-final.log` | 退出 0；4 项报告测试与生产构建通过 |

完整导出环境为 macOS Darwin 25.5.0 ARM64、Apple clang 21.0.0、10 逻辑 CPU；正常构建 `-std=c++20 -O2 -pthread -Wall -Wextra -Werror`。完整调度基准为每组 65,536 项、4 个生产者、4 个 worker、128 项在途容量、短轮数 0/长轮数 64、固定种子 1，每组 1 次预热和 5 次独立进程测量。全部 15 个样本 `exactOnce=true`、串行结果一致。吞吐中位数：独立 2.478M、树形 2.309M、双父分层 1.133M tasks/s；p99 就绪到领取中位数分别 97.917、108.25、41.5 µs；进程 RSS 中位值约 11.12、13.80、14.32 MB。原始每次测值均保存在 `public/native-results.json`。

## 边界与后续资格

图输入要求父 ID 小于子 ID，故在构建时排除环与未知前置；当前不是任意图编辑器，也不支持动态派生、动态扩容、整批原子准入、时限优先级、批量 steal 或协作式让出。工作计算是确定性整数 payload，不代表真实生产业务。短负载的微秒级 p99 和吞吐受系统调度影响，未绑核或取得跨机器结果；这里没有产品 SLO。TSan/ASan 通过不构成形式化并发证明。

原 G1 依赖、G9 多生产者、F2 普通休眠唤醒已经由本基线吸收，不能再作为缺失功能题。其余研究槽位需要在新源码快照下重测专属缺口与强常规参考；旧纯队列预算和审计探测不能直接继承。逐题 H1/H2/H3 与 P6 完整隔离轨迹均未完成，P6 实测有效调用数仍为 `null`。
