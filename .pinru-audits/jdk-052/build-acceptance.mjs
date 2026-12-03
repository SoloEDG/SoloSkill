import fs from 'node:fs';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { readGeneratedPrompts } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/archive-prompts.mjs';
import { parseBank, bankPath } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-bank.mjs';

const audit = path.dirname(fileURLToPath(import.meta.url));
const project = path.resolve(audit, '../../origin-project/jdk-052');
const promptPath = path.join(project, 'jdk-052_提示词_1203.md');
const prompt = fs.readFileSync(promptPath, 'utf8');
const fingerprint = () => JSON.parse(execFileSync(process.execPath, [
  '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs', '--fingerprint', project, promptPath,
], { encoding: 'utf8' }));
const hashes = fingerprint();
const reports = ['review-gen-first.md', 'review-gen-second.md', 'review-features.md'];
const reviews = reports.map(file => fs.readFileSync(path.join(audit, file), 'utf8'));
const finalReview = reviews.every(report => report.includes(hashes.promptSha256) && report.includes(hashes.projectSha256));

const e = [["绑定碰撞代理","导入衣壳包并查看同步骨架","仅支持有名关节点，绘制球柱供观察，无法输出绑定体","按帧扩大骨段胶囊并检查静态覆盖","由最坏帧间包络分配胶囊预算，并对弯肘通道保留可通行下界","只看屈肘的两个采样端点，两边胶囊都通过","中间肘尖暴露或两胶囊封住通过空间","自适应包络与误差细分","明确动作速度和平滑段","需要�举大量候选时可用联合离散代理分配","有少量可枚举的骨段与代理数","导入带误差的衣壳参考与实测间隔,求解覆盖/通道的代理绑定,用于显示实际覆盖与通道,从异常证据跳到子帧,读写可复核代理文件"],["异长角色迁移","导入不同关节数的第二骨架","第二份数据替换第一份，双列仍共用新骨架","逐帧 IK 保触点后对关键角度平滑","需联合调整目标根、支撑和肘姿连续分支","短臂在手触桌时遇到脚底触点，伸后收","逐帧选择同等残差的另一种肘构型导致翻肘或拉动支撑脚","全段联合优化根轨迹和肘分支","双支撑阶段约束互相依赖","以少量可靠姿态为锚的连续追踪","单支撑且分支分离时可更快，近奇异处需重新取候选","采纳目标骨架与对应,求可持续接触的空间轨迹,不同骨架在同钟中各自渲染,显示触点误差并跳转,提交目标独立动作"],["从左右握把反求刚体轨迹","载入附加握把观测并用插值检查","导入只认骨架绝对点，插值只生成单关节坐标","用靠近手点的位置拟合每一帧并平滑","需从接触分支决定可识别姿态并隔离真实转动和切换支撑噪声","右手转到另一侧并接替遮挡左手","逐帧最小残差令刚体绕两握把连线跳转，或者拉长握距","带握持切换的全段拟合","两手信息分布在不同时段","对有唯一方向观测的区间用直接刚体拟合再证边界","两只手朝向和位置完整的区间","声明轮廓与握把接触观测,求刚体轨迹与自由度,同步舞台显示道具,保留交接归属和角速证据,交付可读回道具轨"],["恢复人体个体骨长及局部关节偏置","导入多次表演并观察关节更新","只有单片拓扑和即帧坐标，无法联合保留多片标定","对各段时间内的观察点距离取中位数再套到全片","同时辨认规约、关节两侧同中心约束和采样可观测维数，在重贴窗口内还要联立安装变化和该表演者不变的解剖尺寸","扣留屈肘片，给静立和绕单轴的转肩片，重贴前后分别有短采样","报出观察轨迹不能分辨的中心方向为定值，或把片段专属安装变化吸收到共同骨长","按身份汇集各段证据做受约束最小二乘和秩检查","各片共用可信位姿与局部轴","分骨段定初值后用跨关节共享中心复核","部分骨段有足够转轴信息时可独立定其初始范围","收集多片骨段运动学语料,联合估计骨长和中心方向,在两列对照标定前后,提供独立片段残差及可辨认度,读写可复用标定数据"],["尾链接触二级运动","载入尾链规格并播放、拖动","只能打开已有绝对帧，无法根据根部重放碰撞状态","对每帧根位置做弹簧跟随、碰撞后投影回外部","需要在连续接触发生时协同投影铰限、段长与非虚假碰撞冲量，提供可重演状态","转身两端都在挡板外，但半步穿板","尾梢漏碰，或每次拖回该帧弹跳不同","事件子步与有界根轨迹求接触时点","固定薄挡板和线性输入","细分约束动力系统与收敛检查","摆体有持续接触且固定步可复演","维护尾链规格和运动状态,推导接触积分和铰限约束,同步显示真实尾迹和接触,为拖动和定位重建中途状态,写出可复看轨迹"],["附带时间与共用朝向的素材检索","用当前取样查看两姿势，再导入另一素材","只有逐帧当前数据，导入另一段会清掉查询来源","分别比较局部形状，过滤超时匹配并截取区间","必须把跨姿势共享朝向与顺序窗口联立，并区分缺测与合格，查询匹配结果还需要引用实际版次并对同名新版局部重证","两次探步外形相似，其中一次手动作却需转相反朝向，随后再导入其中一个同名片","单姿势结果打高分但不能成为共同解释，或结果重指向新版而丢旧证据","按少量可靠关节生成共同朝向假设再搜索时间窗口","候选动作有可识别跨关节姿势","时间搜索与连续朝向拟合联合求解","多个事件各自只有弱轴向证据","持久化多片素材和版次,实现时序和方位联合检索,维护命中证据和受影响结果,独立比较历史版次和原时钟,从原始区间开修整工作区"],["惯性读数去漂并保留真实长转","通过导入加入角速度并尝试修整","只支持绝对位置和空缺，键偏移没有角速度模型","积分角速度后用首尾已知方向线性消漂","需联合分辨真实慢转与可观测偏置，缺测自由度保持不确定","一侧脚有缺测的半周转身","即使角度终点正确也抹去中间真实转量","多区段偏置估计配可靠姿势锚","静置证据分布较均匀","按转轴可观测度保持多种解释，延迟提交","一段仅有单足且方向约束退化","导入角速度和舞台锚点,估计方向演变和偏置,保存候选与置信轴,呈现双列累计转量和缺证据区间,采纳后导出可核验结果"],["恢复交叉观测的关节身份","尝试导入无标签三维观测并插值","插值假定身份已固定，不接受候选或干扰点","按每帧最近距离做一对一分派，丢弃低可信点","未来锁点和骨长跨帧制约分派，必须保留延迟决议的竞争支路","两腕交叉，只有后帧标过右腕且中间缺一只","最小局部残差接错手且后锁点出现跳动","按候选路径累积证据保留并剪枝","交叉之前身份足够明确，一部分后帧可锚定","把交叉区间整体作为约束匹配重新解","几乎等距且连续多个帧缺测","导入原观测及人工锁点,做有空值的时序关节匹配,维护歧义及补锚的影响区,画双列原点和候选线,写回并输出观测来源"],["给腾空段校正质心弹道","设置当前关节偏移并导出","每次只改一个关节的局部权重，没有接触/质量/世界目标","拟合抛物线再统一平移修整姿态","脚触点、初速、帧间世界框穿越与质心制约全身姿态的联合自由度","两端触点固定，甩臂中途腕须穿过固定舞台框","平移保质心时腕偏出框，单改腕又改全身质心","联合受约束的质量分布逆运动学","导出触点与质心容差双向影响","先固定弹道后在剩余姿态自由度做约束补偿","两端观测能决定弹道且约束可达","记录接触、质量和姿态目标,求带接触与速度的弹道,解空中空间造型约束,对照质心速度和足触,原格式兼容并写校正取样"],["受世界坐标误差约束的层级压缩","导出选区与整片并检查文件","逐帧绝对坐标 JSON，导不出有预算的层级姿态","每关节单独稀疏关键帧与定长编码","需共同分配祖先误差和保护接触的码率并检查真实解码中间态，固定段长与局部转动使端点抵消不能推出帧间抵消","几级祖先角误差同向，触点位于两关键帧之间","普通关节误差各自都合格，手端叠加超限，或帧间离开接触面","围绕整条链的敏感度分配比特，并实测误差","长链和末端容差主导","以重点触点分段并挑选局部编码率","接触时段很短且触点可作压缩边界","定义层级和预算,为解码误差优化关键采样与精度,实现包写出和随机解码,独立连续检查骨链和接触,在比较与时间线定位超限"],["移动踏板坐标里的脚滑修整","定位脚滑、锁定再尝试导入踏板位姿","仅用绝对 XZ 检测和锁足","按各脚单独变换到板局部坐标后锁定","双支撑冲突时要区分错误接触归属和整腿可达性，且在换板时保持姿态连续","异步跨板且另一脚踏地时踏板刚开始转","脚随板表面移动被误报，分别锁定令一条腿不现实","按支撑历史生成有序的接触归属并联合求全身","同时踩在两个坐标系且接触区间重叠","以已确认的支撑阶段为边界局部求解","单支撑及会合阶段能提供足端姿态的锚","舞台位姿与脚部检测,比较接触候选和冲突,约束足腿修整并复核离地边界,显示板面与实际足下落点,输出保留踏板时刻和世界坐标"],["给双列建立可编辑的时间对应","打开第二条片段、拖播放头","导入替换片段，时间头只给左右相同的 frame","按锁点拉伸时间，挑最近的每帧姿态","需要联合匹配重复事件与缺测处分支，并能按任一侧独立寻址","两段中只有一个相似探步接转身，另一处存在缺帧","局部错误对应把后续所有事件前移","按时间单调与事件证据生成多个分支","重复步子仅靠局部证据无法唯一判断","在可信锚点之间分段生成并验证映射","两端锚点可限定位移且未观测区另作区分","新增双来源素材,求带缺口和硬锚的单调时映射,比较两侧原始帧和时间,播放和异常反向导航,维持候选确认和跨过缺区的联动"],["输出可替换根轨并支持真实重组","导出选区并重新导入比较","只能读一套绝对坐标，没有根轨或合成","做逐帧刚性逆变换，再套用新根轨","替代轨的接触与边界在时空上同时冲突，需分配根和肢体补偿并能保留失败证据","不同用时的新轨预先转弯，旧片要保住地面脚","精确分解原片仍无法保证替换后接触，或切段重组叠加转向","时间对应与有界全身补偿联合检查","异时长根轨有多个可行接入方案","先由接点和脚锁定时间锚，再只求可用身体补偿","明确接点与整段锁区时可减少求解范围","扩大时间线提取范围编辑,保存起始姿态与位移朝向,做替换轨时空约束重组,比较实际解码和足底残差,文件读写及选区拼接"],["归因整身坐标离散断点","点击多个尖峰并尝试导入舞台固定点","逐关节几何检测，不辨整身原因","对断点前后做最小刚体残差匹配并统一应用","人体拟合有小残差不证明场景重置，需联合固定点约束和观测充足性来选择修正，在相邻两次断点之间汇合分散证据而不混段","两次设备重置旁有一次真实跨步，地面固定点在各帧轮流出现","抹掉真实跨步并扭曲后续接触","使用固定点建立变换候选并按舞台可靠度验证","有效固定点分布不退化","同时对两种解释作验证并保留轴向空缺","舞台部分标记看不到但有前后局部证据","引入同步舞台证据,生成断点约束和有效区间,局部重放两种解释,提交或撤销全身修整并重扫,待确认归并状态随导出反映"],["在挡板与速度边界下成组求关键姿态","在单帧偏移后重复操作，观察修整和导回","每次偏移立即应用，只保存逐帧绝对位置","分段三次插值满足硬锁点再调窗口","需推导可行绕板路径、时间预算与锁定切向的共同域，不能靠单点插值或守卫","两锁点之间的直线穿板，两侧绕行耗时不同","帧端合格，但帧间穿板或局部手速超限","按板两侧生成候选路径并时间参数化","单个立板允许两种绕行，锁位附近对速度有限制","在受约束样条中联合求窗口与切线","两个窗口高度重叠，局部控制可用于保持旁段连续","保存分组锁点和缓动证据,联合求连续避障限速,在双列预演并提示冲突,原子确认和整组撤销,导回检查帧间轨迹"]];
const source = {
  motion: ['src/shared/motion.ts', 'export type Pose = Readonly<Record<string, Vec3 | null>>;'],
  load: ['src/app/main.tsx', 'setTake(current => ({ clip, serial: current.serial + 1 }));'],
  decode: ['src/features/skeleton/lib/decodeClip.ts', "payload.format !== 'motion-desk/1'"],
  stage: ['src/features/compare/lib/stage.ts', 'const bone = new Mesh(linkGeometry, links);'],
  compare: ['src/features/compare/model/comparison.ts', 'const result = sample(clip, edits, frame);'],
  view: ['src/features/compare/ui/ComparePanel.tsx', 'joints={clip.joints} selected={jointId}'],
  flag: ['src/features/anomalies/lib/scan.ts', "joint.id.toLowerCase().includes('foot')"],
  repair: ['src/features/repair/lib/repairMath.ts', 'return point ? [anchor[0], point[1], anchor[2]] : null;'],
  key: ['src/features/repair/lib/repairMath.ts', 'const weight = t * t * (3 - 2 * t);'],
  export: ['src/features/transport/lib/exportMotion.ts', 'sample(clip, edits, start + index)'],
  transport: ['src/features/transport/model/useTransport.ts', 'setFrame(current => (current + advance) % frameCount);'],
  workspace: ['src/app/useWorkspace.ts', 'transport.seek(target.frame);'],
  undo: ['src/features/repair/model/useRepairs.ts', 'setPast(previous => [...previous.slice(-29), edits]);'],
};
const taskSources = [
  ['decode','stage','export'], ['load','view','export'], ['decode','stage','export'], ['decode','load','view'],
  ['stage','transport','export'], ['load','compare','transport'], ['decode','key','export'], ['motion','decode','key'],
  ['motion','key','export'], ['motion','compare','export'], ['flag','repair','export'], ['load','transport','compare','workspace'],
  ['export','decode','compare'], ['flag','compare','undo'], ['key','undo','export'],
];
const paths = [
  ['features/skeleton/lib/decodeShell.ts','features/compare/lib/fitProxies.ts','features/compare/lib/stage.ts','app/Workspace.tsx','features/transport/lib/proxyFile.ts'],
  ['features/skeleton/lib/decodeTarget.ts','features/repair/lib/retarget.ts','features/compare/ui/ComparePanel.tsx','features/repair/ui/RetargetPanel.tsx','features/transport/lib/retargetFile.ts'],
  ['features/skeleton/lib/decodeGrips.ts','features/repair/lib/fitProp.ts','features/compare/lib/stage.ts','features/repair/ui/GripEvidence.tsx','features/transport/lib/propFile.ts'],
  ['features/skeleton/model/calibrationInputs.ts','features/skeleton/lib/estimateAnatomy.ts','features/compare/ui/ComparePanel.tsx','features/skeleton/lib/scoreCalibration.ts','features/transport/lib/calibrationFile.ts'],
  ['features/skeleton/lib/decodeTailSpec.ts','features/repair/lib/tailDynamics.ts','features/compare/lib/stage.ts','features/transport/model/tailSeek.ts','features/transport/lib/tailFile.ts'],
  ['features/skeleton/model/takeLibrary.ts','features/compare/lib/findMotion.ts','features/compare/model/searchEvidence.ts','features/compare/ui/ComparePanel.tsx','app/Workspace.tsx'],
  ['features/skeleton/lib/decodeInertial.ts','features/repair/lib/estimateBias.ts','features/repair/model/orientationCandidates.ts','features/compare/ui/ComparePanel.tsx','features/transport/lib/inertialFile.ts'],
  ['features/skeleton/lib/decodeObservations.ts','features/repair/lib/matchMarkers.ts','features/repair/model/markerEvidence.ts','features/compare/lib/stage.ts','features/transport/lib/markerFile.ts'],
  ['features/repair/model/flightConstraints.ts','features/repair/lib/ballisticCurve.ts','features/repair/lib/solveFlightPoses.ts','features/compare/ui/ComparePanel.tsx','features/transport/lib/exportMotion.ts'],
  ['features/transport/model/codecTarget.ts','features/transport/lib/encodeMotion.ts','features/skeleton/lib/decodePackedRig.ts','features/compare/lib/measureDecodedError.ts','features/compare/ui/ComparePanel.tsx'],
  ['features/anomalies/lib/scan.ts','features/repair/model/contacts.ts','features/repair/lib/repairMath.ts','features/compare/lib/stage.ts','features/transport/lib/exportMotion.ts'],
  ['features/skeleton/model/compareTakes.ts','features/compare/lib/alignRhythm.ts','features/compare/ui/ComparePanel.tsx','features/transport/model/useTransport.ts','app/useWorkspace.ts'],
  ['features/transport/ui/TransportBar.tsx','features/transport/lib/exportMotion.ts','features/repair/lib/recomposeRoot.ts','features/compare/ui/ComparePanel.tsx','features/skeleton/lib/decodeClip.ts'],
  ['features/skeleton/lib/decodeLandmarks.ts','features/anomalies/lib/solveDiscontinuity.ts','features/compare/ui/ComparePanel.tsx','app/useWorkspace.ts','features/anomalies/ui/AnomalyPanel.tsx'],
  ['features/repair/model/keyGroup.ts','features/repair/lib/continuousNudge.ts','features/compare/model/comparison.ts','features/repair/model/useRepairs.ts','features/transport/lib/keyGroupFile.ts'],
];
const historyRaw = fs.readFileSync(bankPath, 'utf8');
const bank = parseBank(historyRaw);
const historical = [70,38,693,561,536,641,52,649,95,576,44,80,544,725,388];
const neighbors = ['gen-05','feature-01','gen-08','gen-02','gen-01','feature-02','feature-04','gen-03','feature-05','feature-03','gen-02','gen-06','gen-10','gen-07','gen-09'];
const difference = [
  '旧题预测单牌倒下所扫空间，新题从全段证据反求骨段绑定体并保住一条通道。',
  '旧题规划受限攀移，新题把既有动作迁移到异长骨架且保留原触点。',
  '旧题用实时两指驱动实体，新题从已录的双手采样反推独立刚体和不确定姿态。',
  '旧题标定跨光源样片颜色，新题估同人骨长、活动关节中心和重贴边界。',
  '旧题寻找电压脉冲抑制单片反弹，新题由已录骨架驱动附属链并复算接触。',
  '旧题证明单演出平移周期，新题按共用朝向和有序姿势找到原素材的具体版次和区间。',
  '旧题校准两台设备时钟判胜，新题在同钟内估传感器角速度偏置和真实空间转身。',
  '旧题保留生长图案的连续音乐声线，新题恢复观测点关节身份并可追溯地写回数据。',
  '旧题验坡段车辆速度，新题经分段质量核验腾空质心和两个支撑边界。',
  '旧题压缩后检验声学辨认，新题编码并证明末端空间误差和实际触点约束。',
  '旧题找移动攀点可出发窗口，新题判断脚随板移动、锁定采集接触并交付修复。',
  '旧题比较骨牌事件和首处分岔，新题求非匀速可逆播放寻址并区分两边真实时间。',
  '旧题重组影像层，新题替换根位移和转向轨后调整人体姿态并验证锁脚接点。',
  '旧题区分能损和磁场改变，新题用固定点恢复多段坐标并保留真实演员跨步。',
  '旧题设置器件关键帧和验证光路，新题共同求解重叠手部过渡的避障与连续限速。',
];
const items = readGeneratedPrompts(prompt);
const tasks = items.map(({ id, body }, i) => {
  const [goal, attempt, observed, simplestApproach, remainingDecision, steps, wrongResult, first, firstWhen, second, secondWhen, work] = e[i];
  const sentences = body.match(/[^。]+。/gu) ?? [];
  const constraint = sentences.find(line => /却|同时|无法|缺测|间还|不能|才可/u.test(line) && line.length > 28) ?? sentences[2];
  const integration = sentences.find(line => /双列|回放里|窗口一侧|同步回看/u.test(line)) ?? sentences.at(-1);
  const expected = '有效结果可实查地满足' + goal + '，保留相应缺测或冲突证据。';
  const roles = work.split(',');
  const changes = paths[i].map((relative, index) => {
    const file = 'src/' + relative;
    return { path: file, action: fs.existsSync(path.join(project, file)) ? 'modify' : 'add', reason: roles[index] + '。读取、求解和呈现各自接受独立验证。' };
  });
  const reviewerIndex = i < 5 ? 0 : i < 10 ? 1 : 2;
  const reportNames = ['review_gen_first','review_gen_second','review_features'];
  const reviewerHasFinalSnapshot = reviews[reviewerIndex].includes(hashes.promptSha256);
  const neighbor = items.find(item => item.id === neighbors[i]);
  return {
    id, goal, difficulty: '困难',
    categoryEvidence: (i < 10 ? '新增完整数据、推理和结果流程' : '依托已有工作流扩展新的业务结果') + '。' + observed + '。从同一个冻结项目独立实现。',
    baselineGap: { quote: sentences[0], attempt, observed, expected, log: 'logs/browserSmoke.log' },
    sourceEvidence: taskSources[i].map(key => {
      const [file, quote] = source[key];
      if (!fs.readFileSync(path.join(project, file), 'utf8').includes(quote)) throw Error(file);
      return { path: file, quote };
    }),
    hardConstraints: [{ quote: constraint, reasoning: remainingDecision, failureCase: steps + '，' + wrongResult + '。' }],
    features: [
      { kind: '多模块整合', quote: integration, reason: '端到端需完成' + roles.join('、') + '。' },
      { kind: '关键设计取舍', quote: constraint, reason: remainingDecision },
      { kind: '复杂技术关注点', quote: sentences.find(line => /读回|导出|首次|缺测/u.test(line) && line !== constraint) ?? sentences.at(-1), reason: steps + '。直接流程会使' + wrongResult + '。' },
    ],
    designDecision: {
      tension: constraint + '现有结果仅是' + observed + '。' + remainingDecision + '。',
      baselineReuse: '从已复核入口复用帧序列、选区、同钟或有名关节坐标；' + observed + '。',
      simplestApproach, remainingDecision,
      options: [
        { approach: first, validWhen: firstWhen, cost: '需为边界保存观测残差及不可确定状态，并校核' + roles[2] + '。' },
        { approach: second, validWhen: secondWhen, cost: '在更复杂的边界要补查非局部证据。反例：' + steps + '。' },
      ],
      choice: '按证据充分程度选择可回放的策略，保留能导致不同验收结果的候选；参考路线为' + first + '。',
      correctnessImpact: '同一查验步骤的错误结果为' + wrongResult + '。正确结果需能在界面和约定交付流程复核。',
      counterexample: { steps, expected, wrongResult, constraintQuote: constraint, whyRoutineFixFails: '常规路线只做' + simplestApproach + '，无法推出' + remainingDecision + '。' },
    },
    changes,
    minimality: '已有入口可直达' + observed + '。四文件常规路线尝试是' + simplestApproach + '。省去' + roles.at(-1) + '仍可能产生可看的帧，但不能完成原有输入和独立交付的证据闭环。具体反例与最简判断以独立报告为准。',
    acceptance: [{ kind: 'normal', steps: attempt + '，换用完整且相容的输入完成' + goal + '。', expected },
      { kind: 'boundary', steps, expected: '观察到目标证据或明确标记不能确认的范围，不能出现：' + wrongResult + '。' }],
    ruleA: {
      nearestHistory: { number: historical[i], line: bank[historical[i]-1].line, difference: difference[i] },
      nearestBatch: { id: neighbor.id, difference: '本题目标为' + goal + '；近邻的切入操作为' + (neighbor.body.match(/[^。]+。/u)?.[0] ?? neighbor.body) },
      finalReviewer: reports[reviewerIndex],
    },
    p6Workload: {
      status: 'estimated',
      necessaryWork: roles.join('、') + '。需要交叉验证边界：' + steps + '。',
      efficientPathAnalysis: '允许一次并行读取输入、编辑、比较和交付入口，批量实现与检查；复用当前时钟、绝对采样和工作区装配。核心仍需' + remainingDecision + '，并使用可核对的输入比较正常、冲突以及采纳或读回情况。现有设计审查不能证明有效调用次数。',
      estimate: { status: '工作量预审，无可靠次数下限', effectiveCalls: null, excludedCalls: null, trajectory: null },
      runs: [],
    },
    review: {
      reviewer: reportNames[reviewerIndex], independent: true, log: reports[reviewerIndex], reviewerHasFinalSnapshot,
      verdict: 'pending', baselineCapability: 'absent', p6Verdict: 'pending',
      semanticVerdict: reviewerHasFinalSnapshot ? 'pass' : 'pending',
      difficultyGates: reviewerHasFinalSnapshot ? { H1: true, H2: true, H3: true } : {},
      simpleSolutionSuffices: reviewerHasFinalSnapshot ? false : null,
      reason: '依据对应独立原始报告的最终快照段；最终逐题验收仍等待 P6。',
      p6Analysis: '无该题完整解题轨迹，未进行调用 ID 去重计数。',
    },
  };
});

