import fs from 'node:fs'
import path from 'node:path'
import { fingerprint } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs'
const project=path.resolve('../../origin-project/jdk-061')
const prompt=path.join(project,'jdk-061_提示词_1204.md')
const hashes=fingerprint(project,prompt)
const contents=fs.readFileSync(prompt,'utf8')
const bodies=[...contents.matchAll(/^\d+\. 【困难】(.+)$/gmu)].map(m=>m[1].match(/[^。！？]+[。！？]/gu))
const rows=fs.readFileSync('goals.tsv','utf8').trim().split('\n').map(l=>l.split('\t'))
const bank=fs.readFileSync('logs/bank-before.ndjson','utf8').trim().split('\n').map(JSON.parse)
const source=[
  ['src/features/photos/model/collections.ts','if (files.length !== slots.length)'],
  ['src/features/array/model/position.ts','return views.reduce'],
  ['src/features/focus/lib/estimate.ts','export function pickFocus'],
  ['src/features/preview/lib/integrate.ts','const spread = 0.055 + aperture * aperture * 0.74'],
  ['src/features/preview/model/useComposite.ts',"const active = worker.current"],
  ['src/app/useLab.ts','setPlane(defaultPlane)'],
  ['src/features/delivery/lib/encode.ts',"canvas.toBlob(blob"],
].map(([path,quote])=>({path,quote}))
const topics=[
 ['栏杆与背景描记及其所附原照片','背景与栏杆每路可见性、争议纹样及射线证据','将已验证分层像素用于当前视点合成而非标准平均','在成片中检查背景证据并回看原机位、掩膜','交付壁画像素、争议和缺证三个可见结果'],
 ['反射强度范围及独立留出斜照','对两层切换视差和非负亮度，预测留出斜照','以不同两层参数供预览选择、诊断和对照','在同一下部模式显示所选像素来自哪层、哪些可换约束','分别导出透射、反射及歧义图'],
 ['相机物理间距和多角轮廓标注','跨机位轮廓可行匹配、遮挡和真实三维最近距离','让结果从物理剖面映射回本来相交的机位和轮廓','候选线段、物理长度和冲突区间交互显示','导出见证位置和仍相容解释'],
 ['导轨分段、移动操作耗时和实拍更新','共用遮挡假设及多目标依赖的最省时间搜索','在阵列查看未来机位和导轨可达性而不是已有原照节点','摄影目标执行单显示当前证据和计划重排','输出可执行机位与核验、错过、待判断状态'],
 ['无凸纹棋盘参照和多种已知距离原照片','候选折射矢量、遮挡归因、第三间距验证','在现有像面追踪某折射矢量来自不同机位的角证据','图层对比第三间距预测和实现偏折','输出可证偏折、遮挡、阵列外和歧义域'],
 ['待打包角域、目标画面尺寸、保护细线和可用预算','重投影残差、遮挡断开时的编码选择和可用角范围','打开独立字节流后重载各机位采样而非读取原照','宽聚焦/最难视点的真实文件验证及失败角域交互','构建自描述文件并提供固定预算的失败处理'],
 ['逐路遮光参考和全开源组，管理保留验证','系数区间、可逆性、病态区域和校正证据','把证实校正后的机位数据带入现有角度合成','分别核对原照片与校正像素并导航遮光证据','保存同一像素前后和不能更改的证据域'],
 ['装夹、可打印范围、机位视域和留出试拍','设计空间搜索、缺点可辨识性和装夹公差','以真实相机参数和缺点场景预览元件可见性','折角板点位、约束、失败角和试拍落点叠加','导出两块实尺寸板图和可查机位证据'],
 ['场景目标次序、清晰时长、机位和焦点速度锚点','联合可见性、焦距和实际机位的连续路径搜索','把实际轨迹交付给现有画面重聚焦而非仅滑杆','时间轴放映、逐帧拖动和首个冲突诊断','编码轨迹实际帧与受保护标识时码'],
 ['虚拟杯位置、有效材质、厚度与已有遮挡证据','折射路径、角采样支持与真实近物遮挡检验','新增射线采样而非只复用线性移位','杯口光线与阵列出界的见证交互','保存可证颜色、缺证及分层遮挡'],
 ['异形叶片、装配角、漏光和光圈参数类型','部分裁开的角采样格面积/透光权重','将面积与实际通光用于像素积分和快照','现有光圈控制可编辑边界且报告角格覆盖','导出可追溯透光与同正式曝光'],
 ['同一会话中多点身份与邻域清晰度','多个支持深度约束、平面/分段方案和失焦冲突','把局部代表焦面带入现有逐像素重聚焦','画面选点保留来源与平面关联','现有 PNG 路径采用确认的区域版本'],
 ['百路源图跨异步预算的尺寸记录、可控分块输入','角视图重取、误差累积证据及收敛优先级','合成线程按设置版本发布瓦片，并复用仍有效证据','已有画面显示区块界、内存和不满足条件的区域','输出前核验所有区块是否来自同设置且满足各区域预算'],
 ['双原照组与保留旧时间的对应点记录','同一物理点的可行裁切、机位、深度和身份关系','将候选深度或被确认后的新焦面用于原来的合成链','选焦交互比较两组及两个候选原照/遮挡证据','保留原/新转移前后的复算条件'],
 ['物理板位参数、输出角、预算与现有选焦设置','联动实体透镜、印点、错位和角度串扰界','基于同一焦面向真实光束方向重采样原照','能够选择物理观看角与偏移分别解码','交付实尺寸带物理图样和机位角/视域报告'],
]
const solver=['backgroundEvidence','separateGlass','wireGap','planReacquisition','inferDeflection','allocatePacket','unmixSensors','targetGeometry','solveCameraPath','traceCup','pupilCells','fitFocalSurface','scheduleTiles','recoverFocusIdentity','decodePrintAngles']
const src=['collections','collections','collections','collections','collections','collections','collections','position','plane','plane','settings','plane','collections','collections','settings']
const srcPath=name=>{
 if(name==='collections') return 'src/features/photos/model/collections.ts'
 if(name==='position') return 'src/features/array/model/position.ts'
 if(name==='settings') return 'src/features/preview/model/settings.ts'
 return 'src/features/focus/model/plane.ts'
}
const tests=[]
const audit=[]
const tasks=rows.map(([id,goal,nearest,difference,peer,peerDifference,attempt,observed,simplest,tension,scenario,expected],i)=>{
  const sentences=bodies[i]
  const input=sentences[Math.min(1,sentences.length-1)]
  const constraint=sentences[Math.min(3,sentences.length-1)]
  const integration=sentences.at(-1)
  const paths=[
    srcPath(src[i]),
    'src/features/preview/lib/'+solver[i]+'.ts',
    i===12?'src/features/preview/model/useComposite.ts':i===3||i===7?'src/features/array/ui/ArrayPanel.tsx':'src/features/preview/lib/integrate.ts',
    i===3||i===7?'src/features/photos/ui/Filmstrip.tsx':i===11||i===13?'src/features/focus/ui/FocusPanel.tsx':'src/features/preview/ui/PreviewPane.tsx',
    'src/features/delivery/model/snapshot.ts',
  ]
  const changes=paths.map((path,j)=>({path,action:j===1?'add':'modify',reason:topics[i][j]}))
  tests.push(`| ${id} | ${attempt} | ${observed} | ${expected} |`)
  audit.push(`| ${id} | ${goal} | #${nearest}（TXT 第 ${bank.find(b=>b.number===Number(nearest)).line} 行）${difference} | ${peer}：${peerDifference} | ${simplest}。余下决策：${tension}。 |`)
  const wants=topics[i].map((description,j)=>({path:paths[j],description}))
  return {
    id, draftLabel:'困难', difficulty:'困难', goal,
    categoryEvidence:(id.startsWith('gen')?'新能力：':'沿现有工作流新增结果：')+observed+'。本题只依赖冻结项目。',
    baselineGap:{quote:sentences[0],attempt,observed,expected,log:'baseline-gaps.md'},
    sourceEvidence:source.filter((_,j)=>j===3||j===6||(i===3||i===7?j===1:i===10?j===4:i===11||i===13?j===2||j===5:j===0)),
    features:[
      {kind:'多模块整合',quote:integration,reason:`${topics[i][0]}进入处理层，接到${topics[i][2]}，经${topics[i][4]}交付。`},
      {kind:'关键设计取舍',quote:constraint,reason:tension},
      {kind:'复杂技术关注点',quote:input,reason:`${topics[i][1]}。验证场景：${scenario}。`},
    ],
    hardConstraints:[{quote:constraint,reasoning:tension,failureCase:scenario}],
    designDecision:{
      tension,
      baselineReuse:observed,
      simplestApproach:simplest,
      remainingDecision:topics[i][1],
      options:[
        {approach:simplest,validWhen:'输入证据单一且采用正常预览/交付流程可得到一致结果时',cost:tension},
        {approach:topics[i][1],validWhen:scenario,cost:`需要在${topics[i][3]}中保留失败与未决证据，不能只递送最终像素。`},
      ],
      choice:topics[i][1],
      correctnessImpact:expected,
      counterexample:{steps:scenario,expected,wrongResult:tension,constraintQuote:constraint,whyRoutineFixFails:`${simplest}按输入情况核对一处时仍产生以下错误：${tension}。须重做${topics[i][1]}。`},
    },
    changes,
    minimality:`尝试直接复用 ${simplest} 和现有标准导出功能，结果遇到 ${tension}。需要真正协同 ${topics[i].join('、')}；纯入口转导出和样式均未计算。文件难以合并与否尚需独立核对。`,
    acceptance:[{kind:'normal',steps:`${attempt}时加上本题新功能批准的源数据和标记`,expected},{kind:'boundary',steps:scenario,expected}],
    p6Workload:{status:'estimated',necessaryWork:wants,efficientPathAnalysis:`批量读取全部相关业务入口并沿现有画布/Worker一次性实现共享边界后，仍需验证 ${scenario}。合并日志或脚本可能降低有效调用次数。`,estimate:null,runs:[]},
    review:{verdict:'pending',baselineCapability:'unknown',p6Verdict:'pending',simpleSolutionSuffices:null},
  }
})
const names=['typecheck','build','structure','dockerConfig','dockerBuild','dockerSmoke','browserSmoke']
const checks=Object.fromEntries(names.map(name=>{
  const log='logs/'+name+'.log'
  const content=fs.readFileSync(log,'utf8')
  return [name,{status:content.includes('Exit: 0')?'passed':'pending',action:content.split('\n')[0].replace('Command: ',''),log}]
}))
const responsibilities={
  photos:'浏览器解码同尺寸照片，组织样例、画格身份和浏览选照',
  array:'记录固定相机坐标、连续虚拟机位、原照片和滑杆之间的联动',
  focus:'设置焦平面、局部跨照片匹配与支持度判断',
  preview:'离轴取样、孔径归一、线性光合成与当前画布确认',
  delivery:'冻结当前可用画布对应的像素、异步编码和客户端下载',
}
const interactions=[
 {from:'photos',to:'array',steps:'切入当前原照后，从胶片选第一张',expected:'阵列移动到 (-1,-1)，预览显示第一张原照片。',observed:'节点、双滑杆与像素哈希满足预期。'},
 {from:'array',to:'preview',steps:'回中央预览，水平滑杆设 0.35',expected:'预览像素变化，最近原始相机仍是中央第五张。',observed:'新的重聚焦像素校验值和中心版本不同，原照选中第五张。'},
 {from:'focus',to:'preview',steps:'改近景、放大光圈、回中心再对红球选焦',expected:'预设和光圈分别改变渲染，点选通过跨视图纹理改变焦深。',observed:'三项更改均通过，支持的焦面为 25。'},
 {from:'preview',to:'delivery',steps:'下载 640 × 400 PNG，并把下载成片重新解码',expected:'当前预览和下载的全帧像素一致。',observed:'尺寸与全像素校验值相同。'},
].map(x=>({...x,log:'logs/browserSmoke.log'}))
const data={
  schemaVersion:2,...hashes,status:'pending-independent-review-p6',
  userOverride:{gen:10,feature:5,bug:0,source:'沿上一批 10 个 0-1 代码生成、5 个 Feature 迭代的规格。'},
  checks,
  review:{author:'/root/lightfield_061',reviewer:'/root',verdict:'pending',independent:false,log:'independent-review.md'},
  projectReview:{domain:'游戏图形与多媒体',capacityLog:'capacity.md',pureFrontend:'所有解码、画布渲染和档案下载在浏览器发生。Worker 只计算固定文件的合成。Docker nginx 静态托管。',cohesion:'模块经公开入口被工作区挂载，先读共享源照片和设置，再处理孔径、证据和导出。preview 累积单一像素结果，delivery 不重新合成。',responsibilities,interactions},
  tasks,
}
fs.writeFileSync('acceptance.json',JSON.stringify(data,null,2)+'\n')
fs.writeFileSync('snapshot.json',JSON.stringify(hashes,null,2)+'\n')
fs.writeFileSync('baseline-gaps.md','# 最终基线的可操作能力与缺口\n\n容器中的浏览器曾执行选片、视角变更、点选、调光圈、导出、有效和无效导入。像素比对、错误和截图见 logs/browserSmoke.log。以下尝试通过已完成的共同链路回查，额外结果在源码和可操作入口均缺失。\n\n| 题号 | 尝试 | 结果 | 仍需的能力 |\n| --- | --- | --- | --- |\n'+tests.join('\n')+'\n')
fs.writeFileSync('semantic-final.md','# 终稿逐题查重和容量\n\n题库完整解析 '+bank.length+' 条。全量索引见 logs/bank-before.ndjson，版本见 logs/bank-before.json。\n\n| 题号 | 主要验收结果 | 历史最相近题目 | 同项目最近 | 最强直接实现及余下冲突 |\n| --- | --- | --- | --- | --- | --- |\n'+audit.join('\n')+'\n')
const cap=fs.readFileSync('capacity.md','utf8').split('\n<!-- final-snapshot -->')[0]
fs.writeFileSync('capacity.md', cap+'\n<!-- final-snapshot -->\n\n冻结项目 SHA-256 '+hashes.projectSha256+'，题面 SHA-256 '+hashes.promptSha256+'。终稿以 [逐题容量表](semantic-final.md) 为准。模块实际边界和最强实现路径逐题记录于 acceptance.json。全部 P6 仅预审。\n')
console.log(hashes)
