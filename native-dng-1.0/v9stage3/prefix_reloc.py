"""Offline stock data extension with exact V8 header template, preserving
stock token sequence. Frees 368 bytes of proven low .text RAM; no flash file.
"""
from pathlib import Path
import struct,sys
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'v8test'))
from container_codec import decode,parse
from P610_NativeDNG_Build import parse_tokens,decompress
from layout import layout
m=parse(decode((root/'stock/stock-recovery/firmware-v1.3.bin').read_bytes()))[0][0]['payload']
src=m[0x6f2000:0x6f2000+0x4d86e]
old=(root/'v9research/stock_data.bin').read_bytes();assert len(old)==0xb1c6c
_,loc,_,_=layout();h=(root/'v9stage3/DNG_header_prefix.bin').read_bytes();p=bytearray()
for i in range(0,len(h),8):
 q=h[i:i+8];p.append(sum((x!=0)<<j for j,x in enumerate(q)));p.extend(x for x in q if x)
prefix=bytes(p).ljust(368,b'\0')
assert len(prefix)==368
# Start with exact stock stream's token groups (only final flags group reassembled).
tokens=[];pos=0
for lit,raw,dat in parse_tokens(src,len(old)):
 tokens.append((lit,raw));assert dat==old[pos:pos+len(dat)];pos+=len(dat)
# Sliding history uses absolute output offsets. Match only complete nonoverlap
# sequences, limiting search to exactly 4 KiB dictionary. Max token length 18.
target=old+prefix
i=len(old)
while i<len(target):
 for n in range(min(18,len(target)-i),2,-1):
  j=target.rfind(target[i:i+n],max(0,i-4096),i)
  if j>=0:
   off=(0xfee+j)&4095
   tokens.append((False,bytes([off&255,((off>>8)<<4)|(n-3)])));i+=n;break
 else:tokens.append((True,target[i:i+1]));i+=1
out=bytearray()
for i in range(0,len(tokens),8):
 group=tokens[i:i+8];out.append(sum(lit<<k for k,(lit,_) in enumerate(group)));out.extend(b''.join(raw for _,raw in group))
out+=b'\xff'
assert decompress(out,len(target))==target
assert 0x6f2000+len(out)<=0x73fa00,(len(out),hex(0x6f2000+len(out)))
print('PASS exact stock data + prefix',len(old),'+',len(prefix),'packed',len(src),'->',len(out),'packed margin before .ROM.prog',0x73fa00-0x6f2000-len(out),'unpacked margin',0x80d76000-(0x80cc4000+len(target)))
# Verify the exact existing native Thumb decoder with its only pointer literal
# replaced by .data tail; decoder output exact original 648 + zero fill.
from unicorn import *
from unicorn.arm_const import *
from layout import asm
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_926);u.mem_map(0,0x1000);u.mem_map(0x6bf000,0x1000);u.mem_map(0x80d75000,0x1000);u.mem_map(0x81000000,0x2000);u.mem_map(0x63a000,0x1000)
a=loc['HEADER_HELPER'];s=(root/'v8test/P610_DNG_Extra.S').read_text().split('/* SPLIT */')[0].replace('0x6bf540','0x80d75c6c')
b=asm(s,a,True);assert len(b)==60
u.mem_write(a,b);u.mem_write(0x80d75c6c,prefix);u.mem_write(0x81000000,b'\xff'*1024)
def hook(uc,adr,n,ud):
 if adr==0x63aa84:
  x=uc.reg_read(UC_ARM_REG_R0);n=uc.reg_read(UC_ARM_REG_R1);assert (x,n)==(0x81000000+648,94)
  uc.mem_write(x,bytes(n));uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR)|1)
u.hook_add(UC_HOOK_CODE,hook)
u.reg_write(UC_ARM_REG_R0,0x81000000);u.reg_write(UC_ARM_REG_SP,0x81002000);u.reg_write(UC_ARM_REG_LR,0x100)
u.emu_start(a|1,0x100,count=10000)
assert u.mem_read(0x81000000,742)==(root/'v9stage3/DNG_header_prefix.bin').read_bytes()+bytes(94)
print('PASS relocated exact V8 Thumb header decoder from initialized .data; 368 bytes freed for low veneers')
