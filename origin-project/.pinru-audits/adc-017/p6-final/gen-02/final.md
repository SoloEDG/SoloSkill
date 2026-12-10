已新增 `train-runs` 直接训练入口，原有 `train` 保持兼容。
- `frames` 可混合单帧数组与 `{"features":[1,-0.125],"count":96000}`，不展开重复帧，保持顺序和样本权重。
- 重复帧各占独立时间位置，支持段内空白分隔相邻同符号目标；截断样本报错，本步不提交更新或覆盖检查点。
- 使用方式：`python3 -m alignlab train-runs runs.ndjson --width 2 --vocab 3 --workers 1 --chunk 4096 --save model.json`，详见 `README.md:25`。
- 指定 96,003 帧样本通过正常 CLI 完成一步：峰值 RSS **15.52 MiB**，低于 20 MiB。
- 与相同初始权重及非零动量的逐帧训练相比：损失误差 **0**，权重最大误差 **3.28e-11**，动量最大误差 **6.52e-10**。
- `make check` 全部 **31 项测试通过**；ASan/UBSan 检查通过。运行 `make bench-runs` 可复现预算验证。