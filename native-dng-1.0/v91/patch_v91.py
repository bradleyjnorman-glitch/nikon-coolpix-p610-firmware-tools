"""Minimal offline patch of exact V9 firmware, no camera access."""
from pathlib import Path
import sys,hashlib,re,struct
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v8test'))
from container_codec import decode,encode,parse
BASE=0x73fa00
V9_SHA='9aec3da898114f020e1ed030c31aa59a7f0ac7b0bea62ed4d75959370e639ccf'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(src,dst):
 raw=Path(src).read_bytes();assert len(raw)==70624672 and sha(raw)==V9_SHA
 d=decode(raw);records,tail=parse(d);assert encode(d)==raw
 m=bytearray(records[0]['payload'])
 assert struct.unpack_from('<4I',m,0x1270)==(0x1073fa00,1536,0x21,0x1a54)
 assert struct.unpack_from('<3I',m,0x1a5c)==(0x8165e800,1536,0x29)
 # surrounding stores prove intended AsShotNeutral denominators
 assert m[BASE+0x250:BASE+0x268].hex()=='b010cce18020a0e1b420cce1b011cce18320a0e1b421cce1'
 for off,old,new in [(0x254,0xe1a02080,0xe1a02100),(0x260,0xe1a02083,0xe1a02103)]:
  assert struct.unpack_from('<I',m,BASE+off)[0]==old
  struct.pack_into('<I',m,BASE+off,new)
  print(f'ARM {0x8165e800+off:#x}: {old:08x} -> {new:08x}',flush=True)
 original=records[0]['payload']
 assert m[:BASE+0x254]==original[:BASE+0x254] and m[BASE+0x258:BASE+0x260]==original[BASE+0x258:BASE+0x260] and m[BASE+0x264:]==original[BASE+0x264:]
 h=records[0]['header'];s=re.search(rb'SUM=(\d+)',h);newsum=str(sum(m)&0xffffffff).encode();assert len(newsum)==len(s[1])
 h2=h[:s.start(1)]+newsum+h[s.end(1):]
 out=encode(h2+bytes(m)+d[records[0]['end']:]);assert len(out)==len(raw)
 d2=decode(out);check,tail2=parse(d2);assert check[0]['payload']==m and check[0]['header']==h2 and check[1:]==records[1:] and tail2==tail
 allowed={i for start in (BASE+0x254,BASE+0x260) for i in range(256+start,256+start+4)}|set(range(s.start(1),s.end(1)))
 actual={i for i,(x,y) in enumerate(zip(d,d2)) if x!=y};assert actual<=allowed
 print('Changed decoded bytes:',[hex(i) for i in sorted(actual)],flush=True)
 print('PASS exact V9 baseline; six record checksums; other five records byte-for-byte; only two code words and main checksum altered',flush=True)
 Path(dst).write_bytes(out);print('candidate',len(out),sha(out),flush=True)
if __name__=='__main__':patch(sys.argv[1],sys.argv[2])