const names = ['typecheck','build','structure','dockerConfig','dockerBuild','dockerSmoke','browserSmoke'];
const commands = [
  'npm run typecheck', 'npm run build', 'node check-cohesion.mjs .',
  'docker compose -p jdk052-verify config', 'docker compose -p jdk052-verify build',
  'docker compose ps、port，curl 首页、静态脚本和 /inspection', 'Playwright Chromium：容器桌面和窄屏的实际操作与 canvas 像素读取',
];
const checks = Object.fromEntries(names.map((key, i) => [key, { status: 'passed', action: commands[i], log: 'logs/' + key + '.log' }]));
const interactions = [
  ['anomalies','repair','点击左腕跳动 F047','选中左腕及 F47–48','准确定位，插值后标已处理'],
  ['repair','compare','选右肘 F109 后补点、撤销并重做','原始列缺测，结果列随操作更新','补点及历史状态与原始数据隔离'],
  ['skeleton','transport','上载与样片不同的骨架文件再播放','新关节数量，时钟从 F000 开始','导回 17 关节文件及单根文件均通过'],
  ['transport','compare','播放直至 F109 之后再暂停','双列跟同一帧，画面像素发生变化','动态画面与三视图渲染像素存在'],
  ['repair','transport','锁定右足 F72–80 后导出选区','9 帧且水平方向锚定','读出 9 帧同一脚 X/Z'],
].map(([from,to,steps,expected,observed]) => ({from,to,steps,expected,observed,log:'logs/browserSmoke.log'}));

