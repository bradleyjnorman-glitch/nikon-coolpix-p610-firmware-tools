"""Execute actual unmodified IPL section walk against final main payload.
NAND and hardware LZSS peripheral modeled; compare exact delivered bytes.
Then execute native main BSS clearer and heap checks. No physical I/O.
"""
from pathlib import Path
import struct,sys
from unicorn import *
from unicorn.arm_const import *
root=Path(__file__).resolve().parents[1];here=Path(__file__).parent
sys.path.insert(0,str(root/'v8test'))
from P610_NativeDNG_Build import decompress
m=(here/'main_payload.bin').read_bytes();ipl=(root/'v9stage2/ipl.bin').read_bytes()
def word(b,a):return struct.unpack_from('<I',b,a)[0]
def wr(u,a,v):u.mem_write(a,struct.pack('<I',v))
def cpu():
 u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_926);return u
u=cpu();u.mem_map(0,0x20000);u.mem_write(0,ipl);u.mem_map(0x40000000,0x1000000);u.mem_write(0x40000000,m[:0x2800]);u.mem_map(0x4165e000,0x2000);u.mem_map(0x43000000,0x500000);u.mem_map(0x81000000,0x2000);u.mem_map(0x86021000,0x2000);u.mem_map(0x30140000,0x1000)
wr(u,0x86021100,0x81000100);wr(u,0x30140280,0x4000)
u.reg_write(UC_ARM_REG_FP,0x81000200);u.reg_write(UC_ARM_REG_SL,0x400011fc);u.reg_write(UC_ARM_REG_R4,0x400011fc);u.reg_write(UC_ARM_REG_SP,0x81001000)
transfers=[];decoded=[];done=False
def desc(uc):
 p=uc.reg_read(UC_ARM_REG_R4)-0x40000000
 nxt,n,a,size,flag,link=struct.unpack_from('<6I',m,p);name=m[n:n+30].split(b'\0')[0].decode()
 dest=word(m,link+8) if link else 0;ln=word(m,link+12) if link else 0
 return name,a,size,flag,dest,ln
def cstr(a):return bytes(u.mem_read(a,32)).split(b'\0')[0]
def hook(uc,a,n,_):
 global done
 if a==0xe58c:
  x,y=[uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1)]
  uc.reg_write(UC_ARM_REG_R0,int(cstr(x)!=cstr(y)));uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
 elif a==0xc280:
  args=tuple(uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3));name,src,size,flag,dest,ln=desc(uc)
  dev,sector,count,to=args;off=0x2800+sector*512;assert dev==0 and count>0 and off+count*512<=len(m)
  assert src-0x10000000<=off<=src-0x10000000+512*4,(name,args,hex(src),hex(off))
  if to!=0x43000000 and to!=0x43000800:assert to==(dest-0x40000000 if 0x80000000<=dest<0xc0000000 else dest+0x40000000),(name,args,hex(dest))
  uc.mem_write(to,m[off:off+count*512]);transfers.append((name,sector,count,hex(to)))
  uc.reg_write(UC_ARM_REG_R0,0);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
 elif a==0x6204:
  name,src,size,flag,dest,ln=desc(uc)
  args=tuple(uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3))
  assert args[1:]==(0x43000000,(dest+0x40000000)&0xffffffff,ln),(name,args,hex(dest),ln)
  data=decompress(m[src-0x10000000:src-0x10000000+size],ln)
  target=dest+0x40000000 if dest<0x40000000 else dest-0x40000000
  uc.mem_write(target,data);decoded.append((name,hex(target),ln))
  uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
 elif a==0x6490 and uc.reg_read(UC_ARM_REG_R0)==0:
  assert desc(uc)[0]=='.codelimit';done=True;uc.emu_stop()
u.hook_add(UC_HOOK_CODE,hook)
u.hook_add(UC_HOOK_MEM_INVALID,lambda uc,access,a,size,value,user:(print('invalid',hex(a),'pc',hex(uc.reg_read(UC_ARM_REG_PC))),False)[1])
u.emu_start(0x647c,0x6664,count=20000)
assert done
print('IPL native walk transfers',transfers,'hardware decoder model',decoded,flush=True)
for alias,name in [(0x40002800,'text'),(0x406bf800,'rodata'),(0x40cc4000,'data'),(0x4165e800,'prog')]:
 b=(here/(name+'.bin')).read_bytes();assert u.mem_read(alias,len(b))==b;print('PASS final section via IPL',name,hex(alias),len(b),flush=True)
# Explicitly verify stock high address uncompressed alias convention using
# existing actual unchanged language and SBM payloads.
for source,alias,size in [(0x740000,0x40d77000,0x1410c),(0x754800,0x40d8b800,0x404)]:assert u.mem_read(alias,size)==m[source:source+size]
print('PASS stock .lang0/.sbmdata byte exact high-address alias convention')
# Main startup clears precisely BSS range, not heap. Actual native clear loop.
text=(here/'text.bin').read_bytes();u=cpu();u.mem_map(0,0x6c0000);u.mem_write(0x2800,text)
lo=word(text,0x290c-0x2800);end=word(text,0x2910-0x2800);assert (lo,end)==(0x81400000,0x8156242d)
u.mem_map(lo,0x280000);u.mem_map(0x81000000,0x2000)
u.mem_write(lo,b'\xa5'*(end-lo));u.mem_write(end,b'\x7c'*19)
prog=(here/'prog.bin').read_bytes();u.mem_write(0x8165e800,prog)
u.reg_write(UC_ARM_REG_R0,lo);u.reg_write(UC_ARM_REG_R1,end);u.reg_write(UC_ARM_REG_SP,0x81002000);u.reg_write(UC_ARM_REG_LR,0x100)
u.emu_start(0x2860,0x100,count=1000000)
assert u.mem_read(lo,end-lo)==bytes(end-lo) and u.mem_read(end,19)==b'\x7c'*19 and u.mem_read(0x8165e800,len(prog))==prog
print('PASS exact native BSS clear, candidate high code untouched')
# Verify exact bound in candidate text and actual allocator slices.
old=0x81562440;new=0x8165e440;ptr=0x81000000
assert word(text,0x6bc5c8-0x2800)==new and word(text,0x2c84-0x2800)==0x81662440
u.emu_start(0x6bc56c,0x6bc578,count=10);assert u.reg_read(UC_ARM_REG_R0)==new-old
for base,delta,valid in [(old,4,True),(new-4,4,True),(new,1,False),(old,-1,False),(new,-4,True),(new-4,5,False)]:
 u.reg_write(UC_ARM_REG_CPSR,0x1f);u.reg_write(UC_ARM_REG_R0,base);u.reg_write(UC_ARM_REG_R1,ptr);u.reg_write(UC_ARM_REG_R4,delta&0xffffffff);wr(u,ptr,base)
 u.emu_start(0x6bc594,0x6bc5bc,count=15)
 assert (word(u.mem_read(ptr,4),0),u.reg_read(UC_ARM_REG_R4))==((base+delta,base) if valid else (base,0xffffffff))
print('PASS exact candidate heap boundary, six cases and unchanged RTOS base')
