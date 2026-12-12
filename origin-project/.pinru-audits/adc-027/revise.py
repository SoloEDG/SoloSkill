# coding: utf-8
from pathlib import Path
import json
A=Path(__file__).parent;P=A.parent.parent/'adc-027';items=json.loads((A/'prompt-items.json').read_text());adds={
'feature-01':'参照前向按节点创建序，反向按该图逆拓扑，单节点输入按记录次序从左向右求值；输入与输出同时在途的存储都计入峰值。外部持有仅指调用方显式保留的Tensor，不能把引擎缓存归为外部；持有计划是两边相同的测试输入。',
'feature-02':'身份沿基线同Graph整数ID语义，本题非法ID指越界，不额外要求跨Graph句柄识别。第i个根从第i模8及第(i+1)模8叶子开始，32层依次循环add、mul、tanh后sum，视图计划作为两边相同的公开输入；不通过改变共享拓扑比较。',
'feature-03':'右值按整次写入开始之前的当前状态求值。写入成功后，既有别名作为后续算子输入时都读取新状态；已经记录的消费者仍指向其原先逻辑值，不因同一个整数ID被再次使用而改写历史。',
'feature-04':'外部保留区域内部值时按实际owner计入存储，不得强行释放；出口是入口视图时仍保留该入口owner。区域构建失败不能出现新的可反向出口，但先前已交付且被外部持有的Tensor不失效。',
'feature-05':'每档线程数与同线程数参照比较；分支i由叶i模8和(i+1)模8出发，每层tanh后与另一路逐元素组合，固定同一构图输入。失败注入在任一任务开始或提交其父贡献前，调度必须收束；外部修改仅发生在反向开始前。',
'feature-06':'二维算子不混用一维形状，不隐式展平或广播；空维的任意另一维仍保留其声明形状，元素数为零。二维只要求正步长取片，既有一维零步长读保持原功能，不新增二维零步长接口。',
'opt-01':'测量主链中全部tanh节点均被drop，两次反向都retain；缓存只能在当前请求有效，不能作为跨请求永久激活。含共享视图及外持的额外用例须由同一公开调用计划生成，缓存payload算在峰值内。',
'opt-02':'确定输入为sin(i*0.1)*0.2，每个长度与每种布局分别比较同一负载，不用跨长度平均值替代；编译器版本、优化开关及线程数两边相同，禁fast-math。',
'opt-03':'梯度内存按向量实际capacity乘double大小计量，包含候选提交副本、返回梯度及复用池保留区；主负载前32个分支共享每4层的祖先节点，后32个分支仅共享叶子，同一构图用于两边。',
'opt-04':'本题性能负载的视图父节点均为输入叶子；计算按逻辑节点身份汇合，不能因多个节点共享owner而误合并。最终完整梯度及其所有返回副本计入峰值，其他中间节点视图仅需保持原有正确性。',
'bug-01':'旧tanh输出未改变且仍被保存时，其反向可用该次前向输出，不因不再需要的输入被修改而失败；若输出已drop且重建依赖的旧输入已改变，则应拒绝，不能借新输入重建旧输出。',
'bug-02':'手动drop表示仍允许按原语义重建，非保留消费表示相关保存值的使用资格结束，两者须可区分。节点若从未需要数值保存，其导数仍可继续计算；需要被消费历史的路径即使外部仍持有某个Tensor，也不自动恢复图内保存资格。'}
for x in items:
 if x['id']=='opt-04':x['body']=x['body'].replace('不能把同一存储上的不同逻辑叶子误合并','不能把共享同一存储的不同逻辑节点误合并')
 x['body']+=adds[x['id']]
counts=json.loads((A/'counts.json').read_text());doc=[]
for cat in counts:doc.append('**'+cat+'**\n\n'+'\n\n'.join(str(i)+'. 【困难】'+x['body'] for i,x in enumerate([x for x in items if x['category']==cat],1)))
(A/'prompts-before-readback.md').write_bytes((P/'adc-027_提示词_1212.md').read_bytes());(P/'adc-027_提示词_1212.md').write_text('\n\n'.join(doc)+'\n');(A/'prompt-items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2));print((P/'adc-027_提示词_1212.md').stat().st_size)