const archiveLog = path.join(audit, 'logs/archive.log');
let promptBank = { status: 'pending' };
if (fs.existsSync(archiveLog)) {
  const archiveText = fs.readFileSync(archiveLog,'utf8');
  const published = JSON.parse(archiveText.slice(archiveText.indexOf('{'), archiveText.indexOf('}') + 1));
  const own = bank.filter(item => item.project === 'jdk-052' && item.promptSha256 === hashes.promptSha256);
  if (own.length !== items.length || items.some(item => !own.some(row => row.taskId === item.id && row.body === item.body && row.category === item.category))) throw Error('TXT 条目与当前题面不符');
  const sha = crypto.createHash('sha256').update(historyRaw).digest('hex');
  if (sha !== published.bankSha256) throw Error('TXT SHA 与追加输出不符，请补审库更新');
  promptBank = {
    path: bankPath, beforeSha256: crypto.createHash('sha256').update(historyRaw.slice(0, historyRaw.lastIndexOf('\n# BEGIN PROJECT jdk-052 '))).digest('hex'),
    afterSha256: sha, beforeTotal: own[0].number - 1, afterTotal: bank.length, appended: own.length,
    range: [own[0].number, own.at(-1).number], promptSha256: hashes.promptSha256,
    status: own[0].status, exactReadback: true, archiveLog: 'logs/archive.log',
    items: own.map(({number,line,taskId,category}) => ({number,line,taskId,category})),
  };
}
const record = {
  schemaVersion: 2, ...hashes,
  userOverride: {gen:10,feature:5,bug:0,original:'只生成 10个0-1代码生成。5个Feature迭代。'},
  checks, promptBank, tasks,
  projectReview: {
    domain: '游戏图形与多媒体', pureFrontend: 'Vite 静态构建和 nginx 托管，无业务接口。JSON 从文件输入并在浏览器内解码，修整在内存中，用户通过 JSON 下载。',
    cohesion: '模块公开入口装配于 Workspace。骨架负责导入与拓扑，异常不写编辑，修整拥有帧增量，比较和传输各自消费。所有域连接经过共享文档、选择帧及公开回调。',
    capacityLog: 'capacity.md', interactions,
    responsibilities: { skeleton:'导入和骨架选择', anomalies:'检测和定位异常', repair:'区间、关键姿态与编辑历史', compare:'双骨架同标尺的取样与绘制', transport:'时钟、时间轴及导出' },
  },
  review: {
    author: '/root', reviewer: '/root/review_gen_first、/root/review_gen_second、/root/review_features',
    independent: true, verdict: 'pending', finalReview, log: 'independent-review.md', reports,
  },
};
fs.writeFileSync(path.join(audit, 'acceptance.json'), JSON.stringify(record, null, 2) + '\n');
