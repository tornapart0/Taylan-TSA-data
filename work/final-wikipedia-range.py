import concurrent.futures as F, subprocess, os, hashlib, xml.etree.ElementTree as E
from pathlib import Path
m=E.parse('work/wikipedia.meta4').find('.//{*}file')
urls=[x.text for x in m.findall('{*}url')]
p=m.find('{*}pieces')
n=int(p.attrib['length'])
base=12064
def get(i):
    for j in [2,0,1,3,5]*2:
        r=subprocess.run(['curl','-fsSL','--max-time','30','--max-filesize',str(n),'-r',f'{i*n}-{(i+1)*n-1}',urls[j]],capture_output=True)
        if r.returncode==0 and len(r.stdout)==n and hashlib.sha1(r.stdout).hexdigest()==p[i].text:
            return r.stdout
    raise RuntimeError(i)
with F.ThreadPoolExecutor(max_workers=8) as pool: data=b''.join(pool.map(get,range(base,base+16)))
partial=Path('outputs/Books-and-Papers')/(m.attrib['name']+'.part')
try: f=partial.open('r+b',buffering=0)
except FileNotFoundError: raise SystemExit(0)
with f:
    f.seek(base*n)
    if f.write(data)!=len(data): raise RuntimeError('Short write')
    os.fsync(f.fileno())
Path(f'work/wikipedia-chunks/{base}').touch()
