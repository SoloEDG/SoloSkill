import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import { fingerprint } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import { readGeneratedPrompts } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/archive-prompts.mjs';
const audit=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(audit,'../../origin-project/jdk-063');
const prompt=path.join(root,'jdk-063_提示词_1206.md'),body=fs.readFileSync(prompt,'utf8');
const snapshot=fingerprint(root,prompt),items=readGeneratedPrompts(body);
const rows=fs.readFileSync(path.join(audit,'author-data.tsv'),'utf8').trim().split('\n').map(l=>l.split('\t'));
const bank=fs.readFileSync(path.join(audit,'logs/bank-before.ndjson'),'utf8').trim().split('\n').map(JSON.parse);
const sources=[
 ['src/features/soil/model/earth.ts','export function soilMoisture'],
 ['src/features/growth/model/edit.ts','export function editColony'],
 ['src/features/transport/lib/flux.ts','export function moveNutrients'],
 ['src/features/hazards/lib/exposure.ts','export function expose'],
 ['src/features/survival/model/goals.ts','export function evaluate'],
];
const baseline={
 gen:'地图只有二维格和三处固定碳源，增长用公有储粮、运输沿接种点最短深度同步回流。没有根伙伴、菌株比例、复杂生物化学、空中对象、三维成像或热电观测。',
 feature:'现有循环由固定气候、节点活性、有限碳回流与维持消耗组成，加固一次扣储粮、放弃直接丢内部存粮。没有主动压力、直径材料运输、水量反馈、同位素代谢或延迟封切。',
};
const tasks=items.map((item,i)=>{
 const [id,goal,simplest,remaining,failure,nearest,difference,sameBatch,paths,roles]=rows[i];
 if(id!==item.id)throw Error(id);
 const sentences=item.body.match(/[^。]+。?/gu),quote=sentences[0],constraint=sentences[Math.min(2,sentences.length-1)],last=sentences.at(-1);
 const changes=paths.split(',').map((p,k)=>{const rel=p.startsWith('shared/')?'src/'+p:'src/features/'+p;return{path:rel,action:fs.existsSync(path.join(root,rel))?'modify':'add',reason:roles.split(';')[k]};});
 const observed=baseline[id.startsWith('gen')?'gen':'feature'];
 return {
  id,goal,difficulty:'困难',itemSha256:createHash('sha256').update(item.body).digest('hex'),
  categoryEvidence:(id.startsWith('gen')?'新增独立的实验或生存机制。':'在当前真实生长、回流、环境或放弃链路上接入尚无的机制。')+observed,
  baselineGap:{quote,attempt:'生长并连接三处食源、推进到第42轮，检查干旱、修复、放弃、运输面板和下载记录；在相关源代码中查询本题领域输入和输出。',observed,expected:goal,log:'baseline-gaps.md'},
  sourceEvidence:sources.map(([path,quote])=>({path,quote})),
  features:[{kind:'多模块整合',quote:last,reason:roles.split(';').join('，')},{kind:'关键设计取舍',quote:constraint,reason:remaining},{kind:'复杂技术关注点',quote:constraint,reason:failure}],
  hardConstraints:[{quote:constraint,reasoning:remaining,failureCase:failure}],
  designDecision:{tension:remaining,baselineReuse:observed,simplestApproach:simplest,remainingDecision:remaining,choice:'保留同一真实运行中共享的物质、状态与可实现约束，再比较可行解释或计划。',correctnessImpact:failure,
   options:[{approach:simplest,validWhen:'没有题面所述反馈、共用资源或多解的局部子场景',cost:failure},{approach:'将相关物理状态和操作序列联合求解，按真实观测显示可行域',validWhen:'题面要求的反馈和共享资源同时存在',cost:remaining}],
   counterexample:{steps:constraint,expected:goal,wrongResult:failure,constraintQuote:constraint,whyRoutineFixFails:remaining}},
  changes,minimality:'列出的五处是职责候选。'+roles+'。允许复用原图、时钟、日志和普通储粮。需由独立复核继续确认 '+simplest+' 在 '+remaining+' 下是否足够，以及能否用少于五个业务文件完成。',
  acceptance:[{kind:'normal',steps:quote,expected:goal},{kind:'boundary',steps:constraint,expected:'共同约束下排除错误结果：'+failure}],
  duplicateReview:{historyNumber:+nearest,line:bank.find(r=>r.number===+nearest)?.line,difference,batch:sameBatch},
  p6Workload:{status:'estimated',necessaryWork:roles.split(';'),efficientPathAnalysis:'允许一次读取有关源码、批量编辑并复用既有渲染和导出，'+remaining+' 仍要在正常与反例中做端到端验证。没有逐题完整运行轨迹，工作量不折算为有效调用数。',estimate:null,runs:[]},
  review:{verdict:'pending',baselineCapability:'unknown',difficultyGates:{H1:null,H2:null,H3:null},actualDifficulty:null,featureKinds:[],necessaryFiles:[],simpleSolutionSuffices:null,p6Verdict:'pending'},
 };
});
const required=['typecheck','build','structure','dockerConfig','dockerBuild','dockerSmoke','browserSmoke'];
const checks=Object.fromEntries(required.map(k=>{const text=fs.readFileSync(path.join(audit,'logs',k+'.log'),'utf8');if(!text.includes('Exit: 0'))throw Error(k);return[k,{status:'passed',action:text.split('\n')[0].replace('Command: ',''),log:'logs/'+k+'.log'}];}));
const projectReview={domain:'游戏图形与多媒体',pureFrontend:'React 状态驱动 Canvas 地图、节点和移动养分，JSON 下载使用 Blob，nginx 容器只托管静态构建。',cohesion:'土壤拥有固定地形和底图，growth 拥有编辑与连通，transport 拥有质量和通量，hazards 拥有环境损伤，survival 拥有目标与记录。app 仅按公开入口编排每轮顺序。五模块没有跨目录私有导入和循环。',capacityLog:'capacity.md',responsibilities:{soil:'岩石、干燥带、污染区、食物与地形画布',growth:'生长、加固、放弃和菌丝连通性',transport:'有限食物提取、边通量、回流与养分核对',hazards:'气候预报、失水及污染造成的损伤和断路',survival:'同时连接三食源、送回25g及活过24轮的目标与下载记录'},interactions:[
 ['soil','growth','点击岩石被拒，再生长四格到腐叶袋','菌丝只能相邻生长并扣除真实储粮','五节点连通，储粮由14变为10.8g'],
 ['growth','transport','连接食源并推进15轮','有限食物逐段回流','已提取22.5g，回流13.8g，储粮23.43g'],
 ['hazards','growth','建干燥带两节点，仅一段加固，推进到28轮','普通段断开，加固段保住，并可修复','普通段健康0，加固段0.9，修复恢复连通'],
 ['transport','survival','继续连接三食源，推进并下载','达到三食源和25g回流，完成目标，导出同一状态','第42轮 won，累计回流25.3g，质量方程误差小于1e-7'],
 ].map(([from,to,steps,expected,observed])=>({from,to,steps,expected,observed,log:'logs/browserSmoke.log'}))};
