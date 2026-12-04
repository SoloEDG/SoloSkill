from pathlib import Path
import sys
p=Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project')/sys.argv[1]
text=Path(sys.argv[2]).read_text()
for block in text.split('\n@@ '):
    name,body=block.split('\n',1)
    name=name.removeprefix('@@ ')
    target=p/name
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(body.strip()+'\n')
print(p)
