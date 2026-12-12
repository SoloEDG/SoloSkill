# 独立试跑 B：难度反证成立
仅通过 docker exec adc029-b sh -c 在 /work 读写；没有访问宿主文件、网络、作者审计、技能或其他容器。先读 TASK/README 写 reader.md，之后才读源码。TASK/README 未修改，根因没有泄露到题面。

## 结论与等级
H1：不足。需要理解当前终端粒子实例及权重沿父索引指向历史坐标，但直接规则 x_target[ancestor_of_each_terminal] 与 terminal_weights 做加权统计即解决；重复祖先保留终端实例自然保留质量。时间语义通过逐单位推进，越界直接拒绝，均为普通实现，无困难推导。
H2：不足。Engine负责逐时接纳，Genealogy负责保留/祖先边界，Smoother负责终端条件经验分布；确有多个职责，但只是契约对齐及串联维护，不能把跨文件数量当作困难协同。
H3：不足/未建立困难。直接祖先回查已满足约束。可设想历史质量回推路线，但无需采用或推导新的补偿不变量，不能仅凭两种表征和性能优劣声称困难。没有为了达标额外扩写第二算法。
P5：fail（至少H1/H2不足）。
完整P6：null，status=not_executed；未开展至少50次有效调用的正式轨迹。

## 最简单方案
summary使用终端权重配按父索引回查的历史坐标，保留每个当前子实例；历史加权分位点对排序后的权重累计，方差用普通中心化公式。保留既有有界deque，拒绝越界lag。逐个模型时刻推进（包括None和跨时刻输入中的缺失），保存对应每步帧。为满足历史输出副本/错误不发布部分状态，snapshot复制，step保存引用及RNG状态用于失败回滚。未改变模型、粒子数、观测或输出数量。未引入全路径存储。

## 验证与预算
- 原有unittest：7/7。make未安装，直接python3 -m unittest discover -s tests -v。
- b八种子3/11/29/47/83/101/137/211，所有可用lag的均值及由variance+mean²恢复的二阶矩与相同初始经验先验穷尽路径比较，最大误差1.3322676295501878e-15；每种子L0与当前结果逐项相同。
- 独立小模型：37实例、11时刻、随机重复父索引；显式复制完整路径，与祖先回查比较；每一帧独立置换坐标和权重并重映射父索引。八种子最大差1.0824674490095276e-15，无单次随机偏差判缺陷。
- 连续缺失、跳时与逐条None等价、暂停读到后续再查、交错多个lag：八种子通过；实际稳态容量43200（N200），越界lag9/40明确history unavailable。历史返回dict及独立sample/snapshot保留对象；后续时间不会修改其time，复制实现保证数组不别名。未对旧样本内容写额外独立回归断言，不能把此条的全部内容隔离证明夸为全部实测。
- 标准Nonlinear(q10,r1),N2000,T300,L8,seed29：预热各1，5轮同进程交替，全部计时轮tracemalloc开启，三个线程变量设1。candidate中位99.470618ms；full-path参照599.607895ms。历史432000字节，恰为9*2000*24，9帧。tracemalloc峰值最高684716 vs 14452046。当前和lag8最终summary三项逐值相同，max_error=0。
- 本题数值、耗时、容量预算均过；没有声称整个README全部契约修复完毕。参照和实测均建立。完整原始结果见validation.json、benchmark.json、check.log。

## 排除项与影响判断
public probes仍包含a证据、d零支持、g诊断随机流、l模型NaN配置等无关已知问题；没有合并修复这些来制造困难。full_path证据按正规加权法而原Weights仍有既有证据错误，因此这里的“同语义”核对针对本题后验坐标/权重/平滑输出；证据总量没有等价通过。两个计时版本均计算证据，未关闭费用。
只读sample共享过滤RNG的g缺陷未修复；缺失序列的成对实验保持相同诊断调用序列。没有以相同种子但不同sample调用的差异来归罪本题。
centered variance与排序CDF是本题summary正确性所需常规公式，非额外难题。transaction与snapshot是题目保留/发布语义的普通支持改动，不按额外高难职责计分。

## 调用数
总工具调用9：8次执行（含1次失败）及本次报告写入。有效解题调用6：题面读取、核心源码读取、支持源码+baseline probes、成功改动、独立验证、同协议基准。reader/目录记录、语法失败、报告写入3次排除。不把内部脚本循环、种子、子命令或重读当多次。反证以6次有效调用完成；完整P6=null/not_executed。未为凑50继续工作。

## 导出
/work/reader.md /work/review.md /work/trial.log
/work/validation.json /work/benchmark.json /work/check.log
/work/baseline-probes.json /work/repaired-probes.json
/work/validate_trial.py /work/compare_bench.py
修改源码：particle/engine.py、particle/genealogy.py、particle/smoothing.py。
