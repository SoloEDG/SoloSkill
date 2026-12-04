import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fingerprint} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import {bankPath,parseBank} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-bank.mjs';
const project='../../origin-project/jdk-059';
const prompt=project+'/jdk-059_提示词_1204.md';
const sha=value=>createHash('sha256').update(value).digest('hex');
const versions=fingerprint(project,prompt);
const bank=fs.readFileSync(bankPath);
const history=parseBank(bank.toString());
const lines=fs.readFileSync(prompt,'utf8').split('\n').filter(line=>/^\d+\. 【困难】/.test(line)).map(line=>line.replace(/^\d+\. 【困难】/,''));
const rows=fs.readFileSync('record-data.tsv','utf8').trim().split('\n').map(line=>line.split('|'));
const programs={
  typecheck:'npm run typecheck',build:'npm run build',structure:'node check-cohesion.mjs .',
  dockerConfig:'docker compose -p jdk-059-audit config',dockerBuild:'docker compose -p jdk-059-audit build',
  dockerSmoke:'docker compose ps 并验证首页、入口脚本及路径回退',browserSmoke:'node browser.mjs http://127.0.0.1:8059',
};
const responsibilities={
  facade:'保存固定几何及临时罩挡结构并定义选择列表',mapping:'维护表面 UV 矩形、尺寸界、强度，给现场计算实际 footprint',
  media:'读入本地图与程序化动态纹样并栅格化素材',timeline:'统一时钟、编辑各区域的提示与评估素材淡入时间、灯光',
  venue:'根据观察者相机以立面几何和层组合可见画面、安置模型对照操作',
};
const interactions=[
  ['facade','mapping','选择中厅高窗，把已有区域强度归零后复原','区域编辑选中 light-3，画布变暗，再恢复','日志记录原像素及遮暗的不同哈希，复原和原图一致'],
  ['media','timeline','添加高窗区域，选择回声圆谱并插入提示，同一时刻移除','轨道和画布同时少掉该素材贡献','播放头可正常走时，移除前后实画改变'],
  ['timeline','venue','同一机位切换灯光条件并寻到 17 秒','现场光和实际像素随时间轴及挡板重新绘制','画布哈希随挡板、观察方位及环境灯重绘'],
];
const sourceEvidence=[
 ['src/features/timeline/lib/evaluate.ts','export function layersAt'],
 ['src/features/venue/lib/paintScene.ts','const faces=camera.order(surfaces);'],
 ['src/features/facade/model/building.ts','export function visibleStructure'],
 ['src/features/mapping/lib/footprint.ts','export function regionFootprint'],
 ['src/features/media/model/library.ts','export async function loadArtwork'],
].map(([path,quote])=>({path,quote}));
const domainPaths = [
  ['venue','thermalTuning','光学热态的历史传播、迟滞与保小字的控制求证','material','滤片档案和可换件状态'],
  ['media','colorBreakup','共同计算各色曝光窗和跨柱扫视的色差','subframes','可播放的分色子帧和设备能量档'],
  ['venue','blackout','计算各覆盖区实际漏光，并求与开幕相容的光闸动作','projectors','多机的实际覆盖、增益和光闸状态'],
  ['media','rehearsalEvidence','墙面锚点与片段的时空校验求证','markedRehearsal','演出版次和视频身份标记记录'],
  ['timeline','diagnoseSupply','选择可区分的激励并比较留出测光','fixtures','接线状态与保护恢复范围'],
  ['venue','waterCurtain','在途滴群推进，合算幕面前后透射','waterSources','喷头状态与风变化的带时刻输入'],
  ['facade','hingePassage','铰轴运动及动态连续碰撞、遮挡和可达性','signBoards','立面各活动招牌的实体和允许铰轴范围'],
  ['facade','clothShape','张力应变、表面真实宽度与约束的全局求解','fabricRig','布面材料及固定夹点'],
  ['mapping','scannerCalibration','拟合方向支路和定位区间后以留出片计算现场误差','scans','带时刻的正反扫标定证据和可达位置记录'],
  ['timeline','afterglow','对朝向入射历史卷积并查跨缝连通的错字','residualLight','幕布余光响应和清除事件'],
  ['mapping','lensTravel','求可执行焦距偏移和全时段可达构图','lens','镜头行程与必须保住的窗边区域'],
  ['venue','soundArrival','联合计算席位声路、鼓点身份和合法提示提前量','acousticMeasurements','记录扬声器、席位实测脉冲和响应范围'],
  ['venue','contrastCertificate','计算共享证据下的可见界与新增测点价值','photometry','材料反射参数的实验记录和共用误差'],
  ['media','crosstalkSchedule','求空间串色和非负通道播放的可行时序','materialChannels','有位置的光谱串扰矩阵与标定范围'],
  ['mapping','visibleTravel','搜索避挡、限速且在黑场间可播放的连贯路径','strokes','线条控制点及允许路径范围'],
];
const cases=rows.map(([id,goal,steps,tension,wrong,solver,expected,nearest,difference,similar,separation],i)=>{
 const sentences=lines[i].match(/[^。！？]+[。！？]?/gu).map(x=>x.trim());
 const [feature,solverName,solverReason,modelName,modelReason]=domainPaths[i];
 const where='src/features/'+feature;
 const refs=nearest.split(',').map(n=>history[Number(n)-1]).map(x=>({global:x.number,line:x.line}));
 let changes=[
   {path:where+'/lib/'+solverName+'.ts',action:'add',reason:solverReason+'，无法由线性插值或当前帧叠加提供'},
   {path:where+'/model/'+modelName+'.ts',action:'add',reason:modelReason+'，需要记录输入的来源和版本才能重演'},
   {path:'src/features/timeline/lib/evaluate.ts',action:'modify',reason:'在真正的节目时间上接入 '+goal+' 所需要的资料，避免寻帧和播放采用不同的状态'},
   {path:'src/features/venue/lib/paintScene.ts',action:'modify',reason:'将 '+goal+' 的结果映射成立面上可观察的像素和故障位置'},
   {path:'src/app/useShow.ts',action:'modify',reason:'把 '+goal+' 的领域输入、提示进度和复核位置接入同一节目状态'},
 ];
 return {
  id, difficulty:'困难', goal,itemSha256:sha(lines[i]),
  categoryEvidence:id.startsWith('gen')?'新建完整学科工作流，现有素材、统一时钟和场地几何仅为接入数据。可在同一冻结基线独立实现。':'扩充既有贴合、指示时间或现场预演的数据流，核心验收必须由当前场次实际数据产生。可在同一冻结基线独立实现。',
  baselineGap:{quote:sentences[0],attempt:'使用 baseline-gaps.md 对应入口，核对区域、时间或现场面板并逐步尝试题面关键步骤',observed:'基线仅具备瞬时面片合成，无 '+goal+' 的证据和可验证输出',expected,log:'baseline-gaps.md'},
  features:[
   {kind:'多模块整合',quote:sentences.at(-1),reason:'领域计算必须能以同一输入和实际提示时刻回到现场或素材证据，不能只给一份独立数值'},
   {kind:'关键设计取舍',quote:sentences[Math.min(2,sentences.length-1)],reason:tension},
   {kind:'复杂技术关注点',quote:sentences[Math.min(3,sentences.length-1)],reason:steps+' 会检验 '+solver},
  ],
  hardConstraints:[{quote:sentences[Math.min(2,sentences.length-1)],reasoning:tension,failureCase:steps+'：'+wrong}],
  designDecision:{
   tension,baselineReuse:'可复用当前幕面、UV、共享播放时钟、素材采样和实景预览',
   simplestApproach:'先保留既有每次 seek 后对当前提示即时采样的惯例，在合适处加入 '+goal+' 的局部修正并复用区域绘制',
   remainingDecision:solver,choice:solver,correctnessImpact:expected,
   options:[
    {approach:'在当前提示和局部表面上建立快速近似并保守标注失效',validWhen:'独立误差和当前时刻足以判断同一个输出',cost:'错误地越过受限时刻或串区时须回退为未决'},
    {approach:solver,validWhen:steps+' 的观测或可播放约束跨层生效',cost:'须保留共同状态和实测输入，联合验证遇到受限数据时还要显示失败证据'},
   ],
   counterexample:{steps,expected,wrongResult:wrong,constraintQuote:sentences[Math.min(2,sentences.length-1)],whyRoutineFixFails:tension+'。单一守卫不能构造 '+expected+' 的共同证据。'},
  },
  sourceEvidence,changes,minimality:'先尝试单改渲染或事件模型。现有时钟和面片可复用，但得不到 '+expected+' 所需的输入、求解、真实时序和画面证据；表内是计划，能否合并由独立复核确认。',
  acceptance:[{kind:'normal',steps:'用完整的对照数据运行 '+goal,expected},{kind:'boundary',steps,expected:expected+'，防止 '+wrong}],
  p6Workload:{status:'estimated',necessaryWork:[modelReason,solverReason,'把结果接入真实演出画面和证据导航','用正常对照与边界回放验证 '+expected],efficientPathAnalysis:'可一次批读、批改并复用现有画布、立面、时钟。剩余重工作在 '+solver+'，调用数受实现和批量能力影响。',estimate:null,runs:[]},
  deduplication:{historical:refs,difference,sameBatch:similar,separation},
  review:{verdict:'pending',baselineCapability:'unknown',simpleSolutionSuffices:null,p6Verdict:'pending'},
 };
});
const record={schemaVersion:2,...versions,status:'pending-rules-and-p6',userOverride:{gen:10,feature:5,bug:0,source:'本批沿用上一批 10 道 0-1、5 道 Feature 规格'},checks:Object.fromEntries(Object.entries(programs).map(([key,action])=>[key,{status:/Exit: 0/.test(fs.readFileSync('logs/'+key+'.log','utf8'))?'passed':'pending',action,log:'logs/'+key+'.log'}])),projectReview:{domain:'游戏图形与多媒体',pureFrontend:'所有交互和图片解码在 React 浏览器进程中，Canvas 负责真实像素，nginx 仅静态托管。',cohesion:'各 feature 只经公开入口来控制文档，app 负责跨模块命令和状态关联。',capacityLog:'capacity.md',responsibilities,interactions:interactions.map(([from,to,steps,expected,observed])=>({from,to,steps,expected,observed,log:'logs/browserSmoke.log'}))},review:{author:'/root/projection_059',reviewer:'待独立复核',independent:false,verdict:'pending',log:'independent-review.md'},promptBank:{path:bankPath,beforeSha256:sha(bank),beforeCount:history.length,semanticReview:'capacity.md'},tasks:cases};
fs.writeFileSync('acceptance.json',JSON.stringify(record,null,2)+'\n');
const tail='## 当前冻结版与题库对照';
const old=fs.readFileSync('capacity.md','utf8').split(tail)[0];
fs.writeFileSync('capacity.md',old+tail+'\n\n项目哈希 '+versions.projectSha256+'，题面哈希 '+versions.promptSha256+'。基线边界见 baseline-gaps.md。计划文件、运行检查、实际截图与 P6 预估工作在 acceptance.json 逐题保存。\n\n历史→本批的可观察结果对照如下。\n\n'+cases.map(row=>'- '+row.id+'  '+row.deduplication.historical.map(r=>'#'+r.global+'（第 '+r.line+' 行）').join('、')+'。'+row.deduplication.difference+'。同批 '+row.deduplication.sameBatch+'，'+row.deduplication.separation+'。').join('\n')+'\n');
console.log(versions,cases.length);