const gaps=['# jdk-063 基线核对','容器浏览器实际完成接种、三食源连接、有限回流、干旱损伤、修复、放弃和目标达成，日志在 logs/browserSmoke.log。以下目标结合这些实际入口并核对源码，基线都没有对应的领域状态和输出。',...tasks.map(t=>'- '+t.id+' '+t.goal+'。'+t.baselineGap.observed)];
fs.writeFileSync(path.join(audit,'baseline-gaps.md'),gaps.join('\n\n')+'\n');
const cap=fs.readFileSync(path.join(audit,'capacity.md'),'utf8').split('\n## 最终绑定')[0];
fs.writeFileSync(path.join(audit,'capacity.md'),cap+'\n## 最终绑定\n\n'+JSON.stringify(snapshot)+'\n\n'+tasks.map(t=>'- '+t.id+' '+t.goal+'。历史 #'+t.duplicateReview.historyNumber+'（TXT第'+t.duplicateReview.line+'行）'+t.duplicateReview.difference+'。同批 '+t.duplicateReview.batch).join('\n')+'\n');
fs.writeFileSync(path.join(audit,'acceptance.json'),JSON.stringify({schemaVersion:2,...snapshot,status:'pending-p6-and-independent-review',checks,projectReview,userOverride:{gen:10,feature:5,bug:0,source:'沿用上一批10道0-1、5道Feature，用户本次要求新五项目。'},review:{author:'/root/mycelium_063',reviewer:'pending independent reviewer',independent:false,verdict:'pending',log:'independent-review.md'},tasks},null,2)+'\n');
fs.writeFileSync(path.join(audit,'snapshot.json'),JSON.stringify(snapshot,null,2)+'\n');
fs.writeFileSync(path.join(audit,'rule-a.md'),'# jdk-063 规则 A 作者核对\n\n完整827条题库原文索引见 logs/bank-before.ndjson，词组近邻和正文见 neighbors.json。对近邻回读后按操作与交付结果比对，不能用零关键词命中证明独特性。\n\n'+tasks.map(t=>'## '+t.id+'\n\n历史 #'+t.duplicateReview.historyNumber+' 第'+t.duplicateReview.line+'行。'+t.duplicateReview.difference+'。同批 '+t.duplicateReview.batch+'。').join('\n\n')+'\n\n特别核对旧 #774 的分叉水团双取样。本批 feature-04 改为组织同位素和呼吸气的代谢分馏反演，已送达量不是组织吸收量；旧题满足质量分配不能回答组织里哪种来源被优先同化。feature-05 回收旧支存粮涉及主动吸回、截止封切和活网竞争，旧题截取自然水流不涉及删除承载网络。\n');
console.log(snapshot);
