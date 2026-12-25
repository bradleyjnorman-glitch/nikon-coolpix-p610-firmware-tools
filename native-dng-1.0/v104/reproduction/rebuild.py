"""Standard-library exact V10.3 -> V10.4 container rebuild. Do not use -O."""
from pathlib import Path
from container_codec import decode,encode,parse
import hashlib,json,re,struct,sys
P=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=Path(sys.argv[1]).read_bytes();assert sha(raw)=='4e73425e549486f4d61ebb7f5b874cf67609020422c1d7f07d28c59ee847d2c5'
dec=decode(raw);rs,tail=parse(dec);old=rs[0]['payload'];m=bytearray(old)
assert encode(dec)==raw
u=lambda a:struct.unpack_from('<I',old,a)[0]
assert (u(0x1270),u(0x1274),u(0x1294),u(0x12bc),u(0x12c0),u(0x1a60))==(0x1073fa00,0x800,0x10740200,0x10740200,0x1410c,0x800)
hi=bytearray(old[0x73fa00:0x740200])+bytes(512)
for a,p,n in json.loads((P/'patches.json').read_text()):
 i=int(a,16)-0x8165e800;p=bytes.fromhex(p);n=bytes.fromhex(n)
 assert 0<=i<=len(hi)-len(p) and len(p)==len(n) and hi[i:i+len(p)]==p
 hi[i:i+len(n)]=n
assert not any(old[0x754400:0x754600])
m[0x740400:0x754600]=old[0x740200:0x754400]
m[0x73fa00:0x740400]=hi
spans=[(0x73fa00,0x754600)]
for off,val in [(0x1274,0xa00),(0x1294,0x10740400),(0x12bc,0x10740400),(0x1a60,0xa00)]:
 struct.pack_into('<I',m,off,val);spans.append((off,off+4))
pos=0
for lo,hiend in sorted(spans):
 assert m[pos:lo]==old[pos:lo];pos=hiend
assert m[pos:]==old[pos:]
h=rs[0]['header'];s=re.search(rb'SUM=(\d+)',h);ss=str(sum(m)&0xffffffff).encode();assert len(ss)==len(s[1])
out=encode(h[:s.start(1)]+ss+h[s.end(1):]+m+dec[rs[0]['end']:]);assert len(out)==len(raw)
rr,tt=parse(decode(out));assert rr[0]['payload']==m and rr[1:]==rs[1:] and tt==tail
Path(sys.argv[2]).write_bytes(out)
if '--verify' in sys.argv:
 assert sha(out)==(P/'candidate.sha256').read_text().strip()
else:
 (P/'candidate.sha256').write_text(sha(out)+'\n')
 (P/'main_payload.bin').write_bytes(m);(P/'prog.bin').write_bytes(hi)
print('PASS exact base, 6 record checksums, 5 unchanged records, changed spans and exact main readback')
print('V10.4 SHA-256',sha(out),len(out))
