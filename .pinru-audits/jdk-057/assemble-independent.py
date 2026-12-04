from pathlib import Path
import json,hashlib
a=Path(__file__).resolve().parent
p=a.parents[1]/'origin-project'/'jdk-057'
snapshot=json.loads((a/'snapshot.json').read_text())
report=(a/'independent-review.md').read_text()
report=report.replace('审查中的项目 SHA-256','最终审查项目 SHA-256')
report=report.replace('f9edc998efa26b855e88292e5fce2694e5fd3873e87a57502bf4d9f187ed45b2',snapshot['promptSha256'])
report=report.replace('初次 snapshot.json 的哈希为旧版，最终整理必须更新到审查版本。','已重新核对最终 snapshot.json 和完整题面。')
start=report.index('## feature-02')
end=report.index('## feature-03')
report=report[:start]+'''## feature-02

终稿加入了同一测量仪的有限倾斜误差，山脊一端抬高时另一端同时降低。最简单完整方案对每个可实现山脊、真实球面波束与地转时间轨迹计算联合积分，再传播共同倾斜误差，按指定精度和计算预算给出可证上下界。普通确定山脊下的球面积分只能处理几何确知的场景；独立区间裁剪可以快速给保守界，但逐时各取最坏山脊会把两端同时抬高的不可实现场景拼起来。在预算内，需要对共同几何参数和窄旁瓣暴露时段分配细分，区分已证范围和未决，扩大预算不能推翻此前的有效包络。闭环反例是同一次扫描先扫东端再扫西端，局部最坏抬高方向相反。H1/H2/H3 均有依据。

基线已有 Gaussian 角增益，但不含有限主旁瓣、地平线、绝对时间或山脊相关误差。至少需要 shared/document.ts 保存采集核与误差、scan/model/sky.ts 提供站点/天区变换、tuning/lib/capture.ts 真实曝光积分、analysis/lib/beamBounds.ts（新增）推导可证权重、SkyCanvas 显示覆盖/未决域、log/lib/download.ts 固定当次证据。只在当前绘图层加遮罩不会改变实际采样强度；只改采样端又不能保存或解释未决。#347（693 行）记录观看覆盖、#179（357 行）处理拍摄期间遮挡，均不验带相关地平误差的积分包络。规则 A 未命中。早期单调共同加高版本的反例已淘汰。

'''+report[end:]
report=report.replace('正文“长空档”目前可能混淆两种，建议明确已开窗的长空白和关窗空档分别处理。','终稿已明确连续开窗的空白与关窗未观测的区别，排除了初稿语义缺口。')
report=report.replace('在明确该边界后，H1/H2/H3 有依据。','该边界明确后，H1/H2/H3 有依据。')
s='''五文件必要性存在仍未排除的具体四文件正确路线。新增 analysis/lib/folding.ts 可同时包含局部结果类型、脉冲提取和有限范围周期/相位/计数求解；AnalysisPanel 接收全部 observations 提供输入、折叠和原始窗证据；Workspace 传全部原观测并持有分析历史；LogPanel 展示、回查并下载分析历史。基线原 Observation、filterSpectrum、预算和原谱已经足够生成这些派生结果，日志可从同一不可变 observations 回查，无须改变 capture 或共享文档。该路线遵守模块公开入口即可，通过 analysis/index.ts 的纯转导出不计数。尚无参考实现证明求解或 UI 必须超过单文件行限，因此无法确认第五个业务文件不可省略，necessaryChanges 仅列该四条实质路径，最终 semanticVerdict 为 pending-file-minimality。

'''
where=report.index('## feature-05')
report=report[:where]+s+report[where:]
report=report.replace('当前 F02 H3 待修、F04空档语义待收紧，整套保持待验收，不能将本报告的 13 题语义判断等同于全部完成。','14 题通过当前语义及五文件职责/路径复核，F04 的 H1/H2/H3 和规则 A 成立，但第五必要业务文件存在四文件完整候选反例，继续待核实。全部 15 题仍缺 P6 实跑，整套保持待验收。')
(a/'independent-review.md').write_text(report)
paths=[
[
('shared/document.ts','modify','原始通道边界、响应窗及候选贡献需要明确物理协议，现有Spectrum只有中心时刻和强度数组。'),
('features/tuning/ui/TuningPanel.tsx','modify','录入通道宽度、积分窗、缺频及误差作为实际采集条件。'),
('features/tuning/lib/capture.ts','modify','按通道响应生成真实积分并保留缺测，现中点采样不能支持拖尾跨脉冲。'),
('features/analysis/lib/dispersion.ts','add','联合求可行色散、发射归属与跨通道窗贡献。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','展示候选/留出频带核验且阻止未决事件被确定结算。'),
('features/log/lib/download.ts','modify','固定采集条件和候选范围/缺测证据，现下载只知道旧观察类型。')
],
[
('shared/document.ts','modify','增加站对复数相关和校准读数，强度Observation不能承载物理相位。'),
('features/tuning/model/stations.ts','add','管理站位、校准源和地转采样，区别原单天线receiver。'),
('features/tuning/lib/capture.ts','modify','根据真实站对与积分生成空间相关，而非逐站强度相加。'),
('features/analysis/lib/interferometry.ts','add','在相位和缺基线条件下约束共同天图并预测留出基线。'),
('features/scan/ui/SkyCanvas.tsx','modify','交互检查天图解释、可证位置和源旁瓣支持。'),
('features/log/lib/download.ts','modify','保存每个候选参与站对、误差及校准证据。')
],
[
('features/tuning/model/sources.ts','modify','将现线性drift源扩展为有限Kepler运动和可检出的真实窄带输出。'),
('shared/document.ts','modify','为采集频率范围、接收漂移界和轨道证据定义状态。'),
('features/tuning/lib/capture.ts','modify','下一真实观测时段按所选轨道和接收频段生成实际检出/未检出。'),
('features/analysis/lib/orbits.ts','add','求同时满足全部频率误差和覆盖的轨道族及未来频段。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','比较候选及实际消耗时段的补观核验。'),
('features/log/model/entries.ts','modify','记录被排除的轨道与仍可行族及当次依据，原判定只有文字真值。')
],
[
('shared/document.ts','modify','定义前后级设置、非线性响应范围与测试采集状态。'),
('features/tuning/model/frontend.ts','add','真实前端的二三阶响应及原始带外载波模型。'),
('features/tuning/ui/TuningPanel.tsx','modify','允许分别操作增益、衰减、前滤波和测试注入。'),
('features/tuning/lib/capture.ts','modify','先产生互调再后置过滤，保证带外强峰进入模拟前端。'),
('features/analysis/lib/intermodulation.ts','add','比较源峰/互调的多设置联合解释和安全测试支持。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','显示各峰预测及真源低于检出阈值时的未决。'),
('features/log/lib/download.ts','modify','保存每次实际级序设置与未排除解释。')
],
[
('shared/document.ts','modify','声明线表、允许强度和真实频段检出上限，现Candidate只有单峰。'),
('features/tuning/model/lineCatalog.ts','add','管理可编辑跃迁线表及同一分子的伴线关系。'),
('features/tuning/lib/capture.ts','modify','为新气体来源观测生成可追溯的线混合和遮挡，区别旧单高斯源。'),
('features/analysis/lib/lineMatch.ts','add','联合匹配红移、分量和缺线/未观测差异。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','展示相容分子解释并回查过滤前原谱及补观约束。'),
('features/log/lib/download.ts','modify','保存原判断、更新原因和混合/覆盖不足状态。')
],
[
('shared/document.ts','modify','把实采复线偏振、误差和真实带宽作为独立于显示过滤的采集契约。'),
('features/tuning/lib/polarization.ts','add','带内积分最多三层有限旋转深度的复偏振响应。'),
('features/tuning/ui/TuningPanel.tsx','modify','录入层数/本征偏振边界及可执行窄频补观。'),
('features/analysis/lib/faraday.ts','add','构造全通道共同的可行旋转解释及留出预测。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','查看候选分支、退偏失真及剩余限制。'),
('features/log/lib/download.ts','modify','保留复数证据与真实积分宽度防止重过滤改写物理观测。')
],
[
('features/scan/model/sky.ts','modify','区别天固/地固方向及站点遮挡并与完整扫描位置对应。'),
('features/tuning/model/sources.ts','modify','同一地源发射在不同旁瓣响应中共享幅度身份和允许变化。'),
('features/tuning/lib/capture.ts','modify','按原真实扫描生成主旁瓣和遮挡响应。'),
('features/analysis/lib/sidelobeIdentity.ts','add','联合拟合共同地面解释及天体解释，排除逐峰独立调功率的伪解。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','比较共同解释并触发实际补扫。'),
('features/log/model/entries.ts','modify','把关联扫描和被排除来源纳入可回查日志。')
],
[
('shared/document.ts','modify','存共同时间误差和多站同步曲线及真实空间基线。'),
('features/tuning/model/scattering.ts','add','定义有界屏运动、源尺度与源本身变化的物理响应。'),
('features/tuning/lib/capture.ts','modify','实际产生两方向基线的同时采集与真实留出观测。'),
('features/analysis/lib/scintillation.ts','add','共同拟合屏距、图样速度、时间误差和源变化。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','显示基线预测、未定方向和实际补观。'),
('features/log/lib/download.ts','modify','下载原强度曲线、基线和仍相容的屏/源解释。')
],
[
('shared/document.ts','modify','表达多频相位、群时延和站钟误差边界，旧功率谱无法代替。'),
('features/tuning/model/stations.ts','add','站位及校准源的天区几何时延。'),
('features/analysis/lib/clockSolve.ts','add','在跨频跨源共同约束内求整数周期号及漂移解释。'),
('features/analysis/lib/coherentSum.ts','add','按每套可行时钟解释计算实际弱源相干可用频段与增益。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','留出源验证和切换解释的增益证据检查。'),
('features/log/lib/download.ts','modify','保存原始站对相位、钟未定区间及所用解释。')
],
[
('features/tuning/model/sources.ts','modify','加入具有盘心、倾角与径向速度/遮挡的实际扩展气体盘。'),
('features/scan/model/sky.ts','modify','将多个扫描口投到盘面半径和波束空间支持。'),
('features/tuning/lib/capture.ts','modify','按实际波束积分完整视向速度谱形。'),
('features/analysis/lib/diskRotation.ts','add','共同约束倾角、遮挡及旋转曲线，预测留出扫描。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','点半径回查原谱、覆盖及可证/未决速度。'),
('features/log/lib/download.ts','modify','保存曲线范围和实际扫描谱形而非单一峰转速。')
],
[
('shared/document.ts','modify','保留双天线原复数测量、目标/干扰响应及误差。'),
('features/tuning/lib/capture.ts','modify','实采参考路并生成其漏入的天体信号和缓变干扰。'),
('features/filtering/lib/filter.ts','modify','从真实双路求有界可分离信号及残差，不能简单相减。'),
('features/analysis/model/candidates.ts','modify','事件候选采用同一去噪版本和不可分离可信域。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','比较保留脉冲和近奇异响应下的实际残留。'),
('features/log/lib/download.ts','modify','保存原双路与滤波版本及校准证据。')
],
[
('shared/document.ts','modify','存绝对站点时间、共同倾斜误差及观测积分权重范围。'),
('features/scan/model/sky.ts','modify','计算地转、有限波束和山脊两端关联的真实几何。'),
('features/tuning/lib/capture.ts','modify','以实际曝光轨迹和遮挡生成支持受限的采集，而非中心点Gaussian取样。'),
('features/analysis/lib/beamBounds.ts','add','按共同山脊误差和预算推导可证积分包络及未决时段。'),
('features/scan/ui/SkyCanvas.tsx','modify','显示有效覆盖、贡献和未决域与候选共享结果。'),
('features/log/lib/download.ts','modify','保存采集核、共同几何与当次积分证据。')
],
[
('shared/document.ts','modify','声明校准电压的IQ原样、采样率和实际数字样本及裁幅/量化信息。'),
('features/tuning/ui/TuningPanel.tsx','modify','控制真实量程、增益、位数和抖动参数。'),
('features/tuning/lib/capture.ts','modify','以同一模拟输入完成真实采样量化并产生不可逆数字数据。'),
('features/filtering/lib/filter.ts','modify','后级过滤仅处理量化后的数据，不能补回被裁幅或合阶的信息。'),
('features/analysis/lib/quantizationEvidence.ts','add','比较数字误差、可辨弱脉冲范围与留出数据。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','展示真实数字样本和动态范围缺口。'),
('features/log/lib/download.ts','modify','保留实际量程/位数和无法恢复的观测结论。')
],
[
('features/analysis/lib/folding.ts','add','局部结果类型、脉冲提取和周期/相位/计数可行求解可合理合在一个内聚计算文件。'),
('features/analysis/ui/AnalysisPanel.tsx','modify','录入门槛/漏检约束，展示折叠峰、空白和贡献原窗。'),
('app/Workspace.tsx','modify','传入全部不可变观测，管理分析历史并连接现有滤波和日志。'),
('features/log/ui/LogPanel.tsx','modify','展示、回查及下载带来源的折叠历史。')
],
[
('shared/document.ts','modify','保存扫描方向、原编码器值、共同回差边界及校准身份。'),
('features/scan/ui/ScanPanel.tsx','modify','允许选择完整正反向扫描与点校准源。'),
('features/tuning/lib/capture.ts','modify','产生带机械换向响应的完整扫描实际强度，旧定点采集没有回差过程。'),
('features/analysis/lib/backlash.ts','add','共同估计可迁移机械误差和真实双峰空间结构。'),
('features/scan/ui/SkyCanvas.tsx','modify','依据有据修正更新天区位置，并保留原编码器支持。'),
('features/log/ui/LogPanel.tsx','modify','关联原始扫描与当时修正，真实观测耗时保持可查。')
]
]
kinds=['多模块整合','关键设计取舍','复杂技术关注点']
text=(p/'jdk-057_提示词_1203.md').read_text()
import re
sections=re.split(r'^\*\*(?:0-1代码生成|Feature迭代)\*\*\s*$',text,flags=re.M)[1:]
bodies=[m.group(1) for section in sections for m in re.finditer(r'^\d+\. 【困难】(.+)$',section,re.M)]
rows=[]
for i,cs in enumerate(paths):
    tid=('gen-' if i<10 else 'feature-')+f'{i+1 if i<10 else i-9:02}'
    segment=report.split('## '+tid+'\n')[1].split('\n## ')[0].strip()
    normal=' '.join(segment.split('\n\n')[:1])
    shortcut=' '.join(segment.split('\n\n')[1:])
    changes=[]
    for file,action,reason in cs:
        file='src/'+file
        exists=(p/file).is_file()
        assert exists==(action=='modify'),(tid,file,action,exists)
        changes.append(dict(path=file,action=action,reason=reason))
    ispending=tid=='feature-04'
    rows.append(dict(
      id=tid,itemSha256=hashlib.sha256(bodies[i].encode()).hexdigest(),
      difficultyGates=dict(H1=True,H2=True,H3=True),actualDifficulty='困难',
      semanticVerdict='pending-file-minimality' if ispending else 'pass',
      simpleSolutionSuffices=False,baselineCapability='absent',
      category='0-1代码生成' if i<10 else 'Feature迭代',ruleA='clear',
      designDecisionAnalysis=normal,shortcutAnalysis=shortcut,
      necessaryChanges=changes,
      fileMinimality='pending-four-file-counterexample' if ispending else 'supported-by-actual-module-boundaries',
      p6Verdict='pending',p6Analysis='无独立隔离解题轨迹，当前仅预审，不填写有效调用或排除数量。'
    ))
(a/'review-tasks.json').write_text(json.dumps(dict(reviewer='/root/audit_057',**snapshot,tasks=rows),ensure_ascii=False,indent=2)+'\n')
print(snapshot)
print('reviewed',len(rows),'semantic pass',sum(x['semanticVerdict']=='pass' for x in rows))
