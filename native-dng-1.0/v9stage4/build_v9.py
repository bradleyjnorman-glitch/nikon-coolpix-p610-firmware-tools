"""Build an offline V9 candidate (NOT APPROVED) and verify exact binary reload.
No camera access. Original non-target sections and all other records preserved.
"""
import hashlib,re,struct,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
if '--prelinked' in sys.argv:
 j=json.loads(Path(__file__).with_name('prelinked.json').read_text())
 extension,main,high,prefix=(bytes.fromhex(j[k]) for k in ('extension','main','high','prefix'))
 HIGH=j['HIGH'];detours={int(k):bytes.fromhex(v) for k,v in j['detours'].items()}
 anchors={int(k):bytes.fromhex(v) for k,v in j['anchors'].items()}
else:
 from link_v9 import *
 anchors={0x147e60:asm('bl 0x144810',0x147e60),0x147f88:asm('bleq 0x1443d0',0x147f88),0x147f8c:asm('ldrb r0,[r4,#0x90]',0x147f8c)}
sys.path.insert(0,str(root/'v8test'))
from container_codec import decode,encode,parse
from lzss_v9 import parse_tokens,decompress,patch_tokens,word,put

def sha(b):return hashlib.sha256(b).hexdigest()
def suffix_pack(src,old,suffix):
 tokens=[];pos=0
 for lit,raw,dat in parse_tokens(src,len(old)):
  tokens.append((lit,raw));assert dat==old[pos:pos+len(dat)];pos+=len(dat)
 target=old+suffix;i=len(old)
 while i<len(target):
  for n in range(min(18,len(target)-i),2,-1):
   j=target.rfind(target[i:i+n],max(0,i-4096),i)
   if j>=0:
    off=(0xfee+j)&4095;tokens.append((False,bytes([off&255,((off>>8)<<4)|(n-3)])));i+=n;break
  else:tokens.append((True,target[i:i+1]));i+=1
 out=bytearray()
 for i in range(0,len(tokens),8):
  group=tokens[i:i+8];out.append(sum(lit<<k for k,(lit,_) in enumerate(group)));out.extend(b''.join(raw for _,raw in group))
 return bytes(out)+b'\xff'
def build():
 raw=Path(sys.argv[1]).read_bytes()
 assert sha(raw)=='0c77d166e3002ad0661b5212762a8de3088f4c234cb91665c0a589687ceba9ed'
 decoded=decode(raw);records,tail=parse(decoded);assert encode(decoded)==raw
 m=bytearray(records[0]['payload']);stock=bytes(m);assert len(m)==0x755000
 assert (word(m,0x10dc),word(m,0x10e0),word(m,0x1204),word(m,0x1208))==(0x2800,0x6bcd40,0x10002800,0x408966)
 assert (word(m,0x10fc),word(m,0x1100),word(m,0x1228),word(m,0x122c))==(0x6bf800,0x604214,0x1040b800,0x2e60ac)
 assert (word(m,0x124c),word(m,0x1250),word(m,0x1a3c),word(m,0x1a40))==(0x106f2000,0x4d86e,0x80cc4000,0xb1c6c)
 assert (word(m,0x1270),word(m,0x1274),word(m,0x1278),word(m,0x127c),word(m,0x1a5c),word(m,0x1a60))==(0x10740000,0,4,0x1a54,0x80d76000,0)
 assert (word(m,0x1b68),word(m,0x1b6c),word(m,0x1b88))==(0x81562440,0x100000,0x81662440)
 aoff,boff,doff,poff=0x2800,0x40b800,0x6f2000,0x73fa00
 a=m[aoff:aoff+word(m,0x1208)];b=m[boff:boff+word(m,0x122c)];d=m[doff:doff+word(m,0x1250)]
 aa=decompress(a,word(m,0x10e0));bb=decompress(b,word(m,0x1100));dd=decompress(d,word(m,0x1a40))
 assert [sha(x) for x in (aa,bb,dd)]==['e0d1e765c64e8bcb2f57e74ecf4664ef18401b4977985b26834d79914aea9811','2c517aa96e5ee32fb2eb252fbce4045f94d5f177ba9b042c7075a56bf80a4533','2fa62976c0809fe1769c7d872418341e96c6ba22de49526b2a88ca61c492b2e4']
 at=bytearray(aa)
 for va,v in detours.items():
  i=va-0x2800;assert at[i:i+4]==anchors[va];at[i:i+4]=v
 assert word(at,0x6bc5c8-0x2800)==0x81662440;put(at,0x6bc5c8-0x2800,0x8165e440)
 at+=extension;assert len(at)+0x2800==0x6bf800
 bt=bb+b'\0'*12+main;assert len(bt)+0x6bf800==0xcc4000
 dt=dd+prefix;assert len(dt)+0x80cc4000<0x80d76000
 ac,ar=patch_tokens(a,aa,at);bc,br=patch_tokens(b,bb,bt);dc=suffix_pack(d,dd,prefix)
 for x,y,n in [(ac,at,boff-aoff),(bc,bt,doff-boff),(dc,dt,poff-doff)]:assert len(x)<=n and decompress(x,len(y))==y
 assert poff+len(high)==0x740000
 print('packed section margins',boff-aoff-len(ac),doff-boff-len(bc),poff-doff-len(dc),flush=True)
 edits={0x10e0:len(at),0x1208:len(ac),0x1100:len(bt),0x122c:len(bc),0x111c:0xcc4000,0x1a40:len(dt),0x1250:len(dc),0x1270:0x1073fa00,0x1274:len(high),0x1278:0x21,0x1a5c:HIGH,0x1a60:len(high),0x1a64:0x29,0x1b6c:0xfc000}
 spans=[]
 for o,x in edits.items():put(m,o,x);spans.append((o,o+4))
 for o,x in [(aoff,ac),(boff,bc),(doff,dc),(poff,high)]:m[o:o+len(x)]=x;spans.append((o,o+len(x)))
 cur=0
 for l,r in sorted(spans):
  assert l>=cur and m[cur:l]==stock[cur:l];cur=r
 assert m[cur:]==stock[cur:]
 # Exact original expanded code except 4 words and added extension.
 changed={i for i,(x,y) in enumerate(zip(aa,at)) if x!=y}
 assert changed<=set(j for v in [*detours,0x6bc5c8] for j in range(v-0x2800,v-0x2800+4))
 h=records[0]['header'];match=re.search(rb'SUM=(\d+)',h);val=str(sum(m)&0xffffffff).encode();assert len(val)==len(match[1])
 h=h[:match.start(1)]+val+h[match.end(1):]
 out=encode(h+bytes(m)+decoded[records[0]['end']:]);assert len(out)==len(raw)
 check,tail2=parse(decode(out));assert tail2==tail and len(check)==len(records)
 assert all(x['header']==y['header'] and x['payload']==y['payload'] for x,y in zip(records[1:],check[1:]))
 mm=check[0]['payload'];assert mm==m
 for off,lenoff,rawbytes in [(aoff,0x1208,at),(boff,0x122c,bt),(doff,0x1250,dt)]:assert decompress(mm[off:off+word(mm,lenoff)],len(rawbytes))==rawbytes
 assert mm[poff:poff+len(high)]==high
 print('PASS checksums, exact reload, four patched native words, preserved stock data, other records unchanged',flush=True)
 dest=Path(sys.argv[2]);dest.write_bytes(out)
 print('candidate',len(out),sha(out),flush=True)
if __name__=='__main__':build()
