# coding: utf-8
import json
from pathlib import Path
a=Path(__file__).resolve().parent
base=json.loads((a/'manifest.json').read_text())
scope={
'gen-01':('rejected_research','整块相关噪声可由常规白化后调用现有后验。H1/H2未证明困难，H3已见普通捷径。无完整同语义基准。'),
'gen-02':('pending','区间删失一维解析例已有mean=.2397662312705845、variance=.520426282474389，证明用区间中点代替观测不能直接成立。H1/H2有潜力，H3两路线及多维积分/稀尾/收敛合同未验证。1.750微秒仅一维解析特例，不是完整预算。'),
'gen-03':('pending','二维等式w0+w1=1给退化协方差，约束方向方差严格零。H1/H2有潜力，H3零空间与条件更新两路线尚无完整证据。333ns是返回特例解析答案，不能用为一般算法预算。'),
'gen-04':('pending','修正后的共享校准潜变量使机构间相关噪声不可忽略。集中扩维与边际化例均mean=.4,var=.6，本地积分后融合误得mean=.5,var=.5。H1/H2有困难潜力，H3和真实IPC完整预算待验。'),
'gen-05':('pending','完整缓存列块并在行关闭后校验身份可采用普通方案。H1/H2/H3未证困难；语法与增量公开语义及资源限制尚不齐，无实测预算。'),
'gen-06':('pending','重复方向个别信息量相加为ln2，联合为ln3/2。8选2穷举联合logdet中位1.133ms，只是此固定小规模参照。H1需联合性推导，H2/H3取决于真正选取范围、状态和质量目标，当前普通穷举未被排除。'),
'feature-01':('rejected_research','未知共同噪声尺度的标准共轭预测可直接采用Student-t闭式，普通路线完整适用。H3不足证据，未建立困难跨边界义务及完整预算。'),
'feature-02':('pending','精确十进制仿射组合避免中间1e400溢出及巨大偏移抵消；100次精确有理数映射最终为x+1，中位.490ms。H1/H2有潜力，第二数值路线和流式XML全契约/预算未验证。'),
'feature-03':('pending','未观测协变量候选0和2并非等后验权重；证据权重.5998209102/.4001790898，混合mean=.1600716359,var=.7182624539。H1/H2有潜力，H3完整可行路线及规模/积分预算未验证。2.167微秒仅单观测双候选解析特例。'),
'feature-04':('rejected_research','按查询向量解因子即可得到方差并省去完整逆矩阵，常规路线明显。更低内存和更快本身不能证明H3。无可信困难预算。'),
'feature-05':('pending','近抵消查询真实触发baseline协方差后处理误差2.207920298e-5，实际float输入有理数参照1.0000999911095168。H1有数值推导潜力，H2/H3及全体联合对比接口仍待证明。71.917微秒包含单次原生库调用和有理数oracle，不是候选完整性能预算。'),
'feature-06':('pending','边际证据和先验强度导数可由现有后验势、logdet和迹等常规运算求得，是否存在困难资格/边界/优化耦合尚未知。H1/H2/H3及同语义预算全部待验。')
}
records={}
for tag,(state,reason) in scope.items():
 records[tag]={'researchStatus':state,'assessment':reason,'H1Potential':'未验证','H2Potential':'未验证','H3Potential':'普通路线需排除' if state=='rejected_research' else '待验证',
               'formalP5':'not_applicable_no_prompt','P6':'not_executed','effectiveCalls':None}
out={'independent':True,'baselineSha256':base['snapshotSha256'],'requestedCounts':{'0-1代码生成':6,'Feature迭代':6},
     'formattedCounts':{'0-1代码生成':0,'Feature迭代':0},'candidateCounts':{'0-1代码生成':0,'Feature迭代':0},
     'qualifiedCounts':{'0-1代码生成':0,'Feature迭代':0},'scope':'无最终完整题面，只有独立研究预审。没有正式P5通过或P6轨迹。',
     'evidence':['review-topic.md','review-numeric-preflight.py','review-numeric-preflight.json','review-subset-preflight.md','review-subset-preflight.json'],
     'researchGoals':records}
(a/'review-preflight.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
lines=['# adc-019 独立研究预审汇总','',
'当前只有12个研究槽位。完整题面为0/6与0/6，成文候选和合格数均为0。没有逐题P6实跑，effectiveCalls均为null。以下不构成正式P5验收。','',
'冻结基线 '+base['snapshotSha256']+'。独立复核者未参与源码或题面编写。题材排重覆盖20事件/13项目和26条完整平台正反样本。','',
'| 研究槽位 | 状态与证据范围 |','| --- | --- |']
for tag,(state,reason) in scope.items():lines.append('| '+tag+' | '+state+'。'+reason+' |')
lines+=['','已确认普通捷径的G1/F1/F4保留淘汰记录。其他方向缺少全契约证据时保持待研究，不能将解析特例时间或集中数值核心外推为完整流式/IPC/训练预算。',
'',
'原始数值探针见[数值JSON](review-numeric-preflight.json)，分布式与解析范围见[子复核](review-subset-preflight.md)，题材来源与逐库范围见[题材预审](review-topic.md)。没有新增大规模穷举，已获得的特例足够判断当前证据边界。']
(a/'review-preflight.md').write_text(chr(10).join(lines)+chr(10))
