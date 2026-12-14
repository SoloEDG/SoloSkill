# 来源与复用

算法研究：https://emcee.readthedocs.io/en/v2.2.1/user/pt/（2026-12-12读取）。参考其似然温度化/先验保留及副本交换思想，不复制其代码，也不按旧PTSampler API调用。当前API与依赖单独核实PyPI及venv实际安装：emcee3.1.6有EnsembleSampler，无PTSampler；官方迁移说明https://emcee.readthedocs.io/en/stable/user/upgrade/确认移除/迁移。引擎不依赖emcee，项目外环境仅用于核实；内核、精确表和随机过程为原创标准库实现。

历史库：project_topics全历史语义与seq/revision核对；prompt_excerpt1202条可见文本全状态由两位未参与出题审查者覆盖并对最终核心再核。原有省略尾部按技能允许范围使用现有可见文本，不声称恢复原始被省略题面。新题不把普通随机、缓存或身份追踪单列作为新颖目标。相近全文及差异见dedup-a/b与dedup-final-a/b，末轮语义补句未改核心目标，F9删去指定点估计路线，不因算法选择自由判通过。

样本校准：平台复盘56128/54659提醒给定规则或普通重算不构成H3；56135独立/原生实现并排不构成H2；P6的37/46/47不能当50。当前未访问或修改平台；复盘是历史快照，不是本项目当前平台排重或通过率。adc020只参考模块和长题面复杂度，不继承其预算/验收。

update_running_summary本轮工具清单未提供，未调用未知工具。Linux基础镜像无make，保留失败命令日志linux-check.log后使用等价python -m unittest入口通过，不能把配置错误计入P6。所有依赖安装发生于项目外审核环境，解题容器禁止网络。
