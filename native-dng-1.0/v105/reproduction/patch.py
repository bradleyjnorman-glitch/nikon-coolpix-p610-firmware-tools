from pathlib import Path
import json,hashlib,struct
from keystone import Ks,KS_ARCH_ARM,KS_MODE_ARM
P=Path(__file__).resolve().parent;V=P.parent/'v104'
assert hashlib.sha256((V/'P610_NativeDNG_V10_4_Experimental_NOT_APPROVED.bin').read_bytes()).hexdigest()=='002bded316a4cc70ee114070b1affea88d1be6dcf1d740a83901650f7af3b518'
text=bytearray((V/'text.bin').read_bytes());hi=bytearray((V/'prog.bin').read_bytes())
H=0x8165e800;T=0x2800;ks=Ks(KS_ARCH_ARM,KS_MODE_ARM)
def asm(s,a):return bytes(ks.asm(s,a)[0])
journal=[]
def put(buf,base,a,old,new):
 i=a-base;assert len(old)==len(new) and buf[i:i+len(old)]==old
 buf[i:i+len(new)]=new;journal.append([hex(a),old.hex(),new.hex()])
def w(x):return struct.pack('<I',x)
# Return only 8 KiB of already reserved 16 KiB gap. Keep C heap and high code at fixed positions.
oldbase=0x81662440;newbase=oldbase-0x2000;olds=0xd7600;news=olds+0x2000
assert oldbase+olds==newbase+news==0x81739a40
assert newbase-(H+len(hi))==0x1240
put(text,T,0x2c80,w(olds),w(news));put(text,T,0x2c84,w(oldbase),w(newbase))
# Snapshot exact geometry constants; patch literal addresses, never search/replace globally.
for old,new in [(5960,news//148),(oldbase,newbase),(0x8171c840,newbase+(news//148)*128)]:
 hits=[H+i for i in range(0x800,len(hi)-3,4) if hi[i:i+4]==w(old)]
 assert len(hits)==1,(old,hits)
 put(hi,H,hits[0],w(old),w(new))
# Guard 128 KiB selection when snapshot shows at least 4 KiB free in addition
# to allocator page-rounded request. Native nonblocking allocator still arbitrates.
# Unknown snapshot --> retain conservative 64 KiB attempt. Not an atomic reserve.
a=0x8165f1cc
assert not any(hi[a-H:])
src='''ldr r0,[r10,#80]
cmn r0,#1
beq small
ldr ip,=0x21080
cmp r0,ip
bhs big
small:
mov r5,#0x10000
b 0x8165ee0c
big:
mov r5,#0x20000
b 0x8165ee0c
'''
new=asm(src,a);assert a-H+len(new)<=len(hi)
put(hi,H,a,bytes(len(new)),new)
put(hi,H,0x8165ee08,asm('mov r5,#0x20000',0x8165ee08),asm(f'b {a:#x}',0x8165ee08))
# distinguish this diagnostic firmware while keeping same 24-byte footer ABI
put(hi,H,0x8165ef84,b'P104',b'P105')
(P/'patches.json').write_text(json.dumps(journal,indent=2));(P/'guard.S').write_text(src)
(P/'prototype_text.bin').write_bytes(text);(P/'prototype_prog.bin').write_bytes(hi)
print('pool1',hex(newbase),hex(news),'pages',news//148,'desc',hex(newbase+(news//148)*128),'usable delta',((news//148)-(olds//148))*128,'guard bytes',len(new))
