"""Read V7 metadata state from an original V7 DNG or zip of matched files."""
import struct,sys,zipfile
from pathlib import Path
def show(n,h):
    if len(h)<1024 or h[:2]!=b'II':raise ValueError('not P610 little-endian DNG')
    mode,flag,source=struct.unpack_from('<3I',h,576)
    print(n,'mode',mode,'cache flag',hex(flag),'selected shutter input',source)
p=Path(sys.argv[1])
if p.suffix.lower()=='.zip':
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if n.lower().endswith('.dng'):
                with z.open(n) as f:show(n,f.read(1024))
else:
    with p.open('rb') as f:show(p.name,f.read(1024))
