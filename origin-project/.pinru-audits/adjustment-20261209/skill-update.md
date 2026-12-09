# 出题技能同步修订

2026-12-09（Asia/Shanghai）。用户确认继续保留每题至少50次有效工具调用和有来源的性能/资源预算作为合格硬门槛。

修订文件：

- `/Users/cool/.agents/skills/game-media-frontend-prompts-high/SKILL.md`
- 同目录 `project-rules.md`、`prompt-rules.md`、`references/acceptance.md`

修订结果：工程基线、研究方向、成文候选题集、合格题集四状态分开；研究方向与撤回旧题均不计当前题量。写齐指定类别和数量之前，单题草稿留在项目外审计；当前根题面及TXT只接收完整成文题集。旧题保留历史TXT全文与撤回状态。写题前按核心目标检查本地TXT全状态、平台历史和同批方向；未知CLI参数失败不当作能力缺失证据。`acceptance.json` 将研究、当前任务、旧任务和合格数分列，未执行的P6为null。

验证：skill-creator quick_validate通过；`prompts.test.mjs`与`prompt-bank.test.mjs`共19项通过；独立只读情景复测确认上述状态、去重顺序和硬门槛无冲突。完整旧测试组另因缺少 `SKILL_TEST_NODE_MODULES` 指向含 TypeScript 与 Vue compiler-sfc 的依赖目录而未通过，失败集中于历史前端结构夹具，非此次规则文本的语义验证。

项目同步：007～010根目录旧题面已移入项目外历史审计；各自 `acceptance.json` 现为 `tasks=[]`、`researchGoals=15`、`historicalTasks=15`、`qualifiedCounts=0`，项目快照已重算。TXT仍1202条，其中目标60条为撤回状态。核对见 `after-skill-lifecycle-check.json`。
