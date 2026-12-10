import fs from 'node:fs';
import crypto from 'node:crypto';
import {parseBank} from '/Users/cool/.codex/skills/ai-infra-algorithm-prompts/scripts/prompt-bank.mjs';
const path = '/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt';
const raw = fs.readFileSync(path);
const entries = parseBank(raw.toString());
const hist = JSON.parse(fs.readFileSync('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/platform-20261209-10/history.json'));
const detail = new Map(hist.details.map(item => [item.id, item.user_prompt]));
const platform = hist.pages.flatMap(page => page.items)
  .map(item => ({id:item.id, status:item.status, domain:item.domain, project:item.repo_id, full:detail.has(item.id), body:detail.get(item.id) ?? item.prompt_excerpt}));
const queries = {
  "01":["排序损失","组内排序","负样本","softmax","曝光"],
  "02":["gzip","压缩成员","CRC","校验前可见","解压"],
  "03":["特征穿越","时点关联","生效时间","可见时间","历史特征","双时间"],
  "04":["负采样","无放回","候选采样","训练样本"],
  "05":["右删失","删失","成熟期","延迟标签","未成熟"],
  "06":["群体构成","固定人群","标准化人群","校准偏差","人群占比"],
  "07":["稀疏梯度","Adagrad","共享嵌入","共享特征","重复坐标"],
  "08":["冻结参数","按需衰减","衰减轨迹","暂停更新"],
  "09":["跨行字段","引号内换行","CSV","报价字段"],
  "10":["字段投影","超长字段","未知字段","重复键","版本字段"],
  "11":["时效窗口","窗口修订","时点窗口","滚动聚合","窗口撤销"],
  "12":["AUC","并列分数","并列排名","加权排序","一致率"],
};
const scanned = [...entries.map(e=>({...e, source:'txt'})), ...platform.map(e=>({...e, source:'platform'}))];
const groups = Object.fromEntries(Object.entries(queries).map(([id,terms])=>[id,scanned.flatMap(e=>{
  const body=(e.body??'').toLowerCase();
  const hits=terms.filter(term=>body.includes(term.toLowerCase()));
  return hits.length ? [{id:e.id??e.number,status:e.status,source:e.source,body:e.body,hits}] : [];
})]));
console.log(JSON.stringify({sha256:crypto.createHash('sha256').update(raw).digest('hex'), txt:entries.length, txtStatuses:Object.groupBy(entries, x=>x.status??'legacy') && Object.fromEntries(Object.entries(Object.groupBy(entries,x=>x.status??'legacy')).map(([k,v])=>[k,v.length])), platform:platform.length, full:detail.size, ids:new Set(platform.map(e=>e.id)).size, blank:platform.filter(e=>!e.body).length, groups},null,2));
