#!/usr/bin/env python3
"""Generate exact tested P610 V10.5 from exact stock Nikon P610 V1.3; no camera I/O."""
import argparse, hashlib, sys, tempfile, os, subprocess
from pathlib import Path
from container_codec import decode, encode, parse
STOCK='0c77d166e3002ad0661b5212762a8de3088f4c234cb91665c0a589687ceba9ed'
FINAL='5f0b3c1e2d477f9a0283a19ab2eb7559db59b326ab207aacbe2183a43e5da3e0'
SIZE=70624672
ROOT=Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def save_verified(out,data):
    require(len(data)==SIZE and sha(data)==FINAL,'Output differs from tested V10.5. Refusing to save.')
    out=Path(out)
    if out.exists():
        require(out.is_file() and sha(out.read_bytes())==FINAL,'Destination already exists with different data; choose another output.')
        return
    out.parent.mkdir(parents=True,exist_ok=True)
    fd,p=tempfile.mkstemp(prefix='p610-',suffix='.tmp',dir=out.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
        require(sha(Path(p).read_bytes())==FINAL,'Output read-back failed.')
        # Do not overwrite existing files, even if a race creates the destination.
        os.link(p,out)
    finally: Path(p).unlink(missing_ok=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stock',type=Path,nargs='?',default=ROOT/'stock/firmware.bin')
    p.add_argument('--output',type=Path,default=ROOT/'output/firmware/firmware.bin')
    p.add_argument('--verify',type=Path,help='Verify an existing V10.5 binary without writing anything')
    a=p.parse_args()
    if a.verify:
        require(a.verify.stat().st_size==SIZE and sha(a.verify.read_bytes())==FINAL,'File is not exact tested V10.5')
        print('PASS exact V10.5 SHA-256',FINAL);return
    require(a.stock.resolve()!=a.output.resolve(),'Input and output must differ')
    import subprocess
    subprocess.run([sys.executable,str(ROOT/'build_from_source.py'),str(a.stock),'--output',str(a.output),'--prelinked'],check=True)
if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as exc: sys.exit('ERROR: '+str(exc))
