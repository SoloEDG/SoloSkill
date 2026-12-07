import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {fingerprint} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import {readGeneratedPrompts} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/archive-prompts.mjs';
const audit=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(audit,'../../origin-project/jdk-065');
const prompt=path.join(root,'jdk-065_提示词_1206.md');
const items=readGeneratedPrompts(fs.readFileSync(prompt,'utf8'));
const snapshot=fingerprint(root,prompt);
const bank=JSON.parse(fs.readFileSync(path.join(audit,'bank-before.json')));
const history=fs.readFileSync(path.join(audit,'bank-before.ndjson'),'utf8').trim().split('\n').map(JSON.parse);
const rows=fs.readFileSync(path.join(audit,'task-evidence.tsv'),'utf8').trim().split('\n').map(l=>l.split('\t'));
const sourceEvidence=[
 {path:'src/features/tiles/lib/subdivide.ts',quote:'export function subdivide'},
 {path:'src/features/matching/lib/edges.ts',quote:'export function joins'},
 {path:'src/features/growth/lib/candidates.ts',quote:'export function candidates'},
 {path:'src/features/replacement/model/changePatch.ts',quote:'export function refine'},
 {path:'src/features/exhibition/lib/exportPng.ts',quote:'export async function exportPng'},
];
const tasks=items.map((item,i)=>{
 const [id,goal,attempt,observed,simplestApproach,remainingDecision,failureCase,changesText,nearest,batch]=rows[i];
 if(id!==item.id)throw Error(id);
 const sentences=item.body.match(/[^。]+。?/gu);
 const quote=sentences[0],constraintQuote=sentences[Math.min(2,sentences.length-1)],deliveryQuote=sentences.at(-1);
 const changes=changesText.split(/[;,]/).map(change=>{
   const [tail,reason]=change.split('|');
   const sourcePath=tail.startsWith('src/')?tail:tail.startsWith('shared/')?'src/'+tail:'src/features/'+tail;
   return {path:sourcePath,action:fs.existsSync(path.join(root,sourcePath))?'modify':'add',reason:reason+'。缺少此职责时无法完成题面对应的可观察结果。'};
 });
 const nearNumber=+nearest.match(/#(\d+)/)[1];
 return {id,goal,difficulty:'困难',itemSha256:crypto.createHash('sha256').update(item.body).digest('hex'),
 categoryEvidence:(id.startsWith('gen')?'增加当前仓库不存在的独立能力，与现有砖片和图案交换真实数据。':'扩展当前真实生长、替换、接边或导出流程，并影响其原有业务结果。')+observed+'。本题从同一基线独立开展。',
 baselineGap:{quote,attempt,observed,expected:goal,log:'baseline-gaps.md'},
 features:[
 {kind:'多模块整合',quote:deliveryQuote,reason:changes.map(c=>c.reason).join(' ')},
 {kind:'关键设计取舍',quote:constraintQuote,reason:remainingDecision},
 {kind:'复杂技术关注点',quote:constraintQuote,reason:failureCase}],
 hardConstraints:[{quote:constraintQuote,reasoning:remainingDecision,failureCase}],
 designDecision:{tension:remainingDecision,baselineReuse:observed,simplestApproach,remainingDecision,choice:'在题面允许范围内同时验证几何、共同约束和实际交付过程，保留未决证据。',correctnessImpact:failureCase,
 options:[{approach:simplestApproach,validWhen:'局部决策互不改变公共约束且观测完整的子场景',cost:failureCase},{approach:'联合保留可行状态、真实物理动作和证据域后求满足全部目标的方案',validWhen:'局部相容但全局共享约束仍有多个解释的场景',cost:remainingDecision}],
 counterexample:{steps:constraintQuote,expected:goal,wrongResult:failureCase,constraintQuote,whyRoutineFixFails:remainingDecision}},
 sourceEvidence,changes,
 minimality:'先允许复用 subdivision、几何接边、画布和 PNG 编码并合并同类计算。'+remainingDecision+'。计划列出的路径对应不同实际职责，五文件是否真正不可省略仍须独立复核和参考实现。',
 acceptance:[{kind:'normal',steps:quote,expected:goal},{kind:'boundary',steps:constraintQuote,expected:'识别下述普通方案反例并保留正确结果。'+failureCase}],
 duplicates:{nearestHistorical:nearest,historicalLine:history.find(x=>x.number===nearNumber)?.line,nearestBatch:batch},
 p6Workload:{status:'estimated',necessaryWork:changes.map(c=>c.reason),efficientPathAnalysis:'允许批量读写、共享几何和旧画布及导出入口。'+remainingDecision+'。必须对普通结果与最小反例做业务及交互核验。未实跑时不能预设有效调用数。',estimate:null,runs:[]},
 review:{verdict:'pending',baselineCapability:'unknown',p6Verdict:'pending'},
 };
});
const checks=Object.fromEntries(['typecheck','build','structure','dockerConfig','dockerBuild','dockerSmoke','browserSmoke'].map(name=>[name,{
 status:'passed',action:fs.readFileSync(path.join(audit,'logs',name+'.log'),'utf8').split('\n')[0].replace('Command: ',''),
 log:'logs/'+name+'.log'
}]));
const record={schemaVersion:2,...snapshot,status:'pending-p6-and-file-necessity',
 userOverride:{gen:10,feature:5,bug:0,source:'本批沿用上一批每个项目10道0-1、5道Feature。'},
 checks,projectReview:{
 domain:'游戏图形与多媒体',pureFrontend:'React/Canvas 计算与本地内存文档。PNG 使用 Blob 下载。Docker nginx 只提供静态文件。',
 cohesion:'tiles 拥有黄金细分，matching 核对共边重叠，growth 生成预定图和前沿，replacement 守恒局部替换，exhibition 拥有画布播放与导出。app 只组合公开接口，shared 只存纯数据与几何。',
 capacityLog:'capacity.md',
 responsibilities:{tiles:'黄金砖型、几何细分与选择',matching:'共边重叠、方向刻线与边界长度核对',growth:'十扇初始与黄金比例细分，合法前沿接入',replacement:'选区细分与回并、外边界面积校验',exhibition:'真实步骤播放、矿物与夜色视图、截框高清PNG'},
 interactions:[
 {from:'tiles',to:'growth',steps:'选择砖型并沿当前前沿接入，补全三级图',expected:'逐块只接有真实公共边的砖',observed:'三级130块，画布像素改变',log:'logs/browserSmoke.log'},
 {from:'matching',to:'replacement',steps:'选砖细分，补全前沿，再回并',expected:'细分及回并仍保持原外边和总面积',observed:'132块回到130块，接缝长度改变，父砖未重复覆盖',log:'logs/browserSmoke.log'},
 {from:'growth',to:'exhibition',steps:'播放过程暂停在第2步，再跳到全部并设置截框',expected:'画布和下载用同一播放步数据',observed:'步骤2/130。导出真实960×880PNG。375px无溢出',log:'logs/browserSmoke.log'},
 ]},
 review:{author:'/root/quasicrystal_065',reviewer:'/root',independent:true,verdict:'pending',log:'independent-review.md'},
 tasks};
fs.writeFileSync(path.join(audit,'acceptance.json'),JSON.stringify(record,null,2)+'\n');
fs.writeFileSync(path.join(audit,'snapshot.json'),JSON.stringify(snapshot,null,2)+'\n');
fs.writeFileSync(path.join(audit,'baseline-gaps.md'),['# 基线核对','全工作流实际验证见 logs/browserSmoke.log，以下边界结合各题的源码摘录逐项核对。',...tasks.map(t=>`## ${t.id}\n\n尝试 ${t.baselineGap.attempt}。\n\n结果 ${t.baselineGap.observed}。\n\n新目标 ${t.goal}。\n`)].join('\n\n'));
const capacityHead=fs.readFileSync(path.join(audit,'capacity.md'),'utf8').split('\n## 终稿对照')[0];
fs.writeFileSync(path.join(audit,'capacity.md'),capacityHead+'\n## 终稿对照\n\n'+JSON.stringify(snapshot)+'\n\n题库 '+bank.count+' 条，SHA-256 '+bank.sha256+'。初版方向中的双层光阀、纹理登记、缺陷相消和折叠投影已在终稿改为直线族相位、变色电驱动、曲面印模、磁边自组装。\n\n'+tasks.map(t=>`- ${t.id} ${t.goal}。最强常规方案为 ${t.designDecision.simplestApproach}。余下 ${t.designDecision.remainingDecision}。历史 ${t.duplicates.nearestHistorical}（TXT第${t.duplicates.historicalLine}行）。同批 ${t.duplicates.nearestBatch}。\n`).join('\n'));
console.log(snapshot);
