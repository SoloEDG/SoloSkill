import collections,hashlib,json
from pathlib import Path
a=Path(__file__).resolve().parent
wanted=['gen-02','gen-04','gen-06','feature-02','feature-03','feature-06']
exclusions={'gen-02':{'item_2':'环境、技能和仓库清单发现','item_4':'已完整返回的masslab和benchmark同版重读及无关父目录探测','item_9':'工具路径和环境配置发现'}}
exclusions['gen-06']={'item_2':'技能及环境清单发现','item_3':'目录配置、父路径及Git发现','item_5':'已返回未修改masslab完整重读','item_20':'Python路径、版本及环境配置','item_23':'ASan注入环境变量与解释器配置探测'}
exclusions['gen-04']={'item_2':'环境和技能清单发现','item_4':'已返回源码重复、技能及工具位置配置','item_7':'重复native/README及父目录技能环境扫描'}
exclusions['feature-02']={'item_2':'技能及环境清单发现','item_4':'已返回的完整源码同版重读、父目录及技能配置','item_5':'同版源码重复及工具位置配置'}
exclusions['feature-03']={'item_2':'技能及环境清单发现','item_4':'已返回完整源码重复和工具位置配置','item_6':'同版源码重复及父目录规则发现','item_28':'ASan解释器与环境变量配置探测','item_38':'同版已通过测试后的重复语法编译'}
exclusions['feature-06']={'item_2':'技能环境清单发现','item_4':'已返回完整源码同版重复','item_19':'同版已通过测试之后的重复语法编译'}
functional={'gen-02':'独立make check 22项通过。轨迹包含全部字节切分、身份合并、前向引用/顺序、完整训练与显式展开、2.583微秒展开预算及资源报告。ASan全量子进程受本机注入限制，进程内检查通过。'}
functional['gen-06']='独立make check 22项通过。最终轨迹0.826333ms低于0.99ms，逐边普通参照误差4.44e-16；含真实Reader/CLI、类别软标签、未标注覆盖、拆分/缩放、目标标签独立、下溢有限自然对数和未知支持测试。'
functional['gen-04']='最终修订7.09ms正文，独立make check19项通过。真实持有者独立源文件、spawn、只回传目标统计、未齐/失败无更新和CLI连续步骤在轨迹中验证。最终1.264ms，目标最大误差1.78e-15、更新1.11e-16；H3第二策略仍待证。'
functional['feature-02']='独立make check19项通过；用题面真实种子18两维平方距离重新生成全坐标文本，解释+求解三轮0.843208/0.764917/0.754833ms，中位0.764917ms<0.86ms。轨迹含逐字节、镜像重复、溢出抵消、当前问题原子拒收和正常CLI更新参照。'
functional['feature-03']='独立make check20项通过，轨迹验证多字节/逗号/换行/转义引号、两侧完整关闭、重排和JSON一致。最终普通1000行字段解释中位0.716417ms<1.07ms；1000×1000正常CLI训练705.967ms，RSS172.86MiB（报告项）。使用完整缓冲的普通方案满足当前题面。'
functional['feature-06']='完整轨迹17测试通过，真实CLI种子18普通逐边参照误差2.78e-17，拆分前后4.16e-16；含组内负项、零项、400位小量参照、未收敛排除、缩放/重排不变量。最终求解+归因+报告+序列化中位0.559375ms<0.98ms。未额外扩展测试。'
rows={}
current={r['id']:r['bodySha256'] for r in json.loads((a/'prompt-manifest.json').read_text())['tasks']}
base=json.loads((a/'manifest.json').read_text())['snapshotSha256']
for tag in wanted:
 d=a/('p6-corrected' if tag=='gen-04' else 'p6')/tag
 if not (d/'meta.json').exists(): rows[tag]={'P6':'pending','effectiveCalls':None};continue
 meta=json.loads((d/'meta.json').read_text()); assert meta['promptBodySha256']==current[tag] and meta['baselineSha256']==base; events=[json.loads(s) for s in (d/'trace.jsonl').read_text().splitlines()]
 done=meta.get('exit')==0 and any(e['type']=='turn.completed' for e in events)
 tooltypes={'command_execution','file_change','mcp_tool_call','web_search','dynamic_tool_call'}
 ids={e['item']['id']:e['item'] for e in events if e['type']=='item.completed' and e.get('item',{}).get('type') in tooltypes}
 row={'promptBodySha256':meta['promptBodySha256'],'trace':str(d/'trace.jsonl'),'traceSha256':hashlib.sha256((d/'trace.jsonl').read_bytes()).hexdigest(),'completed':done,'returnedUnique':len(ids),'effectiveCalls':None,'P6':'pending'}
 if done and tag in exclusions:
  reject=exclusions[tag];assert set(reject)<=ids.keys()
  keep=[i for i in ids if i not in reject]
  row.update(effectiveCalls=len(keep),effectiveIds=keep,rejectedCalls=reject,toolCounts=dict(collections.Counter(ids[i]['type'] for i in keep)),P6='fail' if len(keep)<50 else 'pending',functionalReview=functional.get(tag,'pending'))
 rows[tag]=row
out={'independent':True,'baselineSha256':json.loads((a/'manifest.json').read_text())['snapshotSha256'],'tasks':rows}
(a/'review-subset-p6.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
lines=['# adc-018 六条独立 P6 复算','','按返回ID去重，批量命令只计一次，另含独立文件编辑。审计探针不计入解题轨迹。G4使用修订预算的p6-corrected轨迹。','']
for tag,row in rows.items():
 lines+=['## '+tag,'',f"P6 {row['P6']}，有效调用 {row['effectiveCalls']}。",'',row.get('functionalReview','完整运行和分类待结束。'),'']
(a/'review-subset-p6.md').write_text('\n'.join(lines)+'\n')
for t,r in rows.items():print(t,r['P6'],r['effectiveCalls'])
