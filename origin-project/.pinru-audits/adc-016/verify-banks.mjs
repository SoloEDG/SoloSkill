import fs from 'node:fs';
import crypto from 'node:crypto';
import {parseBank,bankPath} from '/Users/cool/.codex/skills/ai-infra-algorithm-prompts/scripts/prompt-bank.mjs';
const audit='/Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adc-016/';
const data=fs.readFileSync(bankPath);
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const prompts=parseBank(data.toString());
const before=JSON.parse(fs.readFileSync(audit+'history-scan.json','utf8'));
const active=prompts.filter(entry=>entry.project==='adc-016');
const result={afterSha256:sha(data),afterCount:prompts.length,recordsForAdc016:active.length,
  untouchedSinceDedup:before.sha256===sha(data),added:0};
fs.writeFileSync(audit+'bank-final.json',JSON.stringify(result,null,2)+'\n');
if (active.length) throw Error('Unexpected adc-016 archive entry');
const topics=fs.readFileSync('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt');
const rows=topics.toString().split('\n').filter(x=>x && !x.startsWith('#')).map(x=>JSON.parse(x));
const uniq=new Map();
for (let i=0;i<rows.length;i++) {
  const row=rows[i];
  if (row.seq!==i+1 || row.revision!==(uniq.get(row.topicId)?.revision??0)+1) throw Error('broken topic bank chronology');
  uniq.set(row.topicId,row);
}
const current=uniq.get('adc-016-delayed-feedback-training-replay');
const seed=fs.readFileSync(audit+'project_topics.before-reserved.txt');
if (!topics.subarray(0,seed.length).equals(seed) || current?.status!=='baseline_ready') throw Error('unexpected topic history');
console.log(JSON.stringify({prompt:result,topics:{beforeSha256:sha(seed),afterSha256:sha(topics),
  projects:uniq.size,events:rows.length,latest:current?.status,revision:current?.revision},subjectDirectory:'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-016'},null,2));
