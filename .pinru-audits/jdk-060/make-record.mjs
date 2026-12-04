import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { fingerprint } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import { categories, parsePrompts } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-format.mjs';
const audit=path.dirname(fileURLToPath(import.meta.url));
const project=path.resolve(audit,'../../origin-project/jdk-060');
const prompt=path.join(project,'jdk-060_提示词_1204.md');
const sha=fingerprint(project,prompt);
const body=fs.readFileSync(prompt,'utf8');
const { items, errors }=parsePrompts(body,categories.map((c,i)=>({...c,count:[10,5,0][i]})));
if(errors.length) throw Error(errors.join('; '));
const rows=fs.readFileSync(path.join(audit,'author-evidence.tsv'),'utf8').trim().split('\n').map(row=>row.split('\t'));
if(rows.length!==items.length) throw Error('Incomplete author evidence');
const checks=Object.fromEntries([
 ['typecheck','npm run typecheck'],
 ['build','npm run build'],
 ['structure','node check-cohesion.mjs .'],
 ['dockerConfig','docker compose -p jdk-060-audit config'],
 ['dockerBuild','docker compose -p jdk-060-audit build'],
 ['dockerSmoke','docker compose up/ps/port and HTTP asset/fallback checks'],
 ['browserSmoke','node browser.mjs http://127.0.0.1:8060'],
].map(([key,action])=>{
  const log=`logs/${key}.log`;
  return [key,{status:/^Exit: 0$/mu.test(fs.readFileSync(path.join(audit,log),'utf8'))?'passed':'pending',action,log}];
}));
const responsibilities={inventory:'分配唯一实物字块、库存和已在版状态',layout:'把实物占有及方向转换为可逆版位操作',press:'压力分级、镜像成印、纸面展示与试压',clues:'按实际印痕的清晰、方向、位置和内容判谜',progress:'开关、过关样张收藏及本地重载'};
const interactions=[
 ['inventory','layout','选落和雨分别填入第三、第四版位','已入版实体不可重复取走','库存由10枚降至8枚且两块禁用'],
 ['layout','press','交换第2、3位再压印，恢复顺序后顺转第2位','纸面按镜像顺序看到反向字形','纸面出现雨开落门，恢复后第3字为 270°'],
 ['press','clues','把同一短句分别按压力0、100、60压印','浅墨、洇墨被拒，合格接触通过','日志记录浅/洇失败，60通过'],
 ['clues','progress','首关验印成功后拆版，重用门字走完后续关卡并刷新','进度因实印解锁，馆藏可找回','三次验印成功，刷新后样张可读'],
];
const sourceEvidenceByFeature={
 inventory:{path:'src/features/inventory/model/case.ts',quote:'export const sorts: readonly Sort[] = drawers.flat().map((glyph, i) => ({'},
 layout:{path:'src/features/layout/model/plate.ts',quote:'if (item || plate.some(entry => entry?.sortId === command.sortId)'},
 press:{path:'src/features/press/model/impression.ts',quote:'const marks = Array.from(plate).reverse().map((placement, index) => {'},
 clues:{path:'src/features/clues/lib/readProof.ts',quote:"const phrase = sheet.marks.map(mark => mark?.glyph).join('');"},
 progress:{path:'src/features/progress/lib/archive.ts',quote:'return Array.isArray(parsed) ? parsed.filter((item): item is Milestone =>'},
};
const tasks=rows.map((r,i)=>{
 const [id,goal,attempt,observed,simplestApproach,remainingDecision,steps,expected,wrongResult,normal,positions,changesText]=r;
 const item=items[i];
 if(id!==item.id) throw Error('misaligned record '+id);
 const sentences=item.body.match(/[^。！？]+[。！？]?/gu);
 const [h1Pos,h2Pos,h3Pos]=positions.split(',').map(Number);
 function quote(position){
  const v=sentences[Math.min(position-1,sentences.length-1)]?.trim();
  if(!v) throw Error('empty quote '+id);
  return v;
 }
 const changes=changesText.split('|').map(pair=>{
  const [source,reason]=pair.split(':');
  const file='src/features/'+source;
  return {path:file,reason,action:fs.existsSync(path.join(project,file))?'modify':'add'};
 });
 const sourceEvidence=[...new Set(changes.map(change=>change.path.split('/')[2]))].map(p=>sourceEvidenceByFeature[p]);
 const baselineReuse='复用库存唯一标识、版位控制、当前压印及可以关联到通关样张的入口。'+observed;
 return {
   id,goal,difficulty:'困难',draftLabel:'困难',itemSha256:crypto.createHash('sha256').update(item.body).digest('hex'),
   categoryEvidence:(id.startsWith('feature')?'原工作流扩展。':'基线外的完整功能。')+observed+'。从当前冻结版起步。',
   baselineGap:{quote:quote(1),attempt,observed,expected,log:'baseline-gaps.md'},
   features:[
    {kind:'多模块整合',quote:quote(h2Pos),reason:changes.slice(0,4).map(c=>c.reason).join('。')+'。'},
    {kind:'关键设计取舍',quote:quote(h3Pos),reason:remainingDecision+'。'},
    {kind:'复杂技术关注点',quote:quote(h1Pos),reason:steps+'。'+expected+'。'},
   ],
   hardConstraints:[{quote:quote(h1Pos),reasoning:remainingDecision,failureCase:steps+'。'+wrongResult}],
   designDecision:{
    baselineReuse,simplestApproach,remainingDecision,tension:steps+'。'+remainingDecision,choice:remainingDecision,correctnessImpact:expected,
    options:[
     {approach:simplestApproach,validWhen:'普通单纸、单个约束独立时可直接采用。',cost:wrongResult},
     {approach:remainingDecision,validWhen:'题面复现 '+steps+' 的联合场景。',cost:'要明确联动状态、失败证据及与纸上可见结果的关联。'}
    ],
    counterexample:{steps,expected,wrongResult,constraintQuote:quote(h3Pos),whyRoutineFixFails:remainingDecision+'。局部检查时会产生的错误为 '+wrongResult+'。'}
   },
   sourceEvidence,changes,
   minimality:'作者拟议的实质边界见 changes。合并一套新独立界面及求解器仍需接回实体版位、实印纸面和验印或馆藏业务，否则正常及联合失败用例无法同时跑通。共享数据和旧画布可复用。下限与逐文件不可省略性待独立检验。',
   p6Workload:{status:'estimated',necessaryWork:changes.map(r=>r.reason),efficientPathAnalysis:'批量阅读现有版位、压印、验闸和收藏入口，并共用现成 UI 与文档结构，一次运行正常和边界验收。'+remainingDecision+'。没有实际轨迹可证明调用次数。',estimate:null,runs:[]},
   acceptance:[{kind:'normal',steps:normal,expected},{kind:'boundary',steps,expected}],
   review:{verdict:'pending',baselineCapability:'unknown',simpleSolutionSuffices:null,p6Verdict:'pending',p6Analysis:'没有可独立审计的解题轨迹。'}
 };
});
const record={
 schemaVersion:2,...sha,status:'pending-independent-p6',checks,userOverride:{gen:10,feature:5,bug:0,source:'沿用前批交付题量，本轮每项目 10 生成、5 迭代'},
 projectReview:{domain:'游戏图形与多媒体',pureFrontend:'排版镜像、字块和验印都在客户端执行，馆藏通过 localStorage 实现。Nginx 仅托管 Vite 构建产物。',cohesion:'功能通过公开入口挂载。共享层只有文档及命令，运行时由 app 路由跨模块数据。',capacityLog:'capacity.md',responsibilities,interactions:interactions.map(([from,to,steps,expected,observed])=>({from,to,steps,expected,observed,log:'logs/browserSmoke.log'}))},
 review:{author:'/root/typeset_060',reviewer:null,independent:false,verdict:'pending',log:'independent-review.md'},
 promptBank:{beforeCount:767,beforeSha256:'ccd1faba88de55b17d4b6c22a277203b305c08d7d252a200587922a649d9644b',semanticAuthorPrecheck:'rule-a.md'},
 tasks,
};
fs.writeFileSync(path.join(audit,'acceptance.json'),JSON.stringify(record,null,2)+'\n');
fs.writeFileSync(path.join(audit,'snapshot.json'),JSON.stringify(sha,null,2)+'\n');
fs.writeFileSync(path.join(audit,'baseline-gaps.md'),'# 冻结基线功能实查\n\n'+
 '以原项目容器实际完成库存、摇动及取舍字、变压墨、样张验印和重开馆藏这些最接近的旧操作。原始浏览器轨迹见 logs/browserSmoke.log。再沿会话 reducer、五模块公开入口及下列源文件核对其退出点。\n\n'+
 tasks.map(t=>`- ${t.id} ${t.baselineGap.attempt}。基线结果为${t.baselineGap.observed}。新结果是${t.baselineGap.expected}。`).join('\n')+'\n');
console.log(sha,items.length,Object.values(checks).map(c=>c.status));
