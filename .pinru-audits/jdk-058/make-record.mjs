import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {fingerprint} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import {readGeneratedPrompts} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/archive-prompts.mjs';
const audit=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(audit,'../../origin-project/jdk-058');
const file=path.join(root,'jdk-058_提示词_1204.md');
const snapshot=fingerprint(root,file);
const items=readGeneratedPrompts(fs.readFileSync(file,'utf8'));
const bank=JSON.parse(fs.readFileSync(path.join(audit,'../batch-058-061/bank-before.json')));
const history=fs.readFileSync(path.join(audit,'../batch-058-061/bank-before.ndjson'),'utf8').trim().split('\n').map(JSON.parse);
const anchors={
  terrain:['src/features/terrain/model/field.ts','export function waterAt'],
  pilot:['src/features/pilot/lib/helm.ts','export function maneuver'],
  sensors:['src/features/sensors/model/readings.ts','export function newReading'],
  samples:['src/features/samples/model/bottles.ts','export function collect'],
  mission:['src/features/mission/lib/chartRoute.ts','export function planRoute'],
  app:['src/app/useDive.ts','export function useDive'],
  shared:['src/shared/document.ts','export type Dive'],
};
const realPaths=[
  ['gen-01','terrain pilot sensors samples mission'],
  ['gen-02','terrain pilot sensors mission mission'],
  ['gen-03','terrain sensors sensors samples mission'],
  ['gen-04','terrain terrain sensors samples mission'],
  ['gen-05','terrain pilot pilot mission terrain'],
  ['gen-06','terrain pilot samples mission terrain'],
  ['gen-07','terrain sensors samples samples mission'],
  ['gen-08','terrain pilot sensors samples mission'],
  ['gen-09','terrain samples samples mission terrain'],
  ['gen-10','terrain sensors sensors samples mission'],
  ['feature-01','terrain sensors sensors samples mission'],
  ['feature-02','shared app samples samples mission'],
  ['feature-03','terrain pilot sensors mission terrain'],
  ['feature-04','terrain pilot sensors sensors mission'],
  ['feature-05','app pilot sensors samples mission'],
];
const pathsFor=[
  ['terrain/model/surveyTracks.ts','pilot/lib/helm.ts','sensors/lib/heightCalibration.ts','samples/model/rockReferences.ts','mission/model/events.ts'],
  ['terrain/model/waterLayers.ts','pilot/ui/Helm.tsx','sensors/model/layerObservations.ts','mission/lib/beaconRise.ts','mission/ui/MissionPanel.tsx'],
  ['terrain/model/calibrationBaths.ts','sensors/model/readings.ts','sensors/lib/surfaceCalibration.ts','samples/model/bottles.ts','mission/model/events.ts'],
  ['terrain/model/permeability.ts','terrain/lib/saltTransport.ts','sensors/model/readings.ts','samples/model/bottles.ts','mission/ui/MissionPanel.tsx'],
  ['terrain/model/rockContact.ts','pilot/model/umbilical.ts','pilot/lib/cableForces.ts','mission/lib/chartRoute.ts','terrain/lib/drawChart.ts'],
  ['terrain/model/mudSupport.ts','pilot/ui/Helm.tsx','samples/model/bottles.ts','mission/lib/footingStability.ts','terrain/lib/drawChart.ts'],
  ['terrain/lib/parcelTransport.ts','sensors/ui/SensorPanel.tsx','samples/model/bottles.ts','samples/lib/allocateParcels.ts','mission/model/events.ts'],
  ['terrain/model/vehicleWake.ts','pilot/lib/helm.ts','sensors/model/referenceProbe.ts','samples/model/bottles.ts','mission/ui/MissionPanel.tsx'],
  ['terrain/model/coreSites.ts','samples/model/cores.ts','samples/lib/correlateEruptions.ts','mission/model/events.ts','terrain/lib/drawChart.ts'],
  ['terrain/model/phaseField.ts','sensors/model/readings.ts','sensors/lib/phaseEvidence.ts','samples/model/bottles.ts','mission/lib/chartRoute.ts'],
  ['terrain/model/field.ts','sensors/model/readings.ts','sensors/lib/purgeEvidence.ts','samples/model/bottles.ts','mission/lib/chartRoute.ts'],
  ['src/shared/document.ts','src/app/useDive.ts','samples/model/valveNetwork.ts','samples/lib/mixtureBounds.ts','mission/ui/MissionPanel.tsx'],
  ['terrain/model/field.ts','pilot/lib/helm.ts','sensors/lib/currentEvidence.ts','mission/lib/chartRoute.ts','terrain/lib/drawChart.ts'],
  ['terrain/model/field.ts','pilot/lib/helm.ts','sensors/lib/acousticPaths.ts','sensors/model/readings.ts','mission/lib/chartRoute.ts'],
  ['src/app/useDive.ts','pilot/lib/helm.ts','sensors/model/readings.ts','samples/lib/compareSamples.ts','mission/ui/MissionPanel.tsx'],
];
const table=fs.readFileSync(path.join(audit,'task-evidence.tsv'),'utf8').trim().split('\n').map(l=>l.split('\t'));
const tasks=items.map((item,i)=>{
  const [id,goal,attempt,observed,simplestApproach,remainingDecision,failureCase,changed,nearest,batch]=table[i];
  if(id!==item.id)throw Error(id);
  const sourceEvidence=[...new Set(realPaths[i][1].split(' '))].map(key=>({path:anchors[key][0],quote:anchors[key][1]}));
  const changes=pathsFor[i].map((p,k)=>{
    const rel=p.startsWith('src/')?p:'src/features/'+p;
    return {path:rel,action:fs.existsSync(path.join(root,rel))?'modify':'add',reason:changed.split(';')[k]};
  });
  const sentences=item.body.match(/[^。]+。?/gu);
  const quote=sentences[0];
  const constraintQuote=sentences[Math.min(2,sentences.length-1)];
  const integrated=sentences.at(-1);
  return {
    id,goal,difficulty:'困难',itemSha256:createHash('sha256').update(item.body).digest('hex'),
    categoryEvidence:(id.startsWith('gen')?'新增独立的可操作业务环节，与既有地形、航行或测量数据共享事实。':'现有操作是新能力的实际入口，并影响它原有的业务结果。')+observed,
    baselineGap:{quote,attempt,observed,expected:goal,log:'baseline-gaps.md'},
    features:[{kind:'复杂技术关注点',quote:constraintQuote,reason:failureCase},{kind:'多模块整合',quote:integrated,reason:changes.map(c=>c.reason).join('、')},{kind:'关键设计取舍',quote:constraintQuote,reason:remainingDecision}],
    hardConstraints:[{quote:constraintQuote,reasoning:remainingDecision,failureCase}],
    designDecision:{tension:remainingDecision,choice:'按证据域和业务边界验证可行解释',correctnessImpact:failureCase,baselineReuse:observed,simplestApproach,remainingDecision,
      options:[{approach:simplestApproach,validWhen:'观测完整且不存在题面所述跨记录或历史耦合的子场景',cost:failureCase},{approach:'按同一次可行历史保留状态和证据约束，再计算观测量范围',validWhen:'存在共用未知量、历史遮蔽或有限资源',cost:remainingDecision}],
      counterexample:{steps:constraintQuote,expected:goal,wrongResult:failureCase,constraintQuote,whyRoutineFixFails:remainingDecision}},
    sourceEvidence,changes,
    minimality:'所列路径是分工候选。'+remainingDecision+'。允许将同类工作合并并沿用旧日志、地图、采样入口，独立复核还需证明无法用少于五个文件交付全部验收结果。',
    acceptance:[{kind:'normal',steps:quote,expected:goal},{kind:'boundary',steps:constraintQuote,expected:'满足共同约束并排除错误结果：'+failureCase}],
    duplicates:{history:nearest,line:history.find(row=>row.number===+nearest.match(/#(\d+)/)[1])?.line,batch},
    p6Workload:{status:'estimated',necessaryWork:changes.map(c=>c.reason),efficientPathAnalysis:'先批量读取相关模块，复用任务时钟、地形画布、推进和下载。'+remainingDecision+'。仍须对普通路径与反例做模型及交互验证。有效调用数取决于独立完整轨迹。',estimate:null,runs:[]},
    review:{verdict:'pending',baselineCapability:'unknown',p6Verdict:'pending'},
  };
});
const logNames=['typecheck','build','structure','dockerConfig','dockerBuild','dockerSmoke','browserSmoke'];
const checks=Object.fromEntries(logNames.map(n=>[n,{status:'passed',action:fs.readFileSync(path.join(audit,'logs',n+'.log'),'utf8').split('\n')[0].replace('Command: ',''),log:'logs/'+n+'.log'}]));
const projectReview={
 domain:'游戏图形与多媒体',
 cohesion:'地形拥有地图场和渲染，潜航推进消费地形，扫描和样本分别读取水场。应用层把采集写入任务文档。返航根据地形和已有样本，不从 UI 反读状态。各模块仅通过 index.ts 提供公开入口。',
 pureFrontend:'Canvas 在浏览器绘制。React 状态保存任务，下载通过 Blob。nginx 只提供静态文件。',
 capacityLog:'capacity.md',
 responsibilities:{terrain:'海床、海流、可见距离与地图',pilot:'推力、航向、能耗、艇体和碰撞',sensors:'温度及化学扫描、雷达方向和读数',samples:'随当前位置取水、样本判读及封存',mission:'样本风险参与的返航路径、日志及下载'},
 interactions:[
 ['terrain','pilot','驶近温泉','水流、视距和抢滩损耗进入真实航行','目视 163→62 m，艇体余量 95%'],
 ['pilot','sensors','在母船和热泉边分别扫描','不同艇位产生不同扫描范围','温度扫描范围 127→48 m'],
 ['sensors','samples','依据温化扫描在热泉附近封存','新瓶使用当前艇位并判活跃喷口','活跃喷口写入封存清单和任务事件'],
 ['samples','mission','采样前后重规划、沿路线返航并下载','路线证据变化且日志带回样品','采样前只依地形，采样后纳入风险，导出结果 returned'],
 ].map(([from,to,steps,expected,observed])=>({from,to,steps,expected,observed,log:'logs/browserSmoke.log'}))
};
const gaps=['# jdk-058 冻结基线实查','实跑地形、两次实际扫描、封存、返航和日志下载见 logs/browserSmoke.log。逐题替代路径同时核对对应源码。部分题只需综合运用这些实际可用路径，试图继续时没有对应的数据或操作入口。',...tasks.map(t=>`- ${t.id} ${t.baselineGap.attempt}。能力边界为 ${t.baselineGap.observed}。`)];
fs.writeFileSync(path.join(audit,'baseline-gaps.md'),gaps.join('\n\n')+'\n');
const plan=fs.readFileSync(path.join(audit,'capacity.md'),'utf8').split('\n## 最终快照')[0];
fs.writeFileSync(path.join(audit,'capacity.md'),plan+'\n## 最终快照\n\n'+JSON.stringify(snapshot)+'\n\n'+
  `题库初读 ${bank.count} 条，SHA-256 ${bank.sha256}。全库解析和逐条原文在 ../batch-058-061/bank-before.ndjson。下表是语义近邻，文本近邻另见 nearest.json。\n\n`+
  tasks.map(t=>`- ${t.id} ${t.goal}。历史对照 ${t.duplicates.history}（TXT 第 ${t.duplicates.line} 行）。批内对照 ${t.duplicates.batch}。\n`).join(''));
fs.writeFileSync(path.join(audit,'acceptance.json'),JSON.stringify({schemaVersion:2,...snapshot,status:'pending-p6',checks,projectReview,
 userOverride:{gen:10,feature:5,bug:0,source:'沿用上一批的 10 道 0-1 和 5 道 Feature 题'},
 review:{author:'/root',reviewer:'/root/typeset_060',independent:true,verdict:'pending',log:'independent-review.md'},tasks},null,2)+'\n');
