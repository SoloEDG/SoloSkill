# adc-016 审计索引

- [工程容量与选题](capacity.md) · [写题前逐题去重](dedup.md) · [平台历史快照](platform-live.json) · [题目 TXT 连续性及索引](history-scan.json)
- [冻结清单](manifest.json) · [同一初始工程归档](baseline.tar.gz) · [原始工程验证](baseline.log) · [收尾全量复跑](verification-final.log) · [独立复验](baseline-review-final.md) · [复验原始日志](baseline-review-final.log)
- [验收状态与题面绑定](acceptance.json) · [题量版式预检](prompt-format.log) · [终端探测与预算范围](probe-decisions.md)
- [P5 独立复核 0-1 01–03](review-gen-a.md) · [P5 独立复核 0-1 04–06](review-gen-b.md) · [P5 独立复核 Feature 01–06](review-features.md)
- [P6 启动与结束记录](p6-run.log) · [P6 原始轨迹目录](p6/) · [P6 工具事件索引](p6-count-index.json) · [P6 独立复算 0-1 01–03](p6-review-gen-a.md) · [P6 独立复算 0-1 04–06](p6-review-gen-b.md) · [P6 独立复算 Feature 01–03](p6-review-features.md) · [P6 独立复算 Feature 04–06](p6-review-feature-b.md)
- [项目题材 TXT 原子追加及回读](topic-bank.log) · [两个 TXT 终态复核](bank-final.log)

每条 P6 轨迹下的 meta.json 绑定同一基线、全套题面及该题正文 SHA-256；trace.jsonl 保留求解器的真实返回，final.md 是求解器自述。独立复核的保留 ID 与排除原因见相应 P6 报告及 JSON。隔离工作副本内的实现仅用于研究验收。
