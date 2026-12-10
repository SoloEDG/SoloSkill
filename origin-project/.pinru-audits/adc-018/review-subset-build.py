import hashlib,json
from pathlib import Path
a=Path(__file__).resolve().parent
manifest=json.loads((a/'manifest.json').read_text()); doc=json.loads((a/'prompt-manifest.json').read_text())
refs={row['id']:row for row in doc['tasks']}
data={
'gen-02':('fail','fail','fail','完整文档关闭后才解析、建立命名表并递归展开。当前仅对两叶完整展开计时，无解析内存/延迟上限；前向引用、环检测、身份合并和拒收只需常规两阶段生命周期。没有两条会影响训练正确性的困难取舍。','内存中已完整的两个叶片段','两叶展开的参考中位1.709微秒，题面10微秒可回指；不覆盖完整导入和训练。'),
'gen-04':('pass','pass','pending','源持有者保持局部成本与行势，以全局列质量或等价列势摘要共同迭代，随后汇总局部目标和尺度导数。局部完整匹配重复目标容量，体现真数值耦合。摘要归约路线与分布式求共同对偶变量可能各有补偿，但作者仅测集中step，未证明两条全契约路线和IPC成本。','完整源特征及完整成本不得集中','题面1.47ms由集中step中位0.734875ms翻倍，未计实际持有者通信，非同语义分布式参照；资格待验。'),
'gen-06':('pending','fail','fail','保留完整计划/对数计划，在每个目标上按源类别加权归约，再处理未标注质量与评分；沿用同一已收敛计划即可，目标标签从不进入求解。极小支持需要数值工作，但题面已给归属规则，未证明仍有困难跨阶段设计取舍。','再按该目标实际接收量给出类别概率','参考仅有硬标签三类且全部已标，覆盖普通转移负载；分布标签、覆盖率、评分、零项和非零下溢均未由作者参照测实。'),
'feature-02':('fail','fail','fail','完整问题关闭后分词并按头部模式展开矩阵，精确/补偿累加重复项，调用既有solve及普通成本尺度导数。对称补项、缺失为零、计数和原子拒收已由题面指定，无保留状态与预算相互制约的推导。','已读文本的解释与一次求解','作者reference覆盖24×20全部坐标的解释和solve，但不验证对称/头部计数/失败恢复；0.86ms有负载来源。'),
'feature-03':('fail','fail','fail','两表关闭后使用标准CSV解析、按列名提取质量与特征、验证各自身份唯一，再构造现有训练行。当前没有增量输出延迟或内存上限，完整字节缓存与现有库可满足任意切分；引号和CRLF只是兼容规则。','两表未完整关闭不能训练','1.07ms参考只解释一列1000行CSV，不含质量列和列名选择，题面定时也限定字段解释；完整训练仅要求报告，故资源数字不是困难冲突。'),
'feature-06':('pending','fail','fail','基于同一个已收敛计划及其对数值，计算每条边相对双边独立质量的贡献，按组归约。权重缩放和重复点拆分不变量推导需要数值注意，但没有新的模型/输入所有权或反馈驱动；普通稳定报告路线完整适用。','给出逐组贡献及总量','参考information已算普通总量，未实现组归因、零质量与非零下溢；同负载约0.49ms可作总量阶段参照。')}
levels={'pass':'困难','fail':'不足困难','pending':'待验证'}
rows={}
for tag,(h1,h2,h3,reason,quote,budget) in data.items():
 r=refs[tag]; assert hashlib.sha256(Path(r['source']).read_text().strip().encode()).hexdigest()==r['bodySha256']
 row={'promptBodySha256':r['bodySha256'],'simplestCompleteApproach':reason,'budgetReview':budget,'P5':'fail' if 'fail' in (h1,h2,h3) else 'pending'}
 for key,status in zip(('H1','H2','H3'),(h1,h2,h3)):
  row[key]={'level':levels[status],'verdict':status,'quote':quote,'reason':reason}
 row['terminalProbeQualification']='pending; reference.py/research.py记录仅覆盖局部，不证明两轮基于观察的完整实现修正'
 rows[tag]=row
out={'independent':True,'baselineSha256':manifest['snapshotSha256'],'tasks':rows}
(a/'review-subset.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
lines=['# adc-018 六条独立 P5 复核','','复核者未参与出题或基线，逐条绑定最终正文哈希。先给最简单完整路线，再核对作者参考。以下只评价题面，不把试跑实现失败等同题目难度。','']
for tag,row in rows.items():
 lines+=['## '+tag,'',f"正文 `{row['promptBodySha256']}`。P5 `{row['P5']}`。",'',*[f"- {k} {row[k]['level']}。{row[k]['reason']}" for k in ['H1','H2','H3']],'',row['budgetReview'],'']
(a/'review-subset.md').write_text('\n'.join(lines)+'\n')
