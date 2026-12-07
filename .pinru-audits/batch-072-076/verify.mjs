import fs from 'node:fs'
import path from 'node:path'
import {createHash} from 'node:crypto'
import {spawnSync} from 'node:child_process'
import {bankPath,parseBank,findBankMatches} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-bank.mjs'
import {readGeneratedPrompts,archivePrompts} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/archive-prompts.mjs'
import {tooSimilar} from '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/prompt-format.mjs'
import {fingerprint} from '/Users/cool/.agents/skills/game-media-frontend-prompts-focused/scripts/check-delivery.mjs'
const here=import.meta.dirname,root=path.resolve(here,'../..')
const hash=input=>createHash('sha256').update(input).digest('hex')
const bankText=fs.readFileSync(bankPath,'utf8')
const before=parseBank(bankText)
const checksExpected=['typecheck','build','structure','dockerConfig','dockerBuild','dockerSmoke','browserSmoke']
const projects=[]
for(let number=72;number<=76;number++) {
  const id='jdk-0'+number
  const project=path.join(root,'origin-project',id),audit=path.join(root,'.pinru-audits',id)
  const prompt=path.join(project,id+'_提示词_1207.md')
  const items=readGeneratedPrompts(fs.readFileSync(prompt,'utf8'))
  if(items.length!==15||items.filter(item=>item.id.startsWith('gen')).length!==10) throw Error(id+' expected 10/5/0')
  const hashes=fingerprint(project,prompt)
  const alerts=findBankMatches(items,before,{project:id,promptSha256:hashes.promptSha256})
  if(alerts.length)throw Error(id+' historical text match '+JSON.stringify(alerts))
  const checks=Object.fromEntries(checksExpected.map(name=>{
    const log='logs/'+name+'.log'
    const data=fs.readFileSync(path.join(audit,log),'utf8')
    if(!/^Exit: 0\s*$/m.test(data)||/^Exit: [1-9]\d*\s*$/m.test(data))throw Error(id+' '+name+' runtime check pending')
    return [name,{status:'passed',action:data.split('\n')[0].replace(/^Command: /,''),log}]
  }))
  const format=spawnSync(process.execPath,[
    '/Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-prompts.mjs',prompt,'--counts=10,5,0'
  ],{encoding:'utf8'})
  fs.writeFileSync(path.join(audit,'logs','prompts.log'),format.stdout+format.stderr+'Exit: '+format.status+'\n')
  if(format.status!==0)throw Error(id+' prompt format check failed '+format.stderr)
  const capacity=fs.readFileSync(path.join(audit,'capacity.md'),'utf8')
  if(!items.every(item=>capacity.includes(item.id)))throw Error(id+' capacity rows incomplete')
  const reviewPath=path.join(audit,'independent-review.md')
  const review=fs.existsSync(reviewPath)?fs.readFileSync(reviewPath,'utf8'):''
  if(review && !Object.values(hashes).every(sha=>review.includes(sha)))throw Error(id+' stale independent report')
  projects.push({id,audit,prompt,items,checks,hashes,review})
}
for(const [index,project] of projects.entries()){
  for(const other of projects.slice(index+1)){
    for(const item of project.items)for(const peer of other.items){
      if(tooSimilar(item.body,peer.body))throw Error('Cross-batch text similarity '+project.id+'/'+item.id+' '+other.id+'/'+peer.id)
    }
  }
}
const write=(file,data)=>fs.writeFileSync(file,JSON.stringify(data,null,2)+'\n')
const append=process.argv.includes('--archive')
if(append&&before.length!==977) throw Error('Expected 977 records before this batch. Confirm snapshot before adding.')
for(const {id,audit,prompt,items,checks,hashes,review} of projects){
  const record={...hashes,status:'candidate-pending-p6',project:id,checks,format:{gen:10,feature:5,bug:0,log:'logs/prompts.log'},
    authorEvidence:'capacity.md',
    independentReview:{status:'pending',log:review?'independent-review.md':null},
    officialReview:{status:'unknown',weights:null,threshold:null,result:null},
    tasks:items.map(({id,body})=>({id,bodySha256:hash(body),review:'candidate',p6Workload:{status:'pending',runs:[]}}))}
  if(append){
    const result=archivePrompts({promptPath:prompt,date:'2026-12-07',status:'pending-independent-p6'})
    if(result.appended!==items.length)throw Error(id+' unexpected archive count')
  }
  const bank=parseBank(fs.readFileSync(bankPath,'utf8'))
  const own=bank.filter(row=>row.project===id&&row.promptSha256===hashes.promptSha256)
  if(own.length){
    if(own.length!==items.length||items.some((item,index)=>own[index].taskId!==item.id||own[index].body!==item.body))throw Error(id+' archived content mismatch')
    record.promptBank={path:bankPath,range:[own[0].number,own.at(-1).number],status:own[0].status}
  }
  write(path.join(audit,'acceptance.json'),record)
  write(path.join(audit,'snapshot.json'),hashes)
}
if(append){
  const afterRaw=fs.readFileSync(bankPath,'utf8'),after=parseBank(afterRaw)
  if(after.length!==before.length+75)throw Error('Unexpected final archive size')
  write(path.join(here,'archive.json'),{before:before.length,added:75,after:after.length,beforeSha256:hash(bankText),afterSha256:hash(afterRaw),
    projects:projects.map(({id,hashes})=>({id,...hashes}))})
}
console.log((append?'已登记查重库并回读':'完成批次格式及记录预检')+'，五个项目共 75 道候选题。')
