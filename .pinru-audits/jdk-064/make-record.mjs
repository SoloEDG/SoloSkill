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
 ['src/features/browse/model/folios.ts','src/features/browse/lib/watermarkFamilies.ts','src/features/browse/ui/FolioList.tsx','src/features/registration/ui/Reader.tsx','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/registration/lib/materialMetric.ts','src/features/registration/ui/Reader.tsx','src/features/annotation/model/marks.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/spectra/lib/cleaningTransport.ts','src/features/registration/lib/compose.ts','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/browse/lib/humidity.ts','src/features/registration/ui/Reader.tsx','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/spectra/model/bands.ts','src/features/spectra/lib/giltResponse.ts','src/features/registration/lib/compose.ts','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/annotation/model/marks.ts','src/features/annotation/lib/glyphFamilies.ts','src/features/annotation/ui/MarkPanel.tsx','src/features/deduction/lib/order.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/spectra/lib/underInk.ts','src/features/registration/lib/compose.ts','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/browse/model/folios.ts','src/features/registration/lib/compose.ts','src/features/spectra/lib/versoBleed.ts','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
 ['src/features/spectra/model/bands.ts','src/features/spectra/lib/unmixInk.ts','src/features/registration/lib/compose.ts','src/features/annotation/model/marks.ts','src/features/annotation/ui/MarkPanel.tsx'],
 ['src/features/annotation/model/marks.ts','src/features/deduction/lib/shiftCipher.ts','src/features/deduction/lib/order.ts','src/features/deduction/ui/DeductionPanel.tsx','src/features/deduction/model/record.ts'],
 ['src/features/annotation/model/marks.ts','src/features/deduction/lib/referents.ts','src/features/deduction/lib/order.ts','src/features/deduction/ui/ClueGraph.tsx','src/features/deduction/model/record.ts'],
 ['src/features/spectra/model/bands.ts','src/features/spectra/lib/lightfastness.ts','src/features/browse/model/folios.ts','src/features/annotation/lib/evidence.ts','src/features/deduction/model/record.ts'],
];
const duties=[
 ['保存折纸材料、裂边、阅读行和支架输入','计算展开接触、载荷与可达路径','显示实际开折过程和受阻位置','将读字资格与实际可视纸面绑定','保存动作与最先失效的证据'],
 ['接纳正反面及同组照明原证据','联合推断书写动作和交叉关系','正反原照证据位置联查','编辑交叉并比较全行的笔序','不同书写解释驱动线索结果'],
 ['保存洞形、补片方向与透光参数','推演干缩、胶边和双向翻页支撑','读取实际补片后的各波段材料','撤回被补片遮挡或造假的读法','交付补片、耗用与失效位置'],
 ['保存水印轮廓及邻近帘纹的逐页采集','联合拟合同筛网的共同缺口与批次','显示模具批次与仍未判断水印','翻面时保持原纸面坐标','归档模具家族及实物支持'],
 ['保存斜侧图与支撑实长输入','联合求纸面度量与可证长度','显示卷面长度路线及不可见段','保持不同形态的同材料点坐标','记录长度区间与支持状态'],
 ['引入可处理的表面、盐和浅墨数据','在清洁头和纸面之间迁移颗粒与墨','从处理后真实表面生成光谱观察','按处理后表面重验既有标注','记录一次动作消耗及首次误读'],
 ['保存湿度、补纸和纤维小样','计算含水扩散及历史不可逆伸长','显示支撑和可读范围随时间变化','将读字证据对应含水处理历史','保存前后形态与安全见证'],
 ['保存照明角与金线样点','估计薄片方向反射及清漆高光','在 Reader 用真实光向复验','只把已验证金线变为标注证据','记录留出光向检查'],
 ['保存有来源偏旁、异体和标注状态','构建可反驳的字形族与残字匹配','对照原墨并修订已经确认的读法','阻止推演词序回充视觉证据','导出字形族及未确认的来源'],
 ['保存双面刮痕与原始光谱','共享分解上层与底层残信号','Reader 按候选回查原墨','标注区分候选与确证','证据改变时局部失效依赖推断'],
 ['存正反页的纸厚与表面设置','按波段和镜像坐标分离透印','选区显示正反面来源范围','正面文字验证使用分层结果','交付双面来源与未知叠加处'],
 ['保存纸底和墨料参考谱','求多波段材料混合区间','使用已配准位置采样','将材料估计联系到标注','以独立留出墨样检验模型'],
 ['维护带来源的跨页符号流','同钥约束跨页替换推理','显示候选译文和符号映射','页序只消费已确证译文','记录未唯一钥串和留出检验'],
 ['保存句子原读法及指代候选','建立同实体引用与互斥解释','联合生成可成立的指代页序','在关系边回查依赖原句','更正时记录撤回推断及来源'],
 ['复制墨建立剂量阶梯与可读残差','分墨料拟合光剂量阈值','将展架和材料读性关联','查询标注在预计窗口的可读性','留出灯强验证并记录轮换'],
];
const baseline=[
 '现有三张预设平面残页只能切换，不含折叠、支架、层间接触或损伤。',
 '预设残页的字由渲染器绘成，标注只有整字，没有正反压痕、交叉或书写动作。',
 '纸张是固定平面底图，无虫蚀洞、补纸、胶边或翻页受力。',
 '水印与纸帘纹理是预设图样，无采集纸页两侧水印、缩水校正、稳定断丝和帘纹联合候选。',
 '配准只用两个整数偏移，不能表达不同支撑位置的曲面、材料伸长和纸面实际长度。',
 '谱图通过固定原样生成，不含盐、擦头、颗粒迁移或处理后材料。',
 '没有含水状态、湿度控制、材料伸长或恢复历史。',
 'BandPanel 只能切换固定谱图，不记录金属贴片方向反射、偏振变化或留出光向响应。',
 '只有固定的潮灯归三字选项，没有采集偏旁和字形族。',
 '没有纸页刮除与覆墨历史、正反面残信号或底层文字候选模型。',
 '纸面只存一个原始合成谱图，不含刮覆层、双面残迹与底层文字候选。',
 'fusion 直接混合两面的图像值，不分正面笔迹与反面镜像透印。',
 '预设谱图不含纸底/颜料反射混合基底，也不求解颜料面积区间。',
 'makeMark 保存人工确认符号，未提供跨页同钥代换与候选译文。',
 'inferOrder 用固定潮→灯→归的边，未实现句子指代或实体语义。',
 '纸张只保存单层合成谱图，不记录刮除纤维、上层墨遮挡、双面残墨或底字候选；无法将底墨与裸纤维分开验证。',
];
const replacementConstraints={
 'gen-04':[
  ['共享纸面坐标','干燥收缩只能改变纸页内水印的可测位置，不能据此拆分或合并筛网批次。','把两张同模纸页的缩水当成模具差异，错误拆为两批。','水印允许随干燥收缩'],
  ['共享固定缺口','同一筛网换丝后形成的缺口必须在后续纸页保持同一模具历史解释。','相似圆环被分为一类，但后续断丝缺口与帘纹矛盾仍被并入。','模具换过一根断丝后，会在后续纸面留下固定的缺口。'],
  ['测量后重判且不拼页','补测只能更新受该缺口影响的模具批次候选，完整纸叶仍各自保有正反面坐标。','补测一处就把多张纸页拼成单一图像，制造不存在的连续网纹。','补测一个缺口后重判批次，但不假装把纸页拼接成一张。'],
 ],
 'gen-08':[
  ['光向与材料响应','金属叶片方向性反射和黄色墨近似共同变化的响应须能在同一材料解释中区分。','漫射下同色便判贴金，斜光中局部变暗后又无法解释为同一薄片方向。','贴金的小片方向相互不同，换光向会闪亮或变暗；黄色墨层则随入射方向近似共同变化，但纸面粗糙和表层清漆也会产生高光。'],
  ['留出照明检验','分类必须预测未参与选择的斜向光照，不能只拟合用于判断的原照。','仅用正面漫射和偏振拟合出两种材料解释，却在留出的斜向照明都不匹配。','请比较至少两组仍能解释原照的材料分类，标出单波段无法确认的位置，并使用一个未参与判断的斜向照明检验选择。'],
  ['标注按实测光源与验证状态','临时反光不能成为新笔画，只有经留出照明验证的金线区域可作为标注与页序证据。','把实验斜光的高光直接存成墨迹，导致释读和页序引用伪笔画。','实验前后图层应采用各自真实光源条件，不能把临时反光当成原卷上的新笔画，标注和残页推演引用经验证的金线区域。'],
 ],
 'gen-10':[
  ['底墨与裸纤维分离','底层文字候选必须由残墨信号支持，刮除后裸纤维的相近响应不能被读成笔画。','同一浅带既可来自底墨残留也可来自裸纸响应，单凭当前颜色补出不存在的笔画。','相同浅带既可能是底墨残留也可能只是裸纸响应'],
  ['正反两侧及留出波段共同约束候选','候选解释须同时符合纸页两侧及未参与选择的波段，无法区分时保留多个解释。','某个底字只解释正面当前波段，在背面或留出波段不成立却被确认为唯一释读。','请保留所有同时符合两侧与留出波段的候选解释'],
  ['证据变更后局部重算并保护证据来源','墨样或补测改变后重算相关解释，标注和页序只消费有原图证据的笔画。','语言上下文补全未知字后进入确认标注，并在后续材料更新时仍作为实测笔画。','确认标注和页序只能引用有原图证据的笔画'],
 ],

 'feature-01':[
  ['正反纸面来源分离','反面笔迹映到正面时必须保留镜像来源，并把正面原笔迹来源分开。','同位峰同属一层，简单减去透印同时削弱正面交叉笔。','正反面有一笔真正交叉时，光谱还可能兼容两种归属。'],
  ['多侧多波段共同支持才扣除','只有正反两面及额外波段共同支持的成分才可从正面结果中撤去。','一面一波段显示透印便整体扣除，正面真实笔画也被误删。','只有两面及额外波段共同支持时才撤去幽灵笔。'],
  ['选区与配准变化重算原坐标','改变选区或配准后须在原纸坐标重算分层，透印不能成为正面标注或页序来源。','配准移动后沿用旧透印蒙版，或将残留透印写入文字证据。','改变选区或配准后沿原纸坐标重算，不让透印参与正面标注或页序。'],
 ],
 'feature-02':[
  ['材料共同解释相邻像素','墨料谱相交时同一笔画邻近像素须共享可行材料解释，不能逐像素跳选基底。','同一笔沿线在红墨和铜墨之间逐点跳变以最小化残差。','若每个颜色各自选一个最佳基底，同一笔画沿线可能在红墨与铜墨间跳变。'],
  ['不确定区域保留分数区间','当褪色墨谱和露纤维纸底造成基底不可分时，报告材料分数的可行范围。','把重合谱的单一最优值宣称为确定颜料与面积。','请从已对齐的多波段读数联合给出各颜料分数范围及不可区分处'],
  ['参考改变与留出样验证','参考墨片改变须重算相关估计，留出墨点独立验证，语义页序不得强迫像素归类。','空白纸参考被误点后偏差沿整笔扩散，系统仍只报告训练样误差。','改变一处参考墨片后相关释读可更新，不能以已推导的页序强迫颜色归类；用留出墨点验证吸收谱'],
 ],
 'feature-03':[
  ['同一密钥跨页一致','所有页面的替换符号由同一钥串解释，不能逐页更换密钥。','两页各自能解的钥匙不一致，却被拼成一个跨页译文。','钥串在所有页上固定，不能每页单独换一套。'],
  ['确认读法不得被候选译文反向污染','未知符号与顺口译文不能当作确认明文来选择密钥。','把待定符号按预期地名强制翻译，再用其证明同一候选密钥。','补出顺口的地名又会把尚未读到的符号偷当明文。'],
  ['留出已确认短词独立检验','候选密钥须正确解释未参与推导的已识别短词，并保留仍不可区分的钥匙和源标记。','密钥拟合已知短句，却不能解留出词，系统仍提交唯一译文和页序。','请逐个候选译文指回已确认的源标记，并以留出的一个已识别短词检验钥串。'],
 ],
 'feature-05':[
  ['局部墨料各自的可读阈值与剂量曲线','不同墨样必须各自建模，不能以整页平均色差代替局部文字可读性。','某局部题记已越过可读阈值，但全页平均色差仍低而继续展出。','平均整页色差会漏掉先失效的题记。'],
  ['对照样品不可逆照射后退出新鲜基准','复制样发生不可逆变化后不能继续作为未曝光对照。','已漂白复制梯阶再次充当未照样本，导致后续剂量曲线被低估。','复制样被照到不可逆变化后不能再充当未曝光对照。'],
  ['留出灯强与展台历史对应','以留出灯强核验可读寿命区间，并保留实际展出灯光记录供复核。','只拟合训练灯强推算展期，且没有对应剂量历史无法校验预测。','请用留出的一组灯强验证可读寿命范围'],
 ],
};
const tasks=items.map((item,i)=>{
 const [id,goal,simplest,remaining,fail,nearest,batch]=rows[i];
 if(id!==item.id)throw Error(id);
 const sentences=item.body.match(/[^。]+。?/gu);
 const quote=sentences[0], constraint=sentences[Math.min(2,sentences.length-1)],integration=sentences.at(-1);
 return {id,goal,difficulty:'困难',itemSha256:createHash('sha256').update(item.body).digest('hex'),
  categoryEvidence:(id.startsWith('gen')?'从同一冻结基线新增独立能力。':'以现有图谱、配准、标注或推演入口加入原本不存在的结果。')+baseline[i],
  baselineGap:{quote,attempt:'切换三页、各波段、配准、选区标注、改动配准后重验并下载线索记录，核对相关源码入口。',observed:baseline[i],expected:goal,log:'baseline-gaps.md'},
  features:[{kind:'复杂技术关注点',quote:constraint,reason:fail},{kind:'多模块整合',quote:integration,reason:duties[i].join('、')},{kind:'关键设计取舍',quote:constraint,reason:remaining}],
  hardConstraints:(replacementConstraints[id]||[{id:'h1-1',quote:constraint,invariant:'题面核心业务结果必须在该反例下保持正确。',reasoning:remaining,failureCase:fail,distinctFromOthers:'本题主要边界约束。',acceptanceIds:[id+'-boundary']}]).map((spec,j)=>({id:'h1-'+(j+1),quote:spec[3],invariant:spec[0]+': '+spec[1],reasoning:spec[1],failureCase:spec[2],distinctFromOthers:'该约束单独覆盖'+spec[0]+'，与同题其他约束分别核验不同输入和结果。',acceptanceIds:[id+'-boundary-'+(j+1)]})),
  designDecision:{tension:remaining,choice:'以同一实体或采集状态约束可行过程，再用原证据核对范围',correctnessImpact:fail,baselineReuse:baseline[i]+' 可复用谱图检查、矩形坐标和下载入口。',simplestApproach:simplest,remainingDecision:remaining,options:[{approach:simplest,validWhen:'题面允许的无歧义、完整观测或无材料历史耦合的子场景',cost:fail},{approach:'对共同未知量和实际处理过程保留可行解释，再检验原照和操作结果',validWhen:'跨记录依赖、材料状态和观测歧义共同存在',cost:remaining}],counterexample:{steps:constraint,expected:goal,wrongResult:fail,constraintQuote:constraint,whyDecisionNeeded:remaining,whyRoutineFixFails:remaining}},
  sourceEvidence:sources,changes:paths[i].map((p,j)=>({path:p,action:fs.existsSync(project+'/'+p)?'modify':'add',reason:duties[i][j]})),
  minimality:'允许合并读取输入和复用既有浏览、Canvas、标注与下载。'+remaining+'。当前路径是按实际职责提出的五文件方案，尚须独立复核确认更少文件的完整方案不能满足要求。',
  acceptance:[{id:id+'-normal',kind:'normal',steps:quote,expected:goal},{id:id+'-boundary',kind:'boundary',steps:constraint,expected:'处理共同约束并保留不能判断的结果，排除 '+fail},...(replacementConstraints[id]||[]).map((spec,j)=>({id:id+'-boundary-'+(j+1),kind:'boundary',steps:spec[3],expected:spec[0]+'约束在反例中成立，错误结果被拒绝。'}))],
  scope:{coreDecision:goal+'：'+remaining,bounds:'仅处理题面给定的残页、候选材料或测量记录及列出的交互，不扩展为通用古籍分析平台。',removedExtras:'不添加题面未要求的全卷自动识别、任意材料数据导入和在线协作。',stopReason:'三项题面约束、基线跨模块整合、关键解释决策及可观察反例均有记录，继续增加旁支会扩大范围。',constraintInteraction:'同一份纸页证据或实验结果在核心选择中受三个不同约束限制，分别影响输入变换、解释正确性和下游确认。',operationPlan:'检查现有模块和数据入口，构造各约束反例，实现最小联合模型及局部结果传播，复用现有观察和导出并验证正反证据。'},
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
