"""Exact V10.4 -> V10.5 standard-library rebuild. Do not use -O."""
from pathlib import Path
from container_codec import decode,encode,parse
from lzss import decompress,patch_tokens
import hashlib,json,re,struct,sys
P=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
raw=Path(sys.argv[1]).read_bytes();assert sha(raw)=='002bded316a4cc70ee114070b1affea88d1be6dcf1d740a83901650f7af3b518'
dec=decode(raw);rs,tail=parse(dec);old=rs[0]['payload'];m=bytearray(old);assert encode(dec)==raw
u=lambda a:struct.unpack_from('<I',old,a)[0]
orig=old[0x2800:0x2800+u(0x1208)]
base=decompress(orig,u(0x10e0));text=bytearray(base);prog=bytearray(old[0x73fa00:0x740400])
assert len(prog)==0xa00
for a,p,n in json.loads((P/'patches.json').read_text()):
 a=int(a,16);p=bytes.fromhex(p);n=bytes.fromhex(n)
 buf,i=(prog,a-0x8165e800) if a>=0x8165e800 else (text,a-0x2800)
 assert len(p)==len(n) and 0<=i<=len(buf)-len(p) and buf[i:i+len(p)]==p
 buf[i:i+len(n)]=n
packed=patch_tokens(orig,base,text)[0];assert decompress(packed,len(base))==text and 0x2800+len(packed)<=0x40b800
# Stay within original allocated text sectors; native IPL uses sector ceilings.
assert (len(packed)+511)//512==(len(orig)+511)//512
m[0x2800:0x2800+len(packed)]=packed;struct.pack_into('<I',m,0x1208,len(packed))
m[0x73fa00:0x740400]=prog
assert (u(0x1b88),u(0x1b8c))==(0x81662440,0xdb600)
struct.pack_into('<II',m,0x1b88,0x81660440,0xdd600)
assert 0x81660440+0xdd600==0x81662440+0xdb600==0x8173da40
spans=[(0x1208,0x120c),(0x1b88,0x1b90),(0x2800,0x2800+len(packed)),(0x73fa00,0x740400)]
pos=0
for lo,hi in spans:assert old[pos:lo]==m[pos:lo];pos=hi
assert old[pos:]==m[pos:]
h=rs[0]['header'];s=re.search(rb'SUM=(\d+)',h);ss=str(sum(m)&0xffffffff).encode();assert len(ss)==len(s[1])
out=encode(h[:s.start(1)]+ss+h[s.end(1):]+m+dec[rs[0]['end']:]);assert len(out)==len(raw)
rr,tt=parse(decode(out));assert rr[0]['payload']==m and rr[1:]==rs[1:] and tt==tail
Path(sys.argv[2]).write_bytes(out)
if '--verify' in sys.argv:assert sha(out)==(P/'candidate.sha256').read_text().strip()
else:
 assert text==(P/'prototype_text.bin').read_bytes() and prog==(P/'prototype_prog.bin').read_bytes()
 for name,b in [('main_payload',m),('prog',prog),('text',text)]: (P/(name+'.bin')).write_bytes(b)
 (P/'candidate.sha256').write_text(sha(out)+'\n')
print('PASS exact base, 6 record checksums, 5 unchanged records, exact patch journal, .rtosmem end unchanged, text packed',len(orig),'->',len(packed),'margin',0x40b800-0x2800-len(packed))
print('V10.5 SHA-256',sha(out),len(out))
