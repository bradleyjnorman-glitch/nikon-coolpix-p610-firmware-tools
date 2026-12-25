"""Reproduce V10.1 from the exact V10 BIN and the accompanying patch journal.
Usage: python rebuild.py V10.bin V10_1_NOT_APPROVED.bin
No external dependencies or camera I/O. Do not use Python -O.
"""
from pathlib import Path
from container_codec import decode,encode,parse
from lzss import decompress,patch_tokens
import hashlib,json,re,struct,sys
raw=Path(sys.argv[1]).read_bytes()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(raw)=='355942b443026ba4191d9d1ceb6a1038f4e0484ead8ff92358d93ecdf8201df6'
dec=decode(raw);rs,tail=parse(dec);old=rs[0]['payload'];m=bytearray(old)
u=lambda a:struct.unpack_from('<I',old,a)[0]
patches=json.loads(Path(__file__).with_name('patches.json').read_text())['patches']
used=set()
for base,off,ln,un,limit in [(0x2800,0x2800,0x1208,0x10e0,0x40b800),(0x6bf800,0x40b800,0x122c,0x1100,0x6f2000),(0x8165e800,0x73fa00,None,None,0x740200)]:
 orig=old[off:off+u(ln)] if ln else old[off:0x740000]+bytes(512)
 data=decompress(orig,u(un)) if ln else orig
 patched=bytearray(data)
 for j,(a,p,n,reason) in enumerate(patches):
  a=int(a,16)-base;p=bytes.fromhex(p);n=bytes.fromhex(n)
  if 0<=a<len(patched):
   assert len(p)==len(n) and patched[a:a+len(p)]==p
   patched[a:a+len(n)]=n;used.add(j)
 packed=patch_tokens(orig,data,patched)[0] if ln else patched
 assert off+len(packed)<=limit
 if ln:
  assert decompress(packed,len(patched))==patched
  struct.pack_into('<I',m,ln,len(packed))
 m[off:off+len(packed)]=packed
assert len(used)==len(patches)
assert (u(0x1270),u(0x1274),u(0x1294),u(0x12bc),u(0x12c0),u(0x1a60))==(0x1073fa00,0x600,0x10740000,0x10740000,0x1410c,0x600)
m[0x740200:0x754400]=old[0x740000:0x754200]
for off,val in [(0x1274,0x800),(0x1294,0x10740200),(0x12bc,0x10740200),(0x1a60,0x800)]:struct.pack_into('<I',m,off,val)
h=rs[0]['header'];s=re.search(rb'SUM=(\d+)',h);ss=str(sum(m)&0xffffffff).encode();assert len(ss)==len(s[1])
out=encode(h[:s.start(1)]+ss+h[s.end(1):]+m+dec[rs[0]['end']:])

assert sha(out)=='710cdb5daa9a95dc60d4629893e57cb0878027f1501dfed6af00642e2947f9b8'
rr,tt=parse(decode(out));assert rr[1:]==rs[1:] and tt==tail
Path(sys.argv[2]).write_bytes(out)
print('Exact V10.1 SHA-256:',sha(out))
