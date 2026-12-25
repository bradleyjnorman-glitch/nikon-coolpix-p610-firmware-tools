#!/usr/bin/env python3
"""Lossless Nikon P610 stock container decoder/encoder. No camera I/O.
Decode: python3 p610-v24-container.py decode IMAGE OUTDIR
Encode: python3 p610-v24-container.py encode OUTDIR IMAGE
Round-trip audit: python3 p610-v24-container.py audit IMAGE OUTDIR REBUILT
"""
from pathlib import Path
import sys, hashlib, json, re
PERM=(2,0,3,1,5,7,4,6,11,10,9,8,14,12,13,15)
INV=tuple(PERM.index(i) for i in range(16))
SUB=bytes((0xbb-x)&255 for x in range(256))
INV_SUB=bytes((0xbb-x)&255 for x in range(256))
NAMES=('main','NPROG','NDATA','IPL','SPF','VRM')
def digest(b): return hashlib.sha256(b).hexdigest()
def decode(data):
    if len(data)%16: raise ValueError('container length is not a multiple of transform block')
    s=data.translate(SUB); out=bytearray(len(s))
    for j,p in enumerate(PERM): out[j::16]=s[p::16]
    return bytes(out)
def encode(data):
    if len(data)%16: raise ValueError('decoded container length is not a multiple of transform block')
    out=bytearray(len(data))
    # inverse transpose: encoded input slot PERM[j] holds transformed decoded output j
    for j,p in enumerate(PERM): out[p::16]=data[j::16]
    return bytes(out).translate(INV_SUB)
def parse(decoded):
    records=[]; pos=0
    for name in NAMES:
        if pos+256>len(decoded): raise ValueError('truncated header: '+name)
        h=decoded[pos:pos+256]
        line=h.split(b'\r\n',1)[0].decode('ascii')
        m=re.search(r'LENGTH=(\d+).* SUM=(\d+)',line)
        if not m: raise ValueError(f'bad {name} header at {pos:#x}: {line!r}')
        n,sm=map(int,m.groups()); end=pos+256+n
        if end>len(decoded): raise ValueError('truncated record '+name)
        payload=decoded[pos+256:end]
        actual=sum(payload)&0xffffffff
        if actual!=sm: raise ValueError(f'{name} SUM mismatch {actual} != {sm}')
        records.append(dict(name=name,start=pos,header=h,payload=payload,length=n,sum=sm,end=end,text=line))
        pos=end
    return records,decoded[pos:]
def write_parts(decoded,outdir):
    outdir.mkdir(parents=True,exist_ok=True)
    records,tail=parse(decoded); manifest={'decoded_container_bytes':len(decoded),'records':[],'trailing_decoded_bytes':tail.hex()}
    for r in records:
        stem=r['name']; (outdir/f'{stem}.header').write_bytes(r['header']);(outdir/f'{stem}.payload').write_bytes(r['payload'])
        manifest['records'].append({k:r[k] for k in ('name','start','length','sum','end','text')})
    (outdir/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest
def assemble(outdir):
    m=json.loads((outdir/'manifest.json').read_text()); parts=[]
    for r in m['records']:
        h=(outdir/f"{r['name']}.header").read_bytes();p=(outdir/f"{r['name']}.payload").read_bytes()
        if len(h)!=256 or len(p)!=r['length']: raise ValueError('component size mismatch '+r['name'])
        if (sum(p)&0xffffffff)!=r['sum']: raise ValueError('component checksum mismatch '+r['name'])
        parts.extend((h,p))
    parts.append(bytes.fromhex(m['trailing_decoded_bytes']))
    return b''.join(parts)
def audit(src,outdir,rebuilt):
    raw=Path(src).read_bytes(); dec=decode(raw); manifest=write_parts(dec,Path(outdir))
    rebuilt_bytes=encode(assemble(Path(outdir)));Path(rebuilt).write_bytes(rebuilt_bytes)
    mismatch=next((i for i,(a,b) in enumerate(zip(raw,rebuilt_bytes)) if a!=b),None)
    result={'source':str(src),'source_bytes':len(raw),'source_sha256':digest(raw),'decoded_bytes':len(dec),'record_count':len(manifest['records']),'records':manifest['records'],'trailing_decoded_bytes':manifest['trailing_decoded_bytes'],'rebuilt_bytes':len(rebuilt_bytes),'rebuilt_sha256':digest(rebuilt_bytes),'byte_identical':raw==rebuilt_bytes,'first_difference':None if mismatch is None else hex(mismatch),'roundtrip_not_copying_source':Path(rebuilt).resolve()!=Path(src).resolve()}
    Path(outdir,'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    if not result['byte_identical']: raise SystemExit(2)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='decode':
        raw=Path(sys.argv[2]).read_bytes();write_parts(decode(raw),Path(sys.argv[3]))
    elif mode=='encode': Path(sys.argv[3]).write_bytes(encode(assemble(Path(sys.argv[2]))))
    elif mode=='audit': audit(sys.argv[2],sys.argv[3],sys.argv[4])
    else: raise SystemExit('mode must be decode, encode, or audit')
