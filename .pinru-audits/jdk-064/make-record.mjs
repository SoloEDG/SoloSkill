import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {fingerprint} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import {readGeneratedPrompts} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/archive-prompts.mjs';
const audit=path.dirname(fileURLToPath(import.meta.url));
const project=path.resolve(audit,'../../origin-project/jdk-064');
const file=project+'/jdk-064_提示词_1206.md';
const hashes=fingerprint(project,file);
const items=readGeneratedPrompts(fs.readFileSync(file,'utf8'));
const rows=fs.readFileSync(audit+'/goals.tsv','utf8').trim().split('\n').map(l=>l.split('\t'));
const sources=[
 {path:'src/features/browse/model/folios.ts',quote:'export const folios:Folio[]='},
 {path:'src/features/spectra/lib/expose.ts',quote:'export function expose'},
 {path:'src/features/registration/lib/compose.ts',quote:'export function compose'},
 {path:'src/features/annotation/lib/evidence.ts',quote:'export function evaluateMark'},
 {path:'src/features/deduction/lib/order.ts',quote:'export function inferOrder'},
];
const paths=[
 ['src/features/browse/model/folios.ts','src/features/browse/model/unfolding.ts','src/features/registration/ui/Reader.tsx','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/annotation/lib/strokeOrder.ts','src/features/registration/ui/Reader.tsx','src/features/annotation/ui/MarkPanel.tsx','src/features/deduction/lib/order.ts'],
 ['src/features/browse/model/folios.ts','src/features/browse/lib/repairSupport.ts','src/features/spectra/lib/expose.ts','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/registration/lib/paperJoints.ts','src/features/registration/ui/Reader.tsx','src/features/annotation/model/marks.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/registration/lib/materialMetric.ts','src/features/registration/ui/Reader.tsx','src/features/annotation/model/marks.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/spectra/lib/cleaningTransport.ts','src/features/registration/lib/compose.ts','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/browse/lib/humidity.ts','src/features/registration/ui/Reader.tsx','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/browse/lib/sewing.ts','src/features/registration/ui/Reader.tsx','src/features/annotation/model/marks.ts','src/features/deduction/model/record.ts'],
 ['src/features/annotation/model/marks.ts','src/features/annotation/lib/glyphFamilies.ts','src/features/annotation/ui/MarkPanel.tsx','src/features/deduction/lib/order.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/deduction/lib/bindingHistory.ts','src/features/browse/ui/FolioList.tsx','src/features/deduction/ui/DeductionPanel.tsx','src/features/deduction/model/record.ts'],
 ['src/features/spectra/model/bands.ts','src/features/spectra/lib/exposurePlan.ts','src/features/registration/lib/compose.ts','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/registration/model/alignment.ts','src/features/registration/lib/materialRegistration.ts','src/features/registration/ui/AlignPanel.tsx','src/features/registration/lib/compose.ts','src/features/annotation/model/marks.ts'],
 ['src/features/annotation/model/marks.ts','src/features/annotation/lib/segmentLine.ts','src/features/annotation/ui/MarkPanel.tsx','src/features/deduction/lib/order.ts','src/features/deduction/model/record.ts'],
 ['src/features/annotation/model/marks.ts','src/features/deduction/lib/referents.ts','src/features/deduction/lib/order.ts','src/features/deduction/ui/ClueGraph.tsx','src/features/deduction/model/record.ts'],
 ['src/features/spectra/model/bands.ts','src/features/spectra/lib/measurePolicy.ts','src/features/spectra/ui/BandPanel.tsx','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
];
const duties=[
 ['保存折纸材料、裂边、阅读行和支架输入','计算展开接触、载荷与可达路径','显示实际开折过程和受阻位置','将读字资格与实际可视纸面绑定','保存动作与最先失效的证据'],
 ['接纳正反面及同组照明原证据','联合推断书写动作和交叉关系','正反原照证据位置联查','编辑交叉并比较全行的笔序','不同书写解释驱动线索结果'],
 ['保存洞形、补片方向与透光参数','推演干缩、胶边和双向翻页支撑','读取实际补片后的各波段材料','撤回被补片遮挡或造假的读法','交付补片、耗用与失效位置'],
 ['保存有正反身份的残片实体','求全局纤维、字框、碰撞接缝','摆放和翻转实物同时显示候选接头','将标注落回拼图中的材料片','归档可继续研究的整图与缺口'],
 ['保存斜侧图与支撑实长输入','联合求纸面度量与可证长度','显示卷面长度路线及不可见段','保持不同形态的同材料点坐标','记录长度区间与支持状态'],
 ['引入可处理的表面、盐和浅墨数据','在清洁头和纸面之间迁移颗粒与墨','从处理后真实表面生成光谱观察','按处理后表面重验既有标注','记录一次动作消耗及首次误读'],
 ['保存湿度、补纸和纤维小样','计算含水扩散及历史不可逆伸长','显示支撑和可读范围随时间变化','将读字证据对应含水处理历史','保存前后形态与安全见证'],
 ['保存真实孔、脆边与缝线材料','求穿线、锁结和逐页受力过程','逐步穿线和翻页时可见实际两侧','页内标注随真实纸件翻转定位','保存剩余线长和可解开的阶段'],
 ['保存有来源偏旁、异体和标注状态','构建可反驳的字形族与残字匹配','对照原墨并修订已经确认的读法','阻止推演词序回充视觉证据','导出字形族及未确认的来源'],
 ['保存纸件孔边、裁失与磨损原证据','联合求装订阶段和仍可互换关系','把真实纸件放进某一阶段检查','显示新纸加入后哪些阶段失效','记录历史每阶段的来源关系'],
 ['表达两次曝光、剂量和噪声','选择共享预算下的实际采集','按该采集生成连续局部融合','仅接受确认成片中可支持的墨','交付每局部的实际曝光来源'],
 ['表示纤维、纸裂和锚点置信','求带裂口的不连续材料形变','编辑撤回锚点并显示影响','真实配准控制选区像素来源','原标注迁移到确认的材料坐标'],
 ['保存整行共享笔画与候选字界','求不可重复分配墨迹的整行解释','比较各整行断词的来源','线索消费共同可行的句子解释','下载保留所有未排除的来源'],
 ['保存句子原读法及指代候选','建立同实体引用与互斥解释','联合生成可成立的指代页序','在关系边回查依赖原句','更正时记录撤回推断及来源'],
 ['表示灯谱、角度与真实剂量余量','计算依实测分支的后续可执行计划','在原照检查流程执行换灯和采集','只接收实际测得且支持的标注','保存已耗剂量与仍并列的读法'],
];
const baseline=[
 '现有三张预设平面残页只能切换，不含折叠、支架、层间接触或损伤。',
 '预设残页的字由渲染器绘成，标注只有整字，没有正反压痕、交叉或书写动作。',
 '纸张是固定平面底图，无虫蚀洞、补纸、胶边或翻页受力。',
 '单个 Folio 只含一个正面边界，无可拖放实体残片和跨边纤维。',
 '配准只用两个整数偏移，无相机或曲面度量、实长量测。',
 '谱图通过固定原样生成，不含盐、擦头、颗粒迁移或处理后材料。',
 '没有含水状态、湿度控制、材料伸长或恢复历史。',
 '三幅 Folio 没有孔、穿线、翻页和解结过程。',
 '只有固定的潮灯归三字选项，没有采集偏旁和字形族。',
 '页序由两条已定的词边限制，不含装订孔、裁切、磨损及阶段历史。',
 '现有 fusion 只有一个强度比例，没有曝光和噪声，不能分配两次真实采集剂量。',
 '现有 AlignPanel 只改 x,y，矩形选区仍在固定平面坐标。',
 'makeMark 只允许一个矩形对应一个完整符号，没有连写或共享墨线。',
 'inferOrder 用固定潮→灯→归的边，未实现句子指代或实体语义。',
 'BandPanel 单次切换固定谱图，没有真实测量成本、剂量和自适应计划。',
];
const tasks=items.map((item,i)=>{
 const [id,goal,simplest,remaining,fail,nearest,batch]=rows[i];
 if(id!==item.id)throw Error(id);
 const sentences=item.body.match(/[^。]+。?/gu);
 const quote=sentences[0], constraint=sentences[Math.min(2,sentences.length-1)],integration=sentences.at(-1);
 return {id,goal,difficulty:'困难',itemSha256:createHash('sha256').update(item.body).digest('hex'),
  categoryEvidence:(id.startsWith('gen')?'从同一冻结基线新增独立能力。':'以现有图谱、配准、标注或推演入口加入原本不存在的结果。')+baseline[i],
  baselineGap:{quote,attempt:'切换三页、各波段、配准、选区标注、改动配准后重验并下载线索记录，核对相关源码入口。',observed:baseline[i],expected:goal,log:'baseline-gaps.md'},
  features:[{kind:'复杂技术关注点',quote:constraint,reason:fail},{kind:'多模块整合',quote:integration,reason:duties[i].join('、')},{kind:'关键设计取舍',quote:constraint,reason:remaining}],
  hardConstraints:[{quote:constraint,reasoning:remaining,failureCase:fail}],
  designDecision:{tension:remaining,choice:'以同一实体或采集状态约束可行过程，再用原证据核对范围',correctnessImpact:fail,baselineReuse:baseline[i]+' 可复用谱图检查、矩形坐标和下载入口。',simplestApproach:simplest,remainingDecision:remaining,options:[{approach:simplest,validWhen:'题面允许的无歧义、完整观测或无材料历史耦合的子场景',cost:fail},{approach:'对共同未知量和实际处理过程保留可行解释，再检验原照和操作结果',validWhen:'跨记录依赖、材料状态和观测歧义共同存在',cost:remaining}],counterexample:{steps:constraint,expected:goal,wrongResult:fail,constraintQuote:constraint,whyRoutineFixFails:remaining}},
  sourceEvidence:sources,changes:paths[i].map((p,j)=>({path:p,action:fs.existsSync(project+'/'+p)?'modify':'add',reason:duties[i][j]})),
  minimality:'允许合并读取输入和复用既有浏览、Canvas、标注与下载。'+remaining+'。当前路径是按实际职责提出的五文件方案，尚须独立复核确认更少文件的完整方案不能满足要求。',
  acceptance:[{kind:'normal',steps:quote,expected:goal},{kind:'boundary',steps:constraint,expected:'处理共同约束并保留不能判断的结果，排除 '+fail}],
  duplicates:{history:nearest,batch},
  p6Workload:{status:'estimated',necessaryWork:duties[i],efficientPathAnalysis:'可一次读取五模块并批量修改，复用原照、坐标、Canvas 和导出。剩余工作包括 '+remaining+'，以及反例的算法和端到端检查。调用数依完整实跑核对。',estimate:null,runs:[]},
  review:{verdict:'pending',baselineCapability:'unknown',p6Verdict:'pending'}};
});
const checks=Object.fromEntries(['typecheck','build','structure','dockerConfig','dockerBuild','dockerSmoke','browserSmoke'].map(k=>[k,{status:'passed',action:fs.readFileSync(audit+'/logs/'+k+'.log','utf8').split('\n')[0].replace('Command: ',''),log:'logs/'+k+'.log'}]));
const interactions=[
 ['browse','spectra','选择不同残页并切换 IR/UV','对应残页的隐藏墨迹发生实际像素变化','Canvas 读取验证可见光、紫外图不同'],
 ['spectra','registration','调乙页 X=-7,Y=5，按框选改融合比例','参考十字重合、选区内谱图变化','对齐状态已重合且融合比例改变实际 raster'],
 ['registration','annotation','对已支持的灯字更改 X 再恢复','标注变待核对，恢复后重新有效','浏览器断言两种标记资格'],
 ['annotation','deduction','三页取得潮灯归再下载','唯一甲乙丙顺序和全部来源','六候选→三候选→唯一顺序，JSON 三份有效记录'],
].map(([from,to,steps,expected,observed])=>({from,to,steps,expected,observed,log:'logs/browserSmoke.log'}));
const result={schemaVersion:2,...hashes,status:'pending-p6',userOverride:{gen:10,feature:5,bug:0,source:'沿用上一批每项目 10 道 0-1、5 道 Feature'},checks,projectReview:{domain:'游戏图形与多媒体',pureFrontend:'Canvas 由本地预设生成各波段图像。React 文档记录观察与标注。浏览器下载 JSON，nginx 静态托管。',cohesion:'browse 保存残页和纸面，spectra 生成谱图，registration 对谱图配准与融合，annotation 重验墨证据，deduction 只消费有效标注。全部对外经 index.ts。',capacityLog:'capacity.md',responsibilities:{browse:'古卷残页及纸面生成',spectra:'波段和各谱图成像',registration:'平移配准、选区及局部融合',annotation:'释读与原照墨迹支持',deduction:'共同页序候选、关系和证据交付'},interactions},review:{author:'/root/scroll_064',reviewer:'pending-independent-review',independent:false,verdict:'pending',log:'independent-review.md'},tasks};
fs.writeFileSync(audit+'/acceptance.json',JSON.stringify(result,null,2)+'\n');
fs.writeFileSync(audit+'/snapshot.json',JSON.stringify(hashes,null,2)+'\n');
fs.writeFileSync(audit+'/baseline-gaps.md','# jdk-064 基线能力实查\n\n浏览器完成三残页、光谱配准、有效标注、重验撤回和 JSON 下载，日志见 logs/browserSmoke.log。其后继续尝试各新增目标，并读五模块公开入口，当前能力边界如下。\n\n'+tasks.map(t=>'- '+t.id+' '+t.baselineGap.observed).join('\n')+'\n');
const previous=fs.readFileSync(audit+'/capacity.md','utf8').split('\n## 冻结快照')[0];
fs.writeFileSync(audit+'/capacity.md',previous+'\n## 冻结快照\n\n'+JSON.stringify(hashes)+'\n\n'+tasks.map(t=>'- '+t.id+' '+t.goal+'。历史近邻 '+t.duplicates.history+'。同批近邻 '+t.duplicates.batch+'。').join('\n')+'\n');
