"""Build on exact V10.2, same layout, modify rodata solely by verified journal."""
from pathlib import Path
import hashlib,struct,re,sys,json
P=Path(__file__).resolve().parent;root=P.parent;V=root/'v102'
sys.path.insert(0,str(root/'v8test'))
from P610_NativeDNG_Build import decompress,patch_tokens
from container_codec import decode,encode,parse
sha=lambda b:hashlib.sha256(b).hexdigest()
basehash='22cef3b51f7501838cf97c837ef076ddec5df35aaefc7db1ff1967b6c35be64d'
raw=(V/'P610_NativeDNG_V10_2_Experimental_NOT_APPROVED.bin').read_bytes();assert sha(raw)==basehash
dec=decode(raw);rs,tail=parse(dec);assert encode(dec)==raw
old=rs[0]['payload'];m=bytearray(old);assert old==(V/'main_payload.bin').read_bytes()
word=lambda b,a:struct.unpack_from('<I',b,a)[0]
sections=[('text',0x2800,0x1208,0x10e0,0x40b800),('rodata',0x40b800,0x122c,0x1100,0x6f2000),('data',0x6f2000,0x1250,0x1a40,0x73fa00)]
base=(V/'rodata.bin').read_bytes()
target=(root/'stage6/commit/prototype_rodata.bin').read_bytes()
p=bytearray(base); hi=bytearray((V/'prog.bin').read_bytes())
for a,b,c in json.loads((P/'patches.json').read_text()):
 a=int(a,16);b=bytes.fromhex(b);c=bytes.fromhex(c)
 buf,i=(hi,a-0x8165e800) if a>=0x8165e800 else (p,a-0x6bf800)
 assert 0<=i<=len(buf)-len(b) and len(b)==len(c) and buf[i:i+len(b)]==b;buf[i:i+len(c)]=c
assert p==target and hi==(root/'stage6/commit/prototype_prog.bin').read_bytes()
orig=old[0x40b800:0x40b800+word(old,0x122c)];assert decompress(orig,len(base))==base
packed,report=patch_tokens(orig,base,target)
assert decompress(packed,len(target))==target and len(packed)<=0x6f2000-0x40b800
m[0x40b800:0x40b800+len(packed)]=packed;struct.pack_into('<I',m,0x122c,len(packed))
assert m[:0x122c]==old[:0x122c] and m[0x1230:0x40b800]==old[0x1230:0x40b800] and m[0x40b800+len(packed):]==old[0x40b800+len(packed):]
m[0x73fa00:0x740200]=hi
assert m[0x6f2000:0x73fa00]==old[0x6f2000:0x73fa00] and m[0x740200:]==old[0x740200:]
h=rs[0]['header'];s=re.search(rb'SUM=(\d+)',h);ss=str(sum(m)&0xffffffff).encode();assert len(ss)==len(s[1])
out=encode(h[:s.start(1)]+ss+h[s.end(1):]+m+dec[rs[0]['end']:]);assert len(out)==len(raw)
dst=P/'P610_NativeDNG_V10_3_Experimental_NOT_APPROVED.bin';dst.write_bytes(out)
rr,tt=parse(decode(dst.read_bytes()));mm=rr[0]['payload'];assert mm==m and rr[1:]==rs[1:] and tt==tail
for n,off,ln,un,limit in sections:
 b=decompress(mm[off:off+word(mm,ln)],word(mm,un))
 assert b==(target if n=='rodata' else (V/(n+'.bin')).read_bytes())
 (P/(n+'.bin')).write_bytes(b)
prog=mm[0x73fa00:0x740200];assert prog==hi;(P/'prog.bin').write_bytes(prog);(P/'main_payload.bin').write_bytes(mm)
# Compare header/layout, all sector descriptors unchanged except packed rodata length.
for a in (0x1208,0x1250,0x1270,0x1274,0x1294,0x12bc,0x12c0,0x1a60):assert word(mm,a)==word(old,a)
assert mm[0x740200:0x754400]==old[0x740200:0x754400]
print('PASS exact V10.2 base, journal and decoded image readback; all six checksums and other five records unchanged')
print('rodata',len(orig),'->',len(packed),'remaining',0x6f2000-0x40b800-len(packed),'bytes; all loader sector allocations unchanged')
print(dst.name,len(out),sha(out),flush=True)
