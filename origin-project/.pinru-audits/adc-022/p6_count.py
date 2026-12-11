# coding: utf-8
"""Decode a DSH session transcript and count tool calls by call id.

The DSH transcript is a concatenation of zstd frames, one per JSON event.
Node's zstd decoder handles one frame at a time, so this script shells out to a
small Node helper that splits on the zstd magic and decodes each frame.
"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HELPER = r'''
const fs=require('fs'),z=require('zlib');
const buf=fs.readFileSync(process.argv[2]);
const magic=Buffer.from([0x28,0xb5,0x2f,0xfd]);
let pos=[];let i=0;
while((i=buf.indexOf(magic,i))>=0){pos.push(i);i+=4;}
let out=[];
for(let k=0;k<pos.length;k++){
  const start=pos[k],end=k+1<pos.length?pos[k+1]:buf.length;
  try{out.push(z.zstdDecompressSync(buf.slice(start,end)).toString('utf8'));}catch(e){}
}
process.stdout.write(out.join(''));
'''

EXCLUDE = {
    "get_goal", "todo_write", "list_agents", "wait_agent", "job_output",
    "job_list", "job_kill", "load_workspace_dependencies", "list_subagent_models",
    "present", "working_directory",
}


def decode(path):
    helper = Path('/tmp/dsh-decode.js')
    helper.write_text(HELPER)
    out = subprocess.run(['node', str(helper), str(path)], capture_output=True, check=True)
    return out.stdout.decode('utf-8')


def count(path, agent_label=None):
    rows = [json.loads(l) for l in decode(path).splitlines() if l.strip()]
    calls = {}
    results = set()
    order = []
    for r in rows:
        t = r.get('type')
        d = r.get('data', {})
        if t == 'tool/call':
            cid = d.get('callId')
            if cid and cid not in calls:
                calls[cid] = {'name': d.get('name'), 'arguments': d.get('arguments'),
                              'time': r.get('time')}
                order.append(cid)
        elif t == 'tool/result':
            cid = d.get('callId') or (d.get('message') or {}).get('toolCallId')
            if cid:
                results.add(cid)
    by_name = Counter()
    excluded = Counter()
    counted = []
    missing_result = []
    for cid in order:
        c = calls[cid]
        if cid not in results:
            missing_result.append(cid)
            continue
        if c['name'] in EXCLUDE:
            excluded[c['name']] += 1
            continue
        by_name[c['name']] += 1
        counted.append(cid)
    head = next((r for r in rows if r.get('type') == 'session'), {})
    return {
        'session': head.get('id'),
        'agent': agent_label,
        'parent': head.get('parentSession'),
        'delegationDepth': head.get('delegationDepth'),
        'createdAt': head.get('createdAt'),
        'events': len(rows),
        'totalCalls': len(order),
        'counted': len(counted),
        'excluded': dict(excluded),
        'missingResult': len(missing_result),
        'byTool': dict(by_name),
        'callIds': counted,
    }


if __name__ == '__main__':
    path = Path(sys.argv[1])
    label = sys.argv[2] if len(sys.argv) > 2 else None
    print(json.dumps(count(path, label), ensure_ascii=False, indent=2))
