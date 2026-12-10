import fs from 'node:fs';
import crypto from 'node:crypto';
import {parseBank} from '/Users/cool/.codex/skills/ai-infra-algorithm-prompts/scripts/prompt-bank.mjs';
const bank=fs.readFileSync('/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt');
const entries=parseBank(bank.toString('utf8'));
const live=JSON.parse(fs.readFileSync('/Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adc-017/platform-live.json'));
const rows=live.pages.flat();
const full=new Map(live.details.map(r=>[r.id,r.user_prompt]));
if(new Set(rows.map(r=>r.id)).size!==live.status.total) throw Error("incomplete platform list");
const needles=/CTC|符号序列|对齐|前向|反向|重复目标|时间分片|词表|轨迹|低内存|裁剪|恢复/iu;
const related=(raw)=>needles.test(raw||'');
const tt=entries.filter(x=>related(x.body));
const pp=rows.filter(x=>x.domain==='AI Infra 与底层算法'||related(full.get(x.id)??x.prompt_excerpt));
const head=x=>({...x, body:(x.body||'').slice(0,650)});
console.log(JSON.stringify({sha:crypto.createHash('sha256').update(bank).digest('hex'),count:entries.length,
 ranges:[entries[0]?.number,entries.at(-1)?.number],platform:rows.length,details:full.size,
 txtMatches:tt.map(head),platformMatches:pp.map(x=>({id:x.id,status:x.status,repo:x.repo_id,body:full.get(x.id)??x.prompt_excerpt,complete:full.has(x.id)}))},null,2));
