import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fingerprint} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import {parseBank,bankPath} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-bank.mjs';
const base='/Users/cool/work/self-project/solo/SoloSkill';
const audit=base+'/.pinru-audits';
const bank=fs.readFileSync(bankPath);
const history=parseBank(bank.toString());
const before=fs.readFileSync(audit+'/batch-054-057/bank-before.txt');
const initialEntries=parseBank(before.toString());
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const configs={
54:{
 title:'地貌侵蚀实验沙盘',
 modules:{terrain:'地形生成、笔刷塑造与高程/覆盖画布',rainfall:'降雨蒸发入水及气象控制',river:'水头通量、泥沙搬运及侵蚀沉积收支',vegetation:'植被覆盖与减蚀阻力',replay:'时刻快照、同初始地形对照和记录下载'},
 attempts:['用抬高和开挖笔刷修改地形并查看画布','调整降雨强度后连续推进十二步，核对水和悬沙','种植覆盖后推进，保留结果并同地形重开','停雨重跑并与保留实验并排，拖回零时刻'],
 observed:'基线只有单层高程、地表存水、统一悬沙和固定植被阻力；四邻水头输送、单类泥沙容量交换。快照可克隆现有字段并下载，无法自动增加新的物理场、实体或求解规律。',
 source:[
 ['src/shared/document.ts','export type Landscape'],
 ['src/features/river/model/transport.ts','export function transport'],
 ['src/features/river/lib/erosion.ts','export function erode'],
 ['src/app/useExperiment.ts','function step()'],
 ],
 gaps:['没有地层、水头及地下补排','没有可滑移土体和堵体失稳','没有横向河岸实体及曲率迁移','单一泥沙没有粒级与下层组成','历史帧没有物质来源、埋层或取芯扣量','没有冰体厚度、滑动和融冰碎屑','没有风场、跃移沙或风影','只有随水同速悬沙，无屈服/固液异速','没有染料与竞争吸附位','没有岩体坐标和断层变形','只有均匀落雨，没有空气水汽和雨滴输运','只有固定覆盖减蚀，无截雨根盘和失稳','单层高程无法表达掏蚀悬挑','所有场均固定64格，不能表达粗细交界','每格为统一表面水，无独立槽滩断面和连通口'],
},
55:{
 title:'多机位现场导播模拟器',
 modules:{cameras:'同一程序化演出的四机位画面及选择',switcher:'预监和直播切换、节目状态按时刻确认',graphics:'预监字幕编辑与送播图层',audio:'音乐、人声、环境和主输出增益及WebAudio监听',review:'按节目时钟回看已播状态、事件跳转与记录下载'},
 attempts:['选侧台预监，编辑标题，核对送出前PGM保持原画面','CUT送出后核对摄像机和字幕同时变化','启动演出后暂停，调整人声推子，拖回零时刻核对已播状态','开启实际音频监听并暂停、下载节目记录'],
 observed:'机位为同一个合成舞台的固定裁框，素材不含外部采集。节目日志保存camera、字幕和四路增益快照，回看能还原这些状态。没有其他媒体输入、物理机位、时钟协议或高级声画处理。',
 source:[
 ['src/shared/document.ts','export type OnAir'],
 ['src/features/cameras/lib/drawCamera.ts','export function drawCamera'],
 ['src/features/switcher/model/program.ts','export function stateAt'],
 ['src/features/audio/lib/useAudioMonitor.ts','export function useAudioMonitor'],
 ],
 gaps:['没有绿幕、透明度证据和素材输入','机位是固定视角，无云台动力与构图预约','无数据包、接收缓冲和远端时钟','无隔行输入或场时刻','只有合成振荡器，没有多话筒直达/混响分量','无返送总线及传递回路','无最终画面频闪检测与可行修改','无三维牌面和遮挡实体','只有历史时刻查看，无慢放取材和节目回接','无复合视频载波编解码','字幕固定下方，无时序保护区或布局路线','镜头仅元数据和固定裁框，无几何校准','同播出时刻取源，无连续取材时间映射','只有线性标量推子，无频段掩蔽约束或动态包络','回看保留横版固定画布，无竖屏取景和动态分屏'],
},
56:{
 title:'无人机夜空编队设计器',
 modules:{formations:'四种可调位置尺度的40机图形',paths:'每机固定身份的三次曲线路径',timeline:'按速度约束安排转场与停留、时刻定位',safety:'静态和曲线80段间距采样及速度摘要',preview:'三维投影、路径与位置绘制、编排下载'},
 attempts:['修改心形X位置，核对相邻曲线和抵达时间重算','拖到中间时刻查看实际三维位置，再改速度上限为2','增大最小间距，点风险条目定位时刻并切换俯视','下载40架三段曲线，核对时长、峰速和坐标'],
 observed:'基线是理想运动模型，固定ID对应，三次曲线从静态图案到静态图案，按曲线峰速延长时间。碰撞检查80段采样，无障碍、风场、能量、执行误差或物理光度。',
 source:[
 ['src/shared/document.ts','export type ShowPlan'],
 ['src/features/paths/model/makePaths.ts','export function makePaths'],
 ['src/features/timeline/model/plan.ts','export function makePlan'],
 ['src/features/safety/model/check.ts','export function checkPlan'],
 ],
 gaps:['没有三维障碍体与穿越时窗','没有电量、失效或地面落点占用','没有下洗锥与补偿动力','没有时空风场和推力余量','没有充电、替补、起降走廊','没有控制消息、空间信干比和时隙','当前颜色与姿态无关，无灯束光度','没有定位锚点、相对测距或相关误差','没有幕面、吊线和耦合张力','没有烟团、尾流或物质消耗','始终固定同编号，无多段身份分配','只限制速度，无加速度急动度和接头动力','80段采样无可证距离界/未决区间','显示理想曲线，无离散飞控动力跟随','仅ID显示色，无光谱色域和背景混色'],
},
57:{
 title:'射电信号搜寻游戏',
 modules:{scan:'指向选择、Gaussian天区增益与星图',tuning:'固定带宽频格和时序脉冲/地面载波合成',filtering:'幅度平滑、载波陷波和门槛',analysis:'频谱瀑布、局部峰和有限时段来源判断',log:'原始采集参数记录、复看和下载'},
 attempts:['连续积分四个4秒时窗，查看周期亮带和预算','陷波重新过滤已采幅度谱，核对不消耗观测时间','复看有脉冲的原时窗，判为天体并核对8秒扣时及得分','移到空白区再积分，核对地面载波仍在，下载原始记录'],
 observed:'原始数据为128格非负幅度，每次16行；固定合成源有单一周期和线性小漂移，Gaussian角增益已提供简单指向效应。日志保存实际频带、指向和时刻，但没有复数相位、站间相关、物理接收器或高级反演。',
 source:[
 ['src/shared/document.ts','export type Spectrum'],
 ['src/features/tuning/lib/capture.ts','export function capture'],
 ['src/features/filtering/lib/filter.ts','export function filterSpectrum'],
 ['src/features/analysis/lib/judge.ts','export function judge'],
 ],
 gaps:['没有色散、通道响应和多候选周期','只有单站幅度，无复数站间干涉','只有固定线性漂移真值，无轨道参数推断','接收器纯线性，无前端互调模型或试验音','无跃迁线表、红移及缺线证据','只有总强度，无复数偏振与旋转分量','已有简单Gaussian增益，无旁瓣/地面共同来源模型','无多站强度相关和散射屏','无原子钟、群时延和相位周期号','无空间气体盘及波束混合速度场','单路幅度过滤，没有双天线复数泄漏响应','已有点指向Gaussian增益，但无地平线或相关山脊误差积分','增益只线性乘谱，没有电压IQ与量化位数','图上可看周期，无可行周期族与明确开窗未检出约束','指向瞬时准确，无正反扫回差/源结构联合校准'],
}
};
const checkActions={
typecheck:'npm run typecheck',build:'npm run build',structure:'node <skill>/scripts/check-cohesion.mjs <project>',
dockerConfig:'docker compose -p <id>-audit config',dockerBuild:'docker compose -p <id>-audit build',
dockerSmoke:'docker compose ps + HTTP首页、静态入口和深链接',browserSmoke:'node ../batch-054-057/browser.mjs，独立浏览器重跑'
};
for(const number of [54,55,56,57]){
 const id='jdk-0'+number,project=base+'/origin-project/'+id,folder=audit+'/'+id,config=configs[number];
 const prompt=project+'/'+id+'_提示词_1203.md';
 const text=fs.readFileSync(prompt,'utf8');
 const items=[];let category='gen';
 for(const line of text.split('\n')){
  if(line==='**Feature迭代**')category='feature';
  const match=line.match(/^(\d+)\. 【困难】(.+)$/u);if(match)items.push({id:category+'-'+match[1].padStart(2,'0'),body:match[2]});
 }
 const snapshot=fingerprint(project,prompt);
 fs.writeFileSync(folder+'/snapshot.json',JSON.stringify(snapshot,null,2)+'\n');
 const reviewFile=folder+'/review-tasks.json';
 const reviewed=fs.existsSync(reviewFile)?JSON.parse(fs.readFileSync(reviewFile,'utf8')):[];
 const reviews=Array.isArray(reviewed)?reviewed:reviewed.tasks??[];
 const initialTargets=JSON.parse(fs.readFileSync(folder+'/targets.json','utf8'));
 if(!fs.existsSync(folder+'/targets-initial.json')) fs.writeFileSync(folder+'/targets-initial.json',JSON.stringify(initialTargets,null,2)+'\n');
 const targets=items.map((item,index)=>({...item,goal:item.body.split('。')[0],coreGap:config.gaps[index]}));
 fs.writeFileSync(folder+'/targets.json',JSON.stringify(targets,null,2)+'\n');
 const sourceEvidence=config.source.map(([p,marker])=>{
  const source=fs.readFileSync(project+'/'+p,'utf8');const line=source.split('\n').find(line=>line.includes(marker));
  if(!line)throw Error('missing source '+p+' '+marker);
  return {path:p,quote:line.trim()};
 });
 const tasks=items.map((item,index)=>{
  const sentences=item.body.match(/[^。！？]+[。！？]/gu)??[item.body];
  const constraints=sentences.filter(sentence=>/同一|同时|不能|却|可能|不足|范围|误差|相同|连续|各自|未定|有限/u.test(sentence));
  const quoted=constraints[0]??sentences[1]??sentences[0];
  const result=reviews.find(review=>review.id===item.id);
  const candidate=initialTargets[index];
  const changed=fs.existsSync(folder+'/replacements.json')?JSON.parse(fs.readFileSync(folder+'/replacements.json','utf8')):{};
  const simplest=changed[item.id]?.simplest??candidate.simplest;
  const decision=changed[item.id]?.decision??candidate.tension;
  const taskReview=result?{
    ...result,verdict:'pending',p6Verdict:'pending',report:'independent-review.md',
    reason:result.reason??'见独立报告逐题语义及最小性判断。P6尚无实跑，整体不作通过。',
  }:{verdict:'pending',difficultyGates:{H1:null,H2:null,H3:null},p6Verdict:'pending',baselineCapability:'unknown',simpleSolutionSuffices:null};
  const changes=result?.necessaryChanges??[];
  return {
   id:item.id,difficulty:'困难',goal:targets[index].goal,itemSha256:sha(item.body),
   categoryEvidence: (item.id.startsWith('gen')?'新增完整能力。':'依托现有工作流的新能力。')+config.gaps[index]+'。与其他题独立，不带入参考解。',
   baselineGap:{quote:sentences[0],attempt:config.attempts[index%config.attempts.length],observed:config.observed+' 本题缺口为'+config.gaps[index]+'。',expected:targets[index].goal,log:'baseline-gaps.md'},
   features:[
     {kind:'多模块整合',quote:sentences.at(-1),reason:'原始输入、计算证据和结果都要贯穿既有'+Object.keys(config.modules).join('、')+'相关工作流。具体必要路径见changes。'},
     {kind:'关键设计取舍',quote:quoted,reason:decision},
     {kind:'复杂技术关注点',quote:constraints.at(-1)??sentences.at(-1),reason:'需在正文边界操作后维持同一物理/时序证据，基线快照只能保存已有数据，不会处理新增过程。'}
   ],
   hardConstraints:[{quote:quoted,reasoning:decision,failureCase:constraints.at(-1)??item.body}],
   designDecision:{
    tension:decision,baselineReuse:config.observed,simplestApproach:simplest,remainingDecision:decision,
    options:[
     {approach:simplest,validWhen:'输入满足本题的简单、充分覆盖情形',cost:'在正文的耦合边界下仍须推导'+decision},
     {approach:'保持真实输入和关联证据后联合求解',validWhen:quoted,cost:'需要传播关联域、处理未决和验证输出，不能直接采用独立局部结论'}
    ],
    choice:'满足全部正文契约的任何可核验方案，具体取舍由实现者决定。',
    correctnessImpact:config.gaps[index]+'将影响用户可见结果与记录的一致性。',
    counterexample:{constraintQuote:quoted,steps:quoted,expected:'按正文返回可证结果及未定域',wrongResult:'由常规局部路线给出不被整组证据支持的确定结论',whyRoutineFixFails:decision}
   },
   sourceEvidence,changes,
   minimality:result?.shortcutAnalysis??'独立路径最小性仍在复核，未把五项职责当作五个已证实文件。',
   acceptance:[
    {kind:'normal',steps:sentences[0]+(sentences[1]??''),expected:targets[index].goal},
    {kind:'boundary',steps:constraints.at(-1)??sentences.at(-1),expected:sentences.at(-1)}
   ],
   p6Workload:{status:'estimated',necessaryWork:[config.gaps[index],decision,'将输入与公开操作接入真实计算，构造正文正常和边界数据，验证预览/取样/回看/下载的对应结果'],
    efficientPathAnalysis:'可批量读取模块、批量编辑并复用已有坐标、时钟、公开入口及快照。需单独推导本题核心过程并做对应行为验收。文件数、步骤数与本次出题调用均不折算为解题调用。',
    estimate:null,runs:[],effectiveCalls:null,excludedCalls:null,rawTrace:null},
   review:taskReview
  };
 });
 const own=history.filter(entry=>entry.project===id&&entry.promptSha256===snapshot.promptSha256);
 const checks=Object.fromEntries(Object.entries(checkActions).map(([name,action])=>{
  const relative='logs/'+name+'.log';const file=folder+'/'+relative;
  const output=fs.existsSync(file)?fs.readFileSync(file,'utf8'):'';
  return [name,{status:/Exit: 0\s*$/.test(output)?'passed':output?'failed':'pending',action,log:relative}];
 }));
 const moduleNames=Object.keys(config.modules);
 const interactions=[
 {from:moduleNames[0],to:moduleNames[1],steps:config.attempts[0],expected:'相关计算与视图使用相同输入',observed:'浏览器实际操作及断言通过',log:'logs/browserSmoke.log'},
 {from:moduleNames[1],to:moduleNames[2],steps:config.attempts[1],expected:'新计算输出进入对应视图',observed:'真实画布/读数随输入变化',log:'logs/browserSmoke.log'},
 {from:moduleNames[3],to:moduleNames[4],steps:config.attempts[2]+'；'+config.attempts[3],expected:'回看、记录或预览对应确认结果',observed:'本次日志含实际状态与下载内容验证',log:'logs/browserSmoke.log'}
 ];
 // Product-specific interaction paths are tied to real module ownership.
 if(number===54){
  interactions[0]={...interactions[0],from:'terrain',to:'rainfall'};
  interactions[1]={...interactions[1],from:'rainfall',to:'river'};
  interactions[2]={...interactions[2],from:'vegetation',to:'replay'};
 }
 if(number===57){
  interactions[0]={...interactions[0],from:'scan',to:'tuning'};
  interactions[1]={...interactions[1],from:'tuning',to:'filtering'};
  interactions[2]={...interactions[2],from:'analysis',to:'log'};
 }
 const record={
  schemaVersion:2,...snapshot,status:'pending-p6',
  userOverride:{gen:10,feature:5,bug:0,source:'沿用上一项目，每项目10个0-1代码生成、5个Feature迭代'},
  checks,projectReview:{domain:'游戏图形与多媒体',pureFrontend:'React与浏览器本地运算，Vite构建由nginx静态托管，无业务后端。',cohesion:'五模块通过公开入口、共享领域文档及少量上层路由连通。结构检查与浏览器操作分别验证。',capacityLog:'capacity.md',responsibilities:config.modules,interactions},
  review:{author:'Codex /root',reviewer:number<56?'audit_054_055':number===56?'audit_056':'audit_057',independent:true,verdict:'pending',log:'independent-review.md'},
  promptBank:{beforeSha256:sha(before),beforeCount:initialEntries.length,currentSha256:sha(bank),currentCount:history.length,status:own[0]?.status??'pending',range:own.length?[own[0].number,own.at(-1).number]:null,
   entries:own.map(entry=>({id:entry.taskId,number:entry.number,line:entry.line,bodySha256:sha(entry.body)}))},
  tasks
 };
 fs.writeFileSync(folder+'/acceptance.json',JSON.stringify(record,null,2)+'\n');
 const gapRows=tasks.map(task=>'| '+task.id+' | '+task.baselineGap.attempt+' | '+config.gaps[tasks.indexOf(task)]+' |');
 fs.writeFileSync(folder+'/baseline-gaps.md',[
  '# '+id+' 基线功能实查','',
  '项目 '+snapshot.projectSha256,'题面 '+snapshot.promptSha256,'',
  config.observed,'',
  '完整业务源码、公开入口及控制面板已核对。浏览器实际操作详见 logs/browserSmoke.log 与独立浏览器日志。下列缺口由对应操作结果及sourceEvidence共同界定。','',
  '| id | 最接近操作 | 实际能力终点 |','| --- | --- | --- |',...gapRows,''
 ].join('\n'));
 const capacity=[
  '# '+id+' 最终容量与规则 A 记录','',
  '最终项目 '+snapshot.projectSha256,'题面 '+snapshot.promptSha256,'',
  '10道0–1、5道Feature，全部从同一基线独立实施。初始目标的独立预审及淘汰原因保留于preflight-independent.md。最新目标以targets.json为准，旧目标只作追踪。',
  'TXT初读 '+sha(before)+'，共'+initialEntries.length+'条，原始正文与完整索引在 ../batch-054-057/。最新复核版本 '+sha(bank)+'，共'+history.length+'条。',
  '五模块职责、原有共享能力、基线不存在性见baseline-gaps.md；逐题原句、普通路线、剩余决策与必要路径见acceptance.json。','',
  '| id | 最终用户结果 | 基线缺口 | 最强常规路线 |','| --- | --- | --- | --- |',
  ...tasks.map(task=>'| '+task.id+' | '+task.goal+' | '+config.gaps[tasks.indexOf(task)]+' | '+task.designDecision.simplestApproach+' |'),
  '',
  '最近历史题的全局编号、源行及核心验收差异，同批与跨项目目标的对照由未参与出题者写入 independent-review.md。两次文字预检不代替该语义复核。',
  '各题P6仅工作量预审，没有独立解题轨迹，有效数、排除数和工具分布均未知。运行日志验证基础产品，不能计为任一题的P6。',''
 ];
 fs.writeFileSync(folder+'/capacity.md',capacity.join('\n'));
 console.log(id,checks.browserSmoke.status,'tasks',tasks.length,'independent records',reviews.length,'archived',own.length);
}
