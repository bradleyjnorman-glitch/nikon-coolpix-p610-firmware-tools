"""Build only against exact V10, preserve all other container components."""
from pathlib import Path
import sys,struct,hashlib,re,json
sys.path.insert(0,str(Path('v8test').resolve()))
from container_codec import decode,encode,parse
from P610_NativeDNG_Build import decompress,patch_tokens,word
V=Path('v10');P=Path('v101')
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(V/'P610_NativeDNG_V10_Experimental_NOT_APPROVED.bin').read_bytes()
assert sha(raw)=='355942b443026ba4191d9d1ceb6a1038f4e0484ead8ff92358d93ecdf8201df6'
dec=decode(raw);rs,tail=parse(dec);assert encode(dec)==raw
old=rs[0]['payload'];m=bytearray(old);assert old==(V/'main_payload.bin').read_bytes()
spans=[]
sections=[('text',0x2800,0x1208,0x10e0,0x40b800),('rodata',0x40b800,0x122c,0x1100,0x6f2000),('data',0x6f2000,0x1250,0x1a40,0x73fa00)]
for n,off,ln,un,limit in sections:
 base=(V/(n+'.bin')).read_bytes()
 target=(P/('prototype_'+n+'.bin')).read_bytes() if n!='data' else base
 assert len(base)==len(target)==word(m,un)
 orig=old[off:off+word(old,ln)];assert decompress(orig,len(base))==base
 if n=='data':continue
 packed,report=patch_tokens(orig,base,target)
 assert decompress(packed,len(target))==target and len(packed)<=limit-off
 m[off:off+len(packed)]=packed;struct.pack_into('<I',m,ln,len(packed))
 spans.extend([(off,off+len(packed)),(ln,ln+4)])
 print(n,len(orig),'->',len(packed),'remaining',limit-off-len(packed),flush=True)
target=(P/'prototype_prog.bin').read_bytes()
assert len(target)==2048 and old[0x73fa00:0x740000]==(V/'prog.bin').read_bytes()
assert target[:1536]==old[0x73fa00:0x740000]
# Shift existing .lang0 source only by one NAND sector to make room for
# one additional .prog sector. Linked virtual destinations stay exact.
assert (word(old,0x1270),word(old,0x1274),word(old,0x1294),word(old,0x12bc),word(old,0x12c0),word(old,0x1a60))==(0x1073fa00,0x600,0x10740000,0x10740000,0x1410c,0x600)
assert 0x740200+0x14200<=0x754800
lang=old[0x740000:0x754200] # includes original sector padding
m[0x740200:0x754400]=lang
m[0x73fa00:0x740200]=target
spans.append((0x73fa00,0x754400))
for off,val in [(0x1274,0x800),(0x1294,0x10740200),(0x12bc,0x10740200),(0x1a60,0x800)]:
 struct.pack_into('<I',m,off,val);spans.append((off,off+4))
assert m[0x740200:0x754400]==lang
pos=0
for lo,hi in sorted(spans):
 assert m[pos:lo]==old[pos:lo];pos=hi
assert m[pos:]==old[pos:]
h=rs[0]['header'];s=re.search(rb'SUM=(\d+)',h);newsum=str(sum(m)&0xffffffff).encode();assert len(newsum)==len(s[1])
h2=h[:s.start(1)]+newsum+h[s.end(1):]
out=encode(h2+bytes(m)+dec[rs[0]['end']:]);assert len(out)==len(raw)
dst=P/'P610_NativeDNG_V10_1_Experimental_NOT_APPROVED.bin';dst.write_bytes(out)
final=dst.read_bytes();rr,tt=parse(decode(final));mm=rr[0]['payload']
assert mm==m and rr[0]['header']==h2 and rr[1:]==rs[1:] and tt==tail
for n,off,ln,un,limit in sections:
 b=decompress(mm[off:off+word(mm,ln)],word(mm,un))
 assert b==((P/('prototype_'+n+'.bin')).read_bytes() if n!='data' else (V/'data.bin').read_bytes())
 (P/(n+'.bin')).write_bytes(b)
b=mm[0x73fa00:0x740200];assert b==target;(P/'prog.bin').write_bytes(b);(P/'main_payload.bin').write_bytes(mm)
# Verify all decoded byte changes exactly match the patch journal.
for name,addr in [('text',0x2800),('rodata',0x6bf800),('prog',0x8165e800)]:
 a=bytearray((V/(name+'.bin')).read_bytes());a+=bytes(512) if name=='prog' else b''
 for address,prior,new,why in json.loads((P/'patches.json').read_text())['patches']:
  i=int(address,16)-addr
  if i<0 or i>=len(a):continue
  p=bytes.fromhex(prior);n=bytes.fromhex(new);assert a[i:i+len(p)]==p,why;a[i:i+len(n)]=n
 assert a==(P/(name+'.bin')).read_bytes()
assert mm[0x740200:0x754400]==old[0x740000:0x754200]
print('PASS all six checksums, 5 other records and non-target bytes unchanged, exact decoded patch journal',flush=True)
print(dst,len(final),sha(final),flush=True)
