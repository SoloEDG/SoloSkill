import {spawn} from 'node:child_process';
import fs from 'node:fs';
const base='/Users/cool/work/self-project/solo/SoloSkill';
const skill='/Users/cool/.agents/skills/game-media-frontend-prompts-high';
for(const number of [54,55,56,57]){
 const id='jdk-0'+number;
 for(const [name,command,args] of [
  ['typecheck','npm',['run','typecheck']],['build','npm',['run','build']],
  ['structure','node',[skill+'/scripts/check-cohesion.mjs',base+'/origin-project/'+id]],
  ['dockerConfig','docker',['compose','-p',id+'-audit','config']]]){
  const file=base+'/.pinru-audits/'+id+'/logs/'+name+'.log';
  fs.writeFileSync(file,'Command: '+command+' '+args.join(' ')+'\n');
  const output=fs.openSync(file,'a');
  const proc=spawn(command,args,{cwd:base+'/origin-project/'+id,stdio:['ignore',output,output]});
  const code=await new Promise(resolve=>proc.on('exit',resolve));fs.closeSync(output);
  fs.appendFileSync(file,'\nExit: '+code+'\n');
  console.log(id,name,code);
 }
}
