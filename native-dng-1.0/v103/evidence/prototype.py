"""In-memory V10.2 preallocation/abort prototype; no firmware container."""
from pathlib import Path
from keystone import Ks, KS_ARCH_ARM, KS_MODE_ARM
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
import json,struct
P=Path(__file__).resolve().parent; root=P.parents[1];v=root/'v102'
ro=bytearray((v/'rodata.bin').read_bytes());prog=bytearray((v/'prog.bin').read_bytes())
ks=Ks(KS_ARCH_ARM,KS_MODE_ARM);md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
HIGH=0x8165ef90;LOW=0xcc3fc0;CLOSE=LOW+8
src='''
mov r9,#1
push {r1,lr}
mov r1,#0
str r1,[sp]
mov r0,r8
ldr r2,=24068944
mov r3,r1
ldr ip,=0x1c94cc
blx ip
cmp r0,#1
bne done
mov r0,r8
mov r1,#0
mov r2,r1
mov r3,r1
ldr ip,=0x1c94cc
blx ip
cmp r0,#1
done:
pop {r1,lr}
ldrne pc,=0xcc3c00
ldr r0,[r10,#44]
bx lr
'''
def asm(s,a):return bytes(ks.asm(s,a)[0])
new=asm(src,HIGH);assert len(new)<=0x70,len(new)
assert not any(prog[HIGH-0x8165e800:]);journal=[]
def replace(b,base,a,code,expect):
 i=a-base;old=bytes(b[i:i+len(code)]);assert old==expect,(hex(a),old.hex(),expect.hex())
 b[i:i+len(code)]=code;journal.append([hex(a),old.hex(),code.hex()])
replace(prog,0x8165e800,HIGH,new,bytes(len(new)))
replace(ro,0x6bf800,0xcc3b70,asm(f'bl {LOW:#x}',0xcc3b70),asm('ldr r0,[r10,#44]',0xcc3b70))
replace(ro,0x6bf800,0xcc3c20,asm(f'bl {CLOSE:#x}',0xcc3c20),asm('bl 0x1c8ef8',0xcc3c20))
newlow=asm('ldr pc,[pc,#-4]',LOW)+struct.pack('<I',HIGH)+asm('cmp r9,#0\nbeq 0x1c8ef8\nb 0x1cb464',CLOSE)
old=(v/'rodata.bin').read_bytes()[LOW-0x6bf800:LOW-0x6bf800+len(newlow)]
assert old.hex()=='64c824e0ffc8cce36444a0e12c4424e065c825e0',old.hex()
replace(ro,0x6bf800,LOW,newlow,old)
# Scan existing sections for direct ARM branches or literal pointers into orphaned range.
# Ignore obsolete original tail itself; also check exact aligned address literals.
for fn,base in [('text.bin',0x2800),('rodata.bin',0x6bf800),('prog.bin',0x8165e800),('data.bin',0x80cc4000)]:
 b=(v/fn).read_bytes()
 for off in range(0,len(b)-3,4):
  a=base+off
  if LOW<=a<0xcc4000:continue
  w=struct.unpack_from('<I',b,off)[0]
  # Branch encodings (including conditional ARM branches)
  if (w&0x0e000000)==0x0a000000 and w>>28!=15:
   disp=w&0xffffff;disp-=0x1000000 if disp&0x800000 else 0;t=(a+8+disp*4)&0xffffffff
   if LOW<=t<LOW+len(newlow):raise AssertionError((fn,hex(a),hex(t)))
  if LOW<=w<LOW+len(newlow):raise AssertionError((fn,hex(a),hex(w)))
(P/'prototype_prog.bin').write_bytes(prog);(P/'prototype_rodata.bin').write_bytes(ro);(P/'patches.json').write_text(json.dumps(journal,indent=2));(P/'prealloc.S').write_text(src)
print('PASS exact anchors, orphan tail scan, same section layout. High helper',len(new),'bytes; low veneer/selector',len(newlow),'bytes')
for i in md.disasm(new,HIGH): print(f'{i.address:x}',i.mnemonic,i.op_str)
