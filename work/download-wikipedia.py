import concurrent.futures
import hashlib
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

meta = ET.parse('work/wikipedia.meta4').find('.//{*}file')
size = int(meta.findtext('{*}size'))
pieces = meta.find('{*}pieces')
unit = int(pieces.attrib['length'])
hashes = [p.text for p in pieces]
urls = [u.text for u in meta.findall('{*}url')]
mirrors = [urls[0], urls[1], urls[2], urls[3], urls[5]]
dest = Path('outputs/Books-and-Papers') / meta.attrib['name']
partial = dest.with_suffix('.zim.part')
state = Path('work/wikipedia-chunks')
state.mkdir(exist_ok=True)
width = 16
starts = list(range(0, len(hashes), width))
with partial.open('a+b') as file:
    file.truncate(size)
fd = os.open(partial, os.O_WRONLY)

def fetch(i):
    marker = state / str(i)
    j = min(i + width, len(hashes))
    start, end = i * unit, min(j * unit, size)
    if marker.exists():
        return end - start
    for attempt in range(10):
        url = mirrors[(i // width + attempt) % len(mirrors)]
        result = subprocess.run(['curl', '-fsSL', '--connect-timeout', '10',
                                 '--max-time', '360', '--max-filesize', str(end-start),
                                 '-r', f'{start}-{end-1}', url], capture_output=True)
        data = result.stdout
        if result.returncode or len(data) != end-start:
            continue
        if any(hashlib.sha1(data[k*unit:(k+1)*unit]).hexdigest() != hashes[i+k]
               for k in range(j-i)):
            continue
        view = memoryview(data)
        offset = start
        while view:
            n = os.pwrite(fd, view, offset)
            view = view[n:]
            offset += n
        marker.touch()
        return end - start
    raise RuntimeError(f'Unable to download byte range {start}-{end-1}')

try:
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as pool:
        jobs = [pool.submit(fetch, i) for i in starts]
        for job in concurrent.futures.as_completed(jobs):
            done += job.result()
            print(f'{done}/{size}', flush=True)
    os.fsync(fd)
finally:
    os.close(fd)
with partial.open('rb') as file:
    digest = hashlib.file_digest(file, 'sha256').hexdigest()
expected = meta.findtext('{*}hash[@type="sha-256"]')
if digest != expected:
    raise RuntimeError(f'Unexpected SHA-256: {digest}')
partial.rename(dest)
print(f'Verified and installed {dest}', flush=True)
