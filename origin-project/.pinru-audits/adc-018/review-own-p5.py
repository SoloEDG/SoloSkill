import json
from pathlib import Path
p=Path(__file__).resolve().parent
man=json.loads((p/'prompt-manifest.json').read_text())
hashes={t['id']:t['bodySha256'] for t in man['tasks']}
rows={
'gen-01':('pending',['pass','pass','pending'],
'行列实际质量改变后成本梯度、两侧相对熵和边熵共用同一未归一化计划，零边际与正则收敛互相制约。',
'输入测度到求解实际行列质量再到学习尺度，未收敛必须阻断整步更新。',
'完整最简路线为广义对数缩放并使用实际计划的包络导数；另一原始空间/对偶求解路线尚无独立正确参照及补偿反例，不能只以乘法与对数数值表示作为两路线。',
'74.31ms由同尺寸300轮relaxed参考翻倍，有该尺寸计算来源；参考没有完整目标、残差资格和训练，全部目标尚待独立复验。'),
'gen-03':('pending',['pass','pass','pending'],
'所有匹配共用未知中心边际，每组自身质量和组合权重必须同时满足，分组独立最优后平均不能保证共同最优。',
'共同中心作为多份求解的列边际并控制全局目标及可用资格。',
'最简路线为带共享中心的标准缩放，另一凸目标优化路线需要约束与零支持处理证据，当前无两条完整路线和不同正确性补偿。',
'8.99ms有12支持两组的barycenter参考来源；参考只返回中心，不返回各组计划、目标与公开诊断，完整目标预算待验。'),
'gen-05':('pending',['pass','pass','pending'],
'每个点有邻边仍可整体不可行，Hall子集约束和允许边上的强制零质量决定不同资格；固定轮稀疏参考在三角允许图上残差8.32e-4。',
'可行性见证、支持约束、数值收敛与训练接纳共用输入身份，不能把未收敛当不可行。',
'可行流支持简化后求解和原始约束优化两条路线理论上有不同正确性义务，但当前只有全允许数值参考，没有完整子集见证/强制零支持原型，H3证据不足。',
'90.45ms来自全允许24x20参考，适用于题面全允许计时范围；不可行性见证和强制零边另待验证。'),
'feature-01':('pending',['pass','pass','pending'],
'上下界与精确总匹配量共同约束活跃集合，零总量、饱和与未匹配身份影响尺度梯度资格。',
'计划与剩余量同时返回训练消费，真实边熵必须保持，虚拟边若有熵会改变实际最优点。',
'最简完整路线为三约束KL投影并保持修正因子，另一带适当无熵虚拟容量的路线尚未实际验证。不能用省掉修正的明显错误方法充作合理设计。',
'147.71ms有24x20、总量0.7的300轮partial参考，但未测完整残差/目标/学习链资格。'),
'feature-04':('fail',['fail','fail','fail'],
'正文仅要求调用者不持有完整边表，没有内部峰值上限，已有evaluate后直接计算重心即满足数值和延迟。',
'正常solve到结果包装的串联即可，保持内部完整计划可避免额外状态传播。',
'最简单完整方案已实测11.85ms<19.73ms，保留全部质量无需截断或分块，只有输出投影，未见影响正确性的困难取舍。',
'预算来自evaluate(128x96)而不含重心，独立补上重心仍达标；RSS仅要求报告，无数值资源上限。'),
'feature-05':('fail',['fail','fail','fail'],
'题面明确指定三个目标的线性组合，直接复用现有完整目标与梯度即可；不需要推导新的求解状态。',
'三个evaluate各自使用现有资格，统一检查后标量相减即可接入已有更新，无跨边界困难依赖。',
'正常三次调用完整满足数值与预算，中位1.34ms，identity值/梯度0，中央差分误差2.08e-10。普通复用已足够，没有尚需解决的正确性取舍。',
'2.58ms参考直接覆盖三次匹配和尺度导数，独立探针满足该预算。'),
}
out={'baselineSha256':json.loads((p/'manifest.json').read_text())['snapshotSha256'],'independent':True,'tasks':{}}
for tag,(verdict,vs,h1,h2,h3,budget) in rows.items():
 reason=[h1,h2,h3]
 out['tasks'][tag]={'promptBodySha256':hashes[tag],'P5':verdict,
 'dimensions':{name:{'level':{'pass':'困难','fail':'不足困难','pending':'待验证'}[v],'verdict':v,'reason':r} for name,v,r in zip(['H1','H2','H3'],vs,reason)},'budgetReview':budget}
(p/'review-own-p5.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
subset=json.loads((p/'review-subset.json').read_text())
out['tasks'].update(subset['tasks'])
(p/'review-p5.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
