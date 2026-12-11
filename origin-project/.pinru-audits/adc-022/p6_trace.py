# coding: utf-8
import json, sys
from pathlib import Path

EXCLUDE = {"get_goal","todo_write","list_agents","wait_agent","job_output","job_list","job_kill",
           "load_workspace_dependencies","list_subagent_models","present","working_directory"}

def load(path):
    import subprocess
    helper=Path('/tmp/dsh-decode.js')
    helper.write_text('''const fs=require('fs'),z=require('zlib');
const buf=fs.readFileSync(process.argv[2]);const magic=Buffer.from([0x28,0xb5,0x2f,0xfd]);
let pos=[];let i=0;while((i=buf.indexOf(magic,i))>=0){pos.push(i);i+=4;}let out=[];
for(let k=0;k<pos.length;k++){const s=pos[k],e=k+1<pos.length?pos[k+1]:buf.length;
try{out.push(z.zstdDecompressSync(buf.slice(s,e)).toString('utf8'));}catch(e){}}
process.stdout.write(out.join(''));''')
    out=subprocess.run(['node',str(helper),str(path)],capture_output=True,check=True)
    return [json.loads(l) for l in out.stdout.decode().splitlines() if l.strip()]

def main():
    rows=load(sys.argv[1]); label=sys.argv[2]; out_path=Path(sys.argv[3])
    calls={}; results={}; order=[]
    for r in rows:
        t=r.get('type'); d=r.get('data',{})
        if t=='tool/call':
            cid=d.get('callId')
            if cid and cid not in calls:
                calls[cid]={'id':cid,'name':d.get('name'),'args':str(d.get('arguments'))[:260],'time':r.get('time')}
                order.append(cid)
        elif t=='tool/result':
            cid=d.get('callId') or (d.get('message') or {}).get('toolCallId')
            if cid: results[cid]=bool(d.get('message',{}).get('isError'))
    counted=[c for c in order if c in results and calls[c]['name'] not in EXCLUDE]
    lines=[f'# P6 trace: {label}',f'',f'- session: {Path(sys.argv[1]).parent.name}',
           f'- total calls: {len(order)}',f'- counted (returned, non-config): {len(counted)}',
           f'- excluded config/polling: {len(order)-len(counted)}',f'']
    by={}
    for c in counted: by[calls[c]['name']]=by.get(calls[c]['name'],0)+1
    lines.append('- by tool: '+json.dumps(by,ensure_ascii=False))
    lines.append('')
    for i,c in enumerate(counted,1):
        lines.append(f'{i}. {c} {calls[c]["name"]} :: {calls[c]["args"]}')
    out_path.write_text('\n'.join(lines))
    print(json.dumps({'label':label,'counted':len(counted),'total':len(order),'byTool':by},ensure_ascii=False))

if __name__=='__main__':
    main()
