import fs from 'node:fs';import path from 'node:path';import {createHash} from 'node:crypto';import {fileURLToPath} from 'node:url';import {spawnSync} from 'node:child_process';
import {bankPath,parseBank,findBankMatches} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-bank.mjs';
import {readGeneratedPrompts,archivePrompts} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/archive-prompts.mjs';
import {fingerprint} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs';
import {tooSimilar} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-format.mjs';
const batch=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(batch,'../..');
const shas=t=>createHash('sha256').update(t).digest('hex');
const beforeRaw=fs.readFileSync(bankPath),beforeRows=parseBank(beforeRaw.toString());
if(beforeRows.length!==827)throw Error('Starting TXT changed; reread and recheck before archive.');
const beforeSha=shas(beforeRaw);
const projects=[];
for(let n=62;n<=66;n++){
 const id=`jdk-${String(n).padStart(3,'0')}`,base=path.join(root,'origin-project',id),prompt=path.join(base,`${id}_提示词_1206.md`),audit=path.join(root,'.pinru-audits',id),recordPath=path.join(audit,'acceptance.json');
 const record=JSON.parse(fs.readFileSync(recordPath));const text=fs.readFileSync(prompt,'utf8');const items=readGeneratedPrompts(text);const actual=fingerprint(base,prompt);const report=fs.readFileSync(path.join(audit,'independent-review.md'),'utf8');
 if(items.length!==15||items.filter(x=>x.id.startsWith('gen-')).length!==10||items.filter(x=>x.id.startsWith('feature-')).length!==5)throw Error(id+' counts wrong');
 for(const k of ['projectSha256','promptSha256'])if(record[k]!==actual[k]||!report.includes(actual[k]))throw Error(id+' stale '+k+' review/record');
 if(Object.values(record.checks).some(c=>c.status!=='passed'))throw Error(id+' check failed');
 const matches=findBankMatches(items,beforeRows,{project:id,promptSha256:actual.promptSha256});if(matches.length)throw Error(id+' historical Rule A text matches '+JSON.stringify(matches));
 projects.push({id,base,prompt,audit,recordPath,record,items,hashes:actual,report});
}
for(let i=0;i<projects.length;i++)for(let j=i+1;j<projects.length;j++)for(const a of projects[i].items)for(const b of projects[j].items)if(tooSimilar(a.body,b.body))throw Error(`Same-batch Rule A text match ${projects[i].id}:${a.id} ${projects[j].id}:${b.id}`);
for(const project of projects){
 const r=spawnSync(process.execPath,['/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-prompts.mjs',project.prompt,'--counts=10,5,0'],{encoding:'utf8'});
 fs.writeFileSync(path.join(project.audit,'logs','prompts.log'),r.stdout+r.stderr+`Exit: ${r.status}\n`);
 if(r.status!==0)throw Error(project.id+' static prompt validation failed');
}
if(process.argv.includes('--precheck')){console.log('5 project hashes, reviews, checks and 75 prompts pass the pre-archive checks.');process.exit(0);}
const results=[];
for(const project of projects){
 const bankBefore=fs.readFileSync(bankPath),priorRows=parseBank(bankBefore.toString());
 const result=archivePrompts({promptPath:project.prompt,status:'pending-independent-p6',date:'2026-12-06'});
 const bankAfter=fs.readFileSync(bankPath),rows=parseBank(bankAfter.toString());
 const own=rows.filter(row=>row.project===project.id&&row.promptSha256===project.hashes.promptSha256);
 if(own.length!==15||result.total!==rows.length||result.bankSha256!==shas(bankAfter))throw Error(project.id+' archive readback failed');
 for(let i=0;i<project.items.length;i++)if(own[i].taskId!==project.items[i].id||own[i].body!==project.items[i].body)throw Error(project.id+' record mismatch at '+i);
 const entry={...result,beforeCount:priorRows.length,beforeSha256:shas(bankBefore),afterSha256:shas(bankAfter),range:[own[0].number,own.at(-1).number],status:own[0].status};
 fs.writeFileSync(path.join(project.audit,'logs','archive.log'),JSON.stringify(entry,null,2)+'\n');
 project.record.status='pending-independent-p6';
 project.record.promptBank={path:bankPath,beforeCount:priorRows.length,afterCount:rows.length,beforeSha256:entry.beforeSha256,afterSha256:entry.afterSha256,range:entry.range,archiveStatus:entry.status,semanticReview:'capacity.md',entries:own.map(o=>({id:o.taskId,number:o.number,line:o.line,category:o.category,bodySha256:shas(o.body)}))};
 fs.writeFileSync(project.recordPath,JSON.stringify(project.record,null,2)+'\n');
 const d=spawnSync(process.execPath,['/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-delivery.mjs',project.base,project.prompt,project.recordPath],{encoding:'utf8'});
 fs.writeFileSync(path.join(project.audit,'logs','delivery.log'),d.stdout+d.stderr+`Exit: ${d.status}\n`);
 results.push(entry);
}
const afterRows=parseBank(fs.readFileSync(bankPath,'utf8'));
const summary={beforeCount:beforeRows.length,beforeSha256:beforeSha,newCount:results.reduce((a,b)=>a+b.appended,0),afterCount:afterRows.length,afterSha256:shas(fs.readFileSync(bankPath)),projects:results};
fs.writeFileSync(path.join(batch,'archive.json'),JSON.stringify(summary,null,2)+'\n');console.log(JSON.stringify(summary,null,2));
