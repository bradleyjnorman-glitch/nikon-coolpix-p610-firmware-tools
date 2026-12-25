"""Execute exact stock and modified ARM fragments, not a physical UI simulation."""
from pathlib import Path
import struct,sys,json
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import *
P=Path('v102');V=Path('v91');M={'table':0x6bf674};BASE=0x2800;RO=0x6bf800;HI=0x8165e800;Q=0x8143abd8;C=0x8151f880;SP=0x90008000;RET=0x90001000
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12]
def make(patched):
 u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.mem_map(0x2000,0xcc2000);u.mem_map(0x80cc4000,0x9a0000);u.mem_map(0x90000000,0x10000)
 def r(n):return (P/f'{n}.bin' if patched else V/f'{n}.bin').read_bytes()
 for a,n in [(BASE,'text'),(RO,'rodata'),(HI,'prog')]:u.mem_write(a,r(n))
 u.mem_write(0x80cc4000,r('data'));main=(P if patched else V).joinpath('main_payload.bin').read_bytes();lang=0x740200 if patched else 0x740000;u.mem_write(0x80d77000,main[lang:lang+0x1410c]);u.mem_write(0x80d8b800,main[0x754800:0x754c04]);return u

def write(u,a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def read(u,a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def call(u,a,args=(),stop=RET,extra=None,stack=()):
 for r in regs:u.reg_write(r,0)
 u.reg_write(UC_ARM_REG_CPSR,0x13);u.reg_write(UC_ARM_REG_SP,SP);u.reg_write(UC_ARM_REG_LR,RET)
 for j,v in enumerate(args):u.reg_write(regs[j],v)
 for j,v in (extra or {}).items():u.reg_write(regs[j],v)
 for j,v in enumerate(stack):write(u,SP+4*j,v)
 u.emu_start(a,stop,count=100000)
 assert u.reg_read(UC_ARM_REG_PC)==stop,hex(u.reg_read(UC_ARM_REG_PC))
 return u.reg_read(UC_ARM_REG_R0)

u=make(True);s=make(False)
# Exact firmware table lookup, not inferred offset only.
a=call(u,0x225b30,[0x114]);assert a==0x75ce54
assert read(u,a+0x1c,1)==3 and read(u,a+0x18)==M['table']
assert read(s,a+0x1c,1)==2
for i,label in enumerate(['Fine+RAW','Fine','Normal']):
 row=M['table']+20*i;ptr=read(u,row);lab=bytes(u.mem_read(ptr,2*len(label)+2)).decode('utf-16-le').rstrip('\0');assert lab==label
 sid=read(u,row+16,2);lp=call(u,0x699d50,[sid]);assert bytes(u.mem_read(lp,2*len(label)+2)).decode('utf-16-le').rstrip('\0')==label
print('PASS native menu lookup 0x114: 3 records and exact English text resolution')
# All three menu selection paths run original ldrb/branch site and patched helper.
for idx,q,t in [(0,3,5),(1,3,2),(2,2,1)]:
 for old in (0x19,0x1a,0x1d):
  write(u,C,old,1);write(u,Q,2);write(u,SP+3,idx,1)
  call(u,0x273eec,stop=0x273f00,extra={4:Q-4});assert read(u,Q)==q and read(u,C,1)==(old&0xf8)|t
  assert call(u,0x6bf784)==idx
print('PASS 9 exact selection transitions: JPEG compression unchanged for Fine+RAW; marker selected/cleared')
# Verify complete stock pack/unpack, matching all stock quality 2/3 image sizes.
# Set known Nikon image size encodings by decoding each captured packed byte.
count=0
for upper in list(range(0x08,0xa8,8))+[0xa8,0xe0,0xe8,0xf0,0xf8]:
 for q,t in [(2,1),(3,2),(3,5)]:
  write(s,C,upper|1,1);write(u,C,upper|t,1)
  raw=upper|t;normal=upper|(q-1)
  call(s,0x30ccac,[normal]);call(u,0x30ccac,[raw])
  assert read(u,Q)==q==read(s,Q),(hex(raw),read(u,Q),read(s,Q))
  assert read(u,Q+4)==read(s,Q+4),(hex(raw),read(u,Q+4),read(s,Q+4))
  x=call(s,0x30cb8c);y=call(u,0x30cb8c)
  assert (x&0xf8)==(y&0xf8) and (y&7)==t,(hex(raw),hex(x),hex(y))
  count+=1
print('PASS',count,'native pack/unpack combinations: ordinary size bits identical; RAW serialized token survives')
# Known inline quality decode used by mode restore.
for token,want in [(0,1),(1,2),(2,3),(3,4),(4,6),(5,3),(6,7),(7,8)]:
 out=call(u,0x36d930,[token|0xb0],stop=0x36d940);assert out==want,(token,out,want)
print('PASS 8 inline native mode quality decode values')
# Check row-specific bitmap callback index bounds and current lookup resource.
write(u,Q,3);write(u,C,0x1d,1);write(u,0x8143abd4+0xac,0,1)
for idx,expected in [(0,0x6f7),(1,0x6f7),(2,0x6f8),(3,0x6f7),(255,0x6f7)]:
 assert call(u,0x2151b8,[0,0,0,1],stack=[idx])==expected
assert call(u,0x2151b8,[0,0,0,0],stack=[0])==0x6f7
assert call(u,0x216eb8,[0])==0x636
print('PASS callbacks never read third word of two-entry icon arrays; RAW displays stock FINE art')
# Execute actual original/modified shared RAW gate; valid model conditions.
for a0,v,n in [(0x8143a1fc,0,4),(0x8143e140,0,1),(0x80d31400,0xb,4),(0x8145fb74,0xb,1),(0x81546558+0x5c4,0,4),(0x81403510,1,4),(0x81403514,1,4)]:write(u,a0,v,n)
for raw in (1,2,5,7):
 write(u,C,0x18|raw,1);call(u,0xcc3c6c);z=bool(u.reg_read(UC_ARM_REG_CPSR)&0x40000000);assert z==(raw==5),(raw,z)
write(u,C,0x1d,1);write(u,0x8143a1fc,1);call(u,0xcc3c6c);assert not u.reg_read(UC_ARM_REG_CPSR)&0x40000000
print('PASS shared RAW capture guard only accepts explicit token; retains existing stock rejection')
print('OFFLINE ONLY; actual UI/hardware unverified.')
# Real native PTP setter fragment, including packer and canonical store.
for q in (2,3,4,6,7):
 for previous in (0x19,0x1a,0x1d):
  write(u,C,previous,1);write(s,C,previous,1)
  for cpu in (u,s):
   write(cpu,Q+4,0x50)
   call(cpu,0x29bc10,stop=0x29bc24,extra={6:q})
  assert read(u,C,1)==read(s,C,1) and read(u,C,1)&7!=5
  assert read(u,Q)==q
print('PASS 15 native PTP setter transitions; exact stock packed byte, clears RAW')
for q in (1,4,5,6,7,8):
 write(u,Q,q);write(u,C,0x1d,1);assert call(u,0x353090)==1
print('PASS unsupported quality never reports RAW index')
# Actual RAM serialization portion of native persistence, then restore and
# actual mode unpack/quality override (external nonvolatile I/O not modeled).
for tok,q in [(1,2),(2,3),(5,3)]:
 write(u,C,0x18|tok,1);write(u,0x81448918,0xa5b6c7d8)
 call(u,0x30af54,stop=0x30af74)
 assert read(u,0x81448918)==0xa5b6c700|0x18|tok
 write(u,C,0xff,1)
 call(u,0x36ec44,stop=0x36ec50,extra={4:0x81448918})
 assert read(u,C,1)==0x18|tok
 for mode in (2,3):
  write(u,0x814441f8+0x32,mode,1);write(u,0x814441f8+0x34,(0x18|tok)*0x10100)
  call(u,0x36d8f4,[0],stop=0x36d948)
  assert read(u,Q)==q and call(u,0x353090)=={1:1,2:0,5:2}[tok]
print('PASS real native save/restore RAM fragments and six mode restore cases')
# Native stock packer encodes no token 5 across defined inputs.
for q in (1,2,3,4,5,6,7,8):
 write(s,Q,q);write(s,Q+4,0x50);assert call(s,0x30cb8c)&7!=5
print('PASS stock defined compression codes never generate RAW token')

for t,q,display,legacy in [(1,2,2,1),(2,3,1,0),(5,3,0,2)]:
 write(u,C,0x18|t,1);write(u,Q,q)
 assert call(u,0x6bf784)==display and call(u,0x353090)==legacy
 assert call(u,0x2151b8,[0,0,0,0],stack=[0])==(0x6f8 if t==1 else 0x6f7)
 assert call(u,0x216eb8,[0])==(0x637 if t==1 else 0x636)
print('PASS 3 logical/display mapping and legacy status art cases')
# Native key 0x114 dispatch lookup and actual indirect draw callbacks.
assert call(u,0x225ca4,[0x114])==0x75a16c
assert read(u,0x75a16c)==0x6bf784
for t,q,display in [(1,2,2),(2,3,1),(5,3,0)]:
 write(u,C,0x18|t,1);write(u,Q,q);write(u,0x90004022,0x114,2)
 call(u,0x237c80,stop=0x237ce8,extra={10:0x90004000})
 assert u.reg_read(UC_ARM_REG_R11)==display
 call(u,0x2377f0,[0],stop=0x237854,extra={4:0x90004000,6:display})
 assert u.reg_read(UC_ARM_REG_R11)==1
print('PASS native indirect key 0x114 dispatch and draw cursor selection, all three rows')
