from pathlib import Path
import json
p=Path(__file__).resolve().parent
x=json.loads((p/'review-own-p6.json').read_text());y=json.loads((p/'review-subset-p6.json').read_text());x['tasks'].update(y['tasks'])
(p/'review-p6.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
lines=['# adc-018 独立 P6 复算','',
'每条最终正文和冻结基线均以 SHA-256 绑定。修订 gen-04 只使用 p6-corrected，旧版本留历史。计数按返回工具 ID 去重，包含独立文件编辑及实际检索，排除配置、重复读取和无新增证据的位置清单。审计自己的复验不并入解题轨迹。所有计入和排除 ID 及工具种类见 [JSON](review-p6.json)。','',
'| 题 | 有效调用 | P6 |','| --- | ---: | --- |']
for t in json.loads((p/'prompt-manifest.json').read_text())['tasks']:
 r=x['tasks'][t['id']];assert r['promptBodySha256']==t['bodySha256'];count=r.get('effectiveCalls')
 lines.append('| '+t['id']+' | '+(str(count) if count is not None else '待轨迹完成')+' | '+('不通过' if count is not None and count<50 else r.get('P6','待验'))+' |')
lines += ['',
'gen-01 的独立1×1拆分原熵参照与指定普通负载验证通过，三轮0.530ms、残差1.20e-11。[记录](review-gen01-functional.log)',
'gen-03 独立重跑公共12支持的中心与两组耦合，中位0.171ms；零成本中心均匀、重复拆组权重后的中心保持一致。[记录](review-gen03-functional.log)',
'gen-05 独立三角允许图仅对角正质量及三源Hall子集见证均通过，避免将每点有邻边误判可行。轨迹全允许24×20耗时2.064ms。[记录](review-gen-05-functional.log)',
'feature-01 的零成本均匀部分匹配每边0.175，总量零与超容量拒绝边界通过；轨迹普通学习数值阶段0.578ms。[记录](review-feature-01-functional.log)',
'feature-05 的原有正常evaluate入口三项完整计算中位1.358ms，相同测度值与梯度精确零，预算2.58ms。[记录](review-feature-05-functional.log)',
'gen-02、修订gen-04、gen-06、feature-02、feature-03、feature-06的独立正常入口/边界/预算核对范围见 [子复核](review-subset-p6.md)。所有实测范围保留原始语义，未测目标不从测试数自动推断通过。',
'P6调用门槛与P5逐维判断各自独立。完成解题及满足普通预算不能替代至少50次有效调用的条件。']
(p/'review-p6.md').write_text('\n'.join(lines)+'\n')
