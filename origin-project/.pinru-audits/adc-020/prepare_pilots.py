# coding: utf-8
from pathlib import Path
import json,hashlib,shutil
A=Path(__file__).parent; P=A.parent.parent/'adc-020'
prompts={
'pilot-interval':'''现有入口只接收精确退出时间；合作方每次复查只能确认上次复查时尚未发生事件、本次复查时已经发生，记录带 last_clear 后就被拒收，无法训练。请扩展现有竞争风险训练链路，让一名对象能表达在 (last_clear, exit] 内首次发生事件，原因既可以已知，也可以只知道发生了某一种；保留原来的精确事件、右删失与延迟入组。输出该观察的负对数似然、各参数梯度、一次训练更新，并报告首次事件落在各时间段及各原因的条件概率。条件为入组时尚未发生事件，不能把区间右端当作精确发生时间，也不能把未知原因当作删失。已知原因时其他原因的归属概率必须为零，未知原因时段与原因的联合归属总和须为1；将一个复查区间分成互斥子区间后，各子事件的概率之和应等于原事件概率。核心似然与小规模独立高精度积分、梯度与独立微扰对照，绝对误差分别不超过1e-10和1e-6；入组前的区间、空区间及不可能事件须显式拒收，失败不得发布新观察版本或推进训练步。使用32个单位时间段、3种原因和2000条区间观察，entry=0.25+(i%3)*0.1、last_clear=3+i%9、exit=15+i%13、cause=i%4（0在本区间格式表示原因未知），各段强度0.05/0.1/0.15；在本机五轮预载观察的纯似然计算中位耗时限80毫秒，计时不含数据生成、梯度及进程启动。也要验证跨时间段、短至1e-8的区间、极小事件概率、不同输入顺序和实际多进程分片下的训练结果；分片与集中训练的更新误差限1e-12。''',
'pilot-frailty':'''同一组对象共享未观测的风险水平，现有训练把每名对象独立处理：拆开或合并同组对象不会改变损失，无法利用组内相关性预测还未发生事件的成员。请增加组共享风险的训练与预测能力：每组的潜在风险倍率在总体中均值为1、方差为theta，服从Gamma分布，倍率同时影响组内各成员的所有原因。组是预先列定的完整名单，只有名单内所有成员都生存至各自entry才进入观察；因此训练应针对这一共同入组选拔条件，不能沿用总体未入组时的风险分布。输入需携带组身份与完整名单，同组成员可以分散在不同进程；只有名单到齐且信息一致的组可参加一次更新，右删失不算事件。交付组边际负对数似然、参数梯度、一次现有优化器更新，以及给定其他成员截至预测截止的已知观察后，仍无事件的目标成员各原因累计发生概率与生存概率。预测不得使用截止之后才发生的事件；训练使用的组选择条件与预测的已知证据必须有明确归属。theta从1e-6至2，事件类型及删失均混合；小组与独立高精度积分对照，损失绝对误差1e-9、梯度与独立微扰误差1e-5、预测各概率误差1e-9且质量和误差不超过1e-12。缺人、名单冲突或相同成员同版本内容冲突时，其他完整组仍可训练，而该组不得部分进入模型；无可用组时模型及步号保持原样。500组每组4人，32个单位时间段、3原因，第i组成员j的entry=0.1+(i%5)*0.2、exit=10+(i+j)%20、cause=(i+j)%4，各段强度0.05/0.1/0.15、theta=0.5，五轮预载数据的组边际纯似然计算中位时间限35毫秒，不含数据生成、梯度和进程启动。完整组的排列与实际进程分配不得改变纳入组集合或训练结果，数值更新误差限1e-12；预测的证据范围错误必须能独立于似然数值错误被检出。'''
}
for name,prompt in prompts.items():
 (A/(name+'.txt')).write_text(prompt+'\n')
 d=Path('/private/tmp/adc020-clean')/name
 d.mkdir(parents=True,exist_ok=False)
 shutil.copytree(P,d/'repo',ignore=shutil.ignore_patterns('__pycache__','.git'))
 (d/'repo'/'TASK.txt').write_text(prompt+'\n')
 (d/'repo'/'AGENTS.md').write_text('Work only in this checkout. Do not read skills, author audits, other workspaces, reference answers, or session history. Solve the user task independently. Batch related inspections and edits normally. Do not make unnecessary tool calls. Preserve complete tool results; report what you actually verified.\n')
 (A/(name+'-initial-files.json')).write_text(json.dumps([{ 'path':str(p.relative_to(d/'repo')),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((d/'repo').rglob('*')) if p.is_file()],indent=2))
print('two clean solver inputs prepared')
