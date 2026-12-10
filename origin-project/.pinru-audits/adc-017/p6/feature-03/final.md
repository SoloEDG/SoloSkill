已在现有 NDJSON 导入和训练入口加入局部修订与选版训练。每次符号出现独立追踪证据：即使替换帧的数值完全相同，也必须显式重标或撤标；未重标且证据被完整删除时自动撤标。截断或被拒绝的修订不会发布，也不会改变父版或其他分支。

可用 `python3 -m alignlab train revisions.ndjson --width 2 --version r1 --version base` 按指定顺序各训练一步。输入格式见 `README.md:25`。

- `make check`：30 项测试通过，覆盖任意字节切分、同值替换、分支和失败隔离；原有 `make bench` 也通过。
- `make bench-revisions`：8,000 个两维帧、三处证据、512 次单帧插入，以 4 KiB 块导入，按 `r1 → r512 → r256 → base` 训练。训练进程峰值 RSS 为 **30.62 MiB**，低于 **52 MiB**；四步的损失、权重和优化器状态与独立逐帧展开的输入完全一致。