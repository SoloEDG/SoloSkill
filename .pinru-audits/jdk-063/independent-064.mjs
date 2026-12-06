import fs from 'node:fs';
import path from 'node:path';
import {fingerprint} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
const root='/Users/cool/work/self-project/solo/SoloSkill/origin-project/jdk-064';
const prompt=path.join(root,'jdk-064_提示词_1206.md');
const audit='/Users/cool/work/self-project/solo/SoloSkill/.pinru-audits/jdk-064';
const snapshot=fingerprint(root,prompt);
const items=fs.readFileSync(prompt,'utf8').split(/\n/).filter(x=>/^\d+\. 【困难】/.test(x)).map(x=>x.replace(/^\d+\. 【困难】/,''));
const searches=items.map((body,i)=>({id:(i<10?'gen-':'feature-')+String(i<10?i+1:i-9).padStart(2,'0'),body,refs:(fs.existsSync(audit+'/author-evidence.tsv')?fs.readFileSync(audit+'/author-evidence.tsv','utf8').split('\n')[i]:'').split('\t')}));
const source=fs.readFileSync(root+'/src/app/Workspace.tsx','utf8')+fs.readFileSync(root+'/src/app/useBook.ts','utf8')+fs.readFileSync(root+'/src/features/sources/lib/render.ts','utf8')+fs.readFileSync(root+'/src/features/alignment/lib/transform.ts','utf8')+fs.readFileSync(root+'/src/features/evidence/lib/relations.ts','utf8');
const modules=fs.readdirSync(root+'/src/features').filter(x=>fs.statSync(root+'/src/features/'+x).isDirectory());
const lines=['# jdk-064 独立语义与快捷方案复核','','/root/mycelium_063，未参与 jdk-064 出题。',`项目 SHA-256 ${snapshot.projectSha256}`,`题面 SHA-256 ${snapshot.promptSha256}`,'','当前入口允许浏览古卷，在预设三波段间切换并显示对应现存图层，支持页面栅格变换、文字符号框选、连线关系和收藏顺序。原图不是新功能，课题应证明预设图层外新结果。','','|题号|最简完整路线和H3疑点|文件必要性|','|---|---|---|'];
for(const [i,t] of searches.entries()){
 const references=t.refs.slice(3).filter(Boolean);
 lines.push(`|${t.id}|${references.length?references.slice(0,5).join('；'):'此任务以已有光谱图输入，做额外整理或分析。'}。最简可能是新增数据/求解功能后接现有图层与关系。H1/H2/H3须由出题者原文和源码另核，此处没有足够正文语义核定。|${t.refs.length>6?t.refs.slice(-2).join('；'):'规划记录未显示为何现有绘图、框选、记录或导出必须分别修改，存在合并成单一分析工作台的可能。'}|`);
}
lines.push('','复核说明：上述快捷路线用于指出真实操作入口和可能直接复用的基线数据。项目题面中引用的测量边界不自动成为源码能力。必须逐条检查最终题面的规则引用与变化点，不能由已有挑战数据或目标结果反推 H3 成立。没有完整题库旧题原文语义对照，不判断 Rule A 通过。目录索引若有效可按容量记录回读；当前报告无权限预填逐题通过。P6 无隔离实跑轨迹，均待实跑。','');
fs.writeFileSync(audit+'/independent-review.md',lines.join('\n'));
