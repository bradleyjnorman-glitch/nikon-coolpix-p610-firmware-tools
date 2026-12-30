#!/usr/bin/env python3
"""Build exact tested NativeDNG + AF from stock V1.3 or exact NativeDNG 1.0.
No camera connection, no need to install interim firmware."""
import argparse, hashlib, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path
from container_codec import decode, encode, parse
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'v105/reproduction'))
from lzss import decompress, patch_tokens
STOCK='0c77d166e3002ad0661b5212762a8de3088f4c234cb91665c0a589687ceba9ed'
BASE='5f0b3c1e2d477f9a0283a19ab2eb7559db59b326ab207aacbe2183a43e5da3e0'
FINAL='f36d5fdf830843514dd0039b04199e12f0b8ebd9a5d67b2ac30a0bd65fd599a9'
SIZE=70624672
def sha(b): return hashlib.sha256(b).hexdigest()
def require(condition,message):
    if not condition: raise ValueError(message)
def stage(raw,s):
    require(len(raw)==SIZE and sha(raw)==s['input_sha256'],'Wrong stage input.')
    dec=decode(raw); require(encode(dec)==raw,'Container round trip failed.')
    rs,tail=parse(dec);old=rs[0]['payload'];m=bytearray(old)
    rd=lambda o:struct.unpack_from('<I',old,o)[0]
    orig=old[0x2800:0x2800+rd(0x1208)]
    base=decompress(orig,rd(0x10e0))
    require(sha(base)==s['input_text_sha256'],'Wrong expanded text hash.')
    target=bytearray(base)
    for address,expected,replacement in s['patches']:
        i=int(address,16)-0x2800;a=bytes.fromhex(expected);b=bytes.fromhex(replacement)
        require(len(a)==len(b) and 0<=i<=len(target)-len(a)
                and target[i:i+len(a)]==a,'Patch anchor mismatch at '+address)
        target[i:i+len(a)]=b
    require(sha(target)==s['output_text_sha256'],'Expanded patch hash mismatch.')
    packed,_=patch_tokens(orig,base,target)
    require(decompress(packed,len(base))==target,'Compression validation failed.')
    require((len(orig)+511)//512==(len(packed)+511)//512 and
            0x2800+len(packed)<=0x40b800,'Text sector footprint changed.')
    m[0x2800:0x2800+len(packed)]=packed
    struct.pack_into('<I',m,0x1208,len(packed))
    require(m[:0x1208]==old[:0x1208] and m[0x120c:0x2800]==old[0x120c:0x2800]
            and m[0x2800+len(packed):]==old[0x2800+len(packed):],
            'Unexpected data modified.')
    h=rs[0]['header'];ss=re.search(rb'SUM=(\d+)',h)
    require(ss is not None,'Missing checksum field.')
    news=str(sum(m)&0xffffffff).encode()
    require(len(news)==len(ss[1]),'Checksum width changed.')
    result=encode(h[:ss.start(1)]+news+h[ss.end(1):]+m+dec[rs[0]['end']:])
    rr,tt=parse(decode(result))
    require(rr[0]['payload']==m and rr[1:]==rs[1:] and tt==tail,
            'Other records or trailer changed.')
    require(len(result)==SIZE and sha(result)==s['output_sha256'],'Stage binary hash mismatch.')
    print('PASS exact stage SHA-256',sha(result))
    return result
def main():
    require(__debug__,'Do not run with Python -O.')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path,nargs='?',default=ROOT/'stock/firmware.bin')
    p.add_argument('--output',type=Path,default=ROOT/'output-af/firmware/firmware.bin')
    p.add_argument('--verify',type=Path,help='Verify exact tested AF firmware.')
    a=p.parse_args()
    if a.verify:
        require(a.verify.stat().st_size==SIZE and sha(a.verify.read_bytes())==FINAL,'Not the exact tested AF binary.')
        print('PASS exact tested NativeDNG + AF SHA-256',FINAL);return
    require(a.input.resolve()!=a.output.resolve(),'Input and output must differ.')
    require(a.input.stat().st_size==SIZE,'Wrong input size.')
    raw=a.input.read_bytes();h=sha(raw)
    require(h in (STOCK,BASE),'Only exact Nikon stock V1.3 or NativeDNG 1.0 accepted.')
    if h==STOCK:
        with tempfile.TemporaryDirectory(prefix='p610-base-') as work:
            out=Path(work)/'firmware.bin'
            subprocess.run([sys.executable,str(ROOT/'patch.py'),str(a.input.resolve()),'--output',str(out)],check=True)
            raw=out.read_bytes()
    require(sha(raw)==BASE,'NativeDNG 1.0 base hash mismatch.')
    for s in json.loads((ROOT/'af_patches.json').read_text(encoding='utf-8')):
        raw=stage(raw,s)
    require(sha(raw)==FINAL and len(raw)==SIZE,'Not exact final tested binary.')
    if a.output.exists():
        require(a.output.is_file() and sha(a.output.read_bytes())==FINAL,
                'Output exists with different data; choose another output.')
        print('Output already matches:',a.output);return
    a.output.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='p610-af-',suffix='.tmp',dir=a.output.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        require(sha(Path(name).read_bytes())==FINAL,'Write readback failed.')
        os.link(name,a.output) # refuse accidental overwrite
    finally:Path(name).unlink(missing_ok=True)
    print('PASS exact tested NativeDNG + AF:',a.output)
if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
        sys.exit('ERROR: '+str(exc))
