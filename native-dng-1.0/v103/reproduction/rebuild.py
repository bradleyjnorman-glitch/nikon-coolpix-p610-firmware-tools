"""Standard-library independent V10.3 reproduction, exact V10.2 source required.
python rebuild.py V10_2.bin V10_3_NOT_APPROVED.bin (do not use -O)."""
from pathlib import Path
from container_codec import decode,encode,parse
from lzss import decompress,patch_tokens
import hashlib,json,re,struct,sys
raw=Path(sys.argv[1]).read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(raw)=='22cef3b51f7501838cf97c837ef076ddec5df35aaefc7db1ff1967b6c35be64d'
dec=decode(raw);rs,tail=parse(dec);old=rs[0]['payload'];m=bytearray(old)
u=lambda a:struct.unpack_from('<I',old,a)[0]
offset=0x40b800;limit=0x6f2000
orig=old[offset:offset+u(0x122c)]
data=decompress(orig,u(0x1100));patched=bytearray(data);hi=bytearray(old[0x73fa00:0x740200])
for a,p,n in json.loads(Path(__file__).with_name('patches.json').read_text()):
 a=int(a,16);p=bytes.fromhex(p);n=bytes.fromhex(n)
 buf,i=(hi,a-0x8165e800) if a>=0x8165e800 else (patched,a-0x6bf800)
 assert 0<=i<=len(buf)-len(p) and len(p)==len(n) and buf[i:i+len(p)]==p
 buf[i:i+len(n)]=n
packed=patch_tokens(orig,data,patched)[0]
assert offset+len(packed)<=limit and decompress(packed,len(data))==patched
struct.pack_into('<I',m,0x122c,len(packed));m[offset:offset+len(packed)]=packed
m[0x73fa00:0x740200]=hi
h=rs[0]['header'];s=re.search(rb'SUM=(\d+)',h);ss=str(sum(m)&0xffffffff).encode();assert len(ss)==len(s[1])
out=encode(h[:s.start(1)]+ss+h[s.end(1):]+m+dec[rs[0]['end']:])
assert sha(out)=='4e73425e549486f4d61ebb7f5b874cf67609020422c1d7f07d28c59ee847d2c5'
rr,tt=parse(decode(out));assert rr[1:]==rs[1:] and tt==tail and len(out)==len(raw)
Path(sys.argv[2]).write_bytes(out)
print('Exact V10.3 SHA-256:',sha(out))
