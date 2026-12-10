"""Read only the user's submissions from the authenticated Chrome tab."""
import json
import subprocess
import sys
import time
from pathlib import Path

audit = Path(__file__).resolve().parent
apple = '''
on run argv
tell application "Google Chrome"
  repeat with w in windows
    repeat with t in tabs of w
      if URL of t starts with "https://solo2.jzxhnh.com/app" then
        return execute t javascript (item 1 of argv)
      end if
    end repeat
  end repeat
end tell
return "no authenticated tab"
end run
'''
def js(code):
    return subprocess.check_output(["osascript","-e",apple,code],text=True).strip()

mode = sys.argv[1]
script = """
(async () => {
  window.adc016History = {done: false, pages: [], details: [], errors: []};
  const result = window.adc016History;
  const get = async path => {
    const response = await fetch(path,{credentials:'same-origin'});
    if (!response.ok) throw new Error(response.status+' '+path);
    return response.json();
  };
  try {
    let pages = 1;
    for (let page = 1; page <= pages; page++) {
      const record = await get('/api/v1/submissions?page='+page+'&page_size=100');
      pages = record.meta.total_pages;
      result.total = record.meta.total;
      result.pages.push(record.items.map(x=>({
        id:x.id, status:x.status, domain:x.domain, repo_id:x.repo_id, prompt_excerpt:x.prompt_excerpt,
        sub_direction:x.sub_direction, submitted_date:x.submitted_date
      })));
    }
    const subjects = result.pages.flat().filter(x=>x.domain!=='游戏、图形与多媒体' ||
      /adc-/.test(x.repo_id ?? '') || /训练|解析|标签|样本|特征|梯度|截断|累积|校准|曝光时点/.test(x.prompt_excerpt ?? ''));
    result.selected = subjects.length;
    for (let i = 0; i < subjects.length; i+=5) {
      await Promise.all(subjects.slice(i,i+5).map(async x=>{
        try {
          const detail = await get('/api/v1/submissions/'+x.id);
          result.details.push({id:x.id, status:detail.status, repo_id:detail.repo_id,
            domain:detail.domain, user_prompt:detail.user_prompt, qc_hit_rule:detail.qc_hit_rule,
            qc_conclusion:detail.qc_conclusion});
        } catch (error) { result.errors.push([x.id,String(error)]); }
      }));
    }
  } catch (e) { result.errors.push(String(e)); }
  finally { result.done = true; }
})()
"""
if mode == "start":
    print(js(f"({script.strip()}, 'started')"))
else:
    status = js("JSON.stringify(window.adc016History && {done:adc016History.done,pages:adc016History.pages.length,details:adc016History.details.length,errors:adc016History.errors.slice(0,10),total:adc016History.total,selected:adc016History.selected})")
    print(status)
    if mode=="save" and json.loads(status)["done"]:
        names = ("pages","details","errors")
        numbers = [int(js(f"adc016History.{key}.length")) for key in names]
        output = {}
        for key,num in zip(names,numbers):
            width = 1 if key == "pages" else 20
            output[key] = [item for i in range(0,num,width) for item in
                           json.loads(js(f"JSON.stringify(adc016History.{key}.slice({i},{i+width}))"))]
        output["status"] = json.loads(status)
        (audit/"platform-live.json").write_text(json.dumps(output,ensure_ascii=False,indent=2))
