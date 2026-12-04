import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { archivePrompts, readGeneratedPrompts } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/archive-prompts.mjs';
import { bankPath, parseBank, findBankMatches } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-bank.mjs';
import { fingerprint } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import { tooSimilar } from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-format.mjs';

const batch=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(batch,'../..');
const skill='/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts';
const sha=t=>createHash('sha256').update(t).digest('hex');
const readBank=()=>{
  const raw=fs.readFileSync(bankPath);
  return {sha256:sha(raw),entries:parseBank(raw.toString())};
};
const before=readBank();
const authorIndex=JSON.parse(fs.readFileSync(path.join(batch,'bank-before.json')));
const builds=[58,59,60,61].map(number=>{
  const id=`jdk-${String(number).padStart(3,'0')}`;
  const project=path.join(root,'origin-project',id);
  const prompt=path.join(project,id+'_提示词_1204.md');
  const audit=path.join(root,'.pinru-audits',id);
  const auditFile=path.join(audit,'acceptance.json');
  const record=JSON.parse(fs.readFileSync(auditFile));
  const items=readGeneratedPrompts(fs.readFileSync(prompt,'utf8'));
  const hashes=fingerprint(project,prompt);
  if(!Object.entries(hashes).every(([k,v])=>record[k]===v)) throw Error(id+' hash mismatch');
  if(items.length!==15||items.filter(x=>x.id.startsWith('gen-')).length!==10||items.filter(x=>x.id.startsWith('feature-')).length!==5) throw Error(id+' counts');
  const report=fs.readFileSync(path.join(audit,'independent-review.md'),'utf8');
  if(!Object.values(hashes).every(hash=>report.includes(hash))) throw Error(id+' stale independent report');
  if(Object.values(record.checks).some(c=>c.status!=='passed')) throw Error(id+' missing baseline checks');
  return {id,project,prompt,audit,auditFile,record,items,hashes};
});
const known=new Set(builds.map(b=>b.id));
if(before.sha256!==authorIndex.sha256){
  const newEntries=before.entries.slice(authorIndex.count);
  if(newEntries.some(entry=>!known.has(entry.project))) throw Error('History changed. Review all new entries before appending.');
}
for(const b of builds) {
  const matches=findBankMatches(b.items,before.entries,{project:b.id,promptSha256:b.hashes.promptSha256});
  if(matches.length) throw Error(JSON.stringify(matches));
  for(const other of builds) if(other.id>b.id) {
    for(const a of b.items) for(const c of other.items) {
      if(tooSimilar(a.body,c.body)) throw Error(`Cross-batch overlap ${b.id}:${a.id} ${other.id}:${c.id}`);
    }
  }
  const staticCheck=spawnSync(process.execPath,[skill+'/check-prompts.mjs',b.prompt,'--counts=10,5,0'],{encoding:'utf8'});
  fs.writeFileSync(path.join(b.audit,'logs','prompts.log'),staticCheck.stdout+staticCheck.stderr+`Exit: ${staticCheck.status}\n`);
  if(staticCheck.status!==0) throw Error(b.id+' prompt static check failed '+staticCheck.stderr);
}
if(process.argv.includes('--precheck')){
  console.log('Four frozen projects, four reviews, and 60 prompt entries verified before archive');
  process.exit(0);
}
const summaries=[];
for(const b of builds) {
  const prior=readBank();
  const result=archivePrompts({promptPath:b.prompt,status:'pending-p6-and-file-necessity',date:'2026-12-04'});
  const after=readBank();
  const entries=after.entries.filter(e=>e.project===b.id&&e.promptSha256===b.hashes.promptSha256);
  if(result.bankSha256!==after.sha256||result.total!==after.entries.length||entries.length!==15||!entries.every((e,i)=>e.body===b.items[i].body&&e.taskId===b.items[i].id)) throw Error(b.id+' readback mismatch');
  const archiveReport={...result,beforeSha256:prior.sha256,range:[entries[0].number,entries.at(-1).number],status:entries[0].status};
  const archiveLog=path.join(b.audit,'logs','archive.log');
  fs.writeFileSync(archiveLog,JSON.stringify(archiveReport,null,2)+'\n');
  const record=b.record;
  record.status='pending-p6-and-file-necessity';
  record.promptBank={path:bankPath,beforeCount:prior.entries.length,afterCount:after.entries.length,beforeSha256:prior.sha256,afterSha256:after.sha256,range:archiveReport.range,archiveStatus:entries[0].status,
    semanticReview:'capacity.md',entries:entries.map(e=>({id:e.taskId,number:e.number,line:e.line,category:e.category,bodySha256:sha(e.body)}))};
  record.review.log='independent-review.md';
  record.review.verdict='pending';
  for(const t of record.tasks) {
    t.review ??={};
    t.review.verdict='pending';
    t.review.report='independent-review.md';
    t.review.p6Verdict='pending';
  }
  fs.writeFileSync(b.auditFile,JSON.stringify(record,null,2)+'\n');
  const delivery=spawnSync(process.execPath,[skill+'/check-delivery.mjs',b.project,b.prompt,b.auditFile],{encoding:'utf8'});
  fs.writeFileSync(path.join(b.audit,'logs','delivery.log'),delivery.stdout+delivery.stderr+`Exit: ${delivery.status}\n`);
  summaries.push(archiveReport);
}
const end=readBank();
const summary={before:{count:before.entries.length,sha256:before.sha256},after:{count:end.entries.length,sha256:end.sha256},newEntries:summaries.reduce((sum,x)=>sum+x.appended,0),projects:summaries};
fs.writeFileSync(path.join(batch,'archive.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary,null,2));
