import {spawn} from 'node:child_process';
import fs from 'node:fs';
const base='/Users/cool/work/self-project/solo/SoloSkill';
await Promise.all([54,55,56,57].map(async number=>{
 const id='jdk-0'+number,cwd=base+'/origin-project/'+id;
 for(const [name,args] of [['dockerBuild',['compose','-p',id+'-audit','build']],['dockerSmoke',['compose','-p',id+'-audit','up','-d','--no-build']]]){
  const file=base+'/.pinru-audits/'+id+'/logs/'+name+'.log';fs.writeFileSync(file,'Command: docker '+args.join(' ')+'\n');
  const fd=fs.openSync(file,'a');const proc=spawn('docker',args,{cwd,stdio:['ignore',fd,fd]});
  const code=await new Promise(resolve=>proc.on('exit',resolve));fs.closeSync(fd);fs.appendFileSync(file,'\nExit: '+code+'\n');console.log(id,name,code);if(code)break;
 }
}));
