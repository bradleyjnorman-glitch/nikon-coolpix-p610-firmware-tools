"""Size proof for V9 high section with literal veneers, against actual 3-sector limit.
Core relocation and full capture regression are deliberately left to Stage 4.
"""
from pathlib import Path
import re,sys,struct
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'v8test'))
from layout import layout,asm
import profile as p
from unicorn import *
from unicorn.arm_const import *
_,loc,_,_=layout()
base=0x8165e800
# Four high ARM helpers. Replace each out-of-range branch with a local A32
# PC-relative literal trampoline; preserve flags and every general register.
# ARMv5 LDR pc interworks on odd address, verified below.
pieces=(root/'v9stage1/stage1.S').read_text().split('/* SPLIT */')
addr=base;out=bytearray();entries=[]
for idx,s in enumerate(pieces):
 s=re.sub(r'/\*.*?\*/','',s,flags=re.S)
 for k,v in {'GATE_ADDR':0xcc3c68,'SOURCE_ADDR':loc['SOURCE_HELPER'],'META_ADDR':loc['META_HELPER'],'FILL_ADDR':loc['FILL_HELPER']}.items():s=s.replace(k,hex(v))
 if idx==3:s=s.replace('blx '+hex(loc['FILL_HELPER']),'blx '+hex(loc['FILL_HELPER'])+'\n    mov r0,r4\n    ldr r1,[r10,#16]\n    bl profile_entry')
 v={}
 def repl(m):
  op,t=m.group(1,2);n=int(t,16)|(op=='blx')
  label=v.setdefault(n,'veneer_'+str(len(v)))
  return ('bl' if op=='blx' else op)+' '+label
 s=re.sub(r'\b(b(?:l[x]?|ne)?)\s+(0x[0-9a-fA-F]+)',repl,s)
 # high profile directly follows helpers (same section). For preliminary size,
 # refer to local dummy label at end; patch final branch to real appended entry.
 s+='\n.align 2\n'
 for target,label in v.items():s+=f'{label}:\n ldr pc,[pc,#-4]\n .word {target:#x}\n'
 if idx==3:s+='profile_entry:\n'
 entries.append(addr);code=asm(s,addr);out+=code;addr+=len(code)
 # Final profile_entry points to exactly next appended instruction.
out+=asm(p.SOURCE,addr)+p.table
assert len(out)<=0x600,(len(out),0x600)
print('PASS high helper assembly + profile at planned addresses:',len(out),'of',0x600,'spare',0x600-len(out))
print('Helper placements',[hex(x) for x in entries],'profile',hex(addr))
# Verify literal veneers including ARM->Thumb->ARM return and preserved r12.
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_926);u.mem_map(0,0x2000);u.mem_map(0x8165e000,0x2000)
for thumb in (False,True):
 a=0x8165e800;u.mem_write(a,asm('ldr pc,[pc,#-4]',a)+struct.pack('<I',0x1000|thumb));u.mem_write(0x1000,asm('bx lr',0x1000,thumb))
 u.reg_write(UC_ARM_REG_CPSR,0xa000001f);u.reg_write(UC_ARM_REG_LR,0x100);u.reg_write(UC_ARM_REG_R12,0x12345678)
 u.emu_start(a,0x100,count=10)
 assert u.reg_read(UC_ARM_REG_PC)==0x100 and u.reg_read(UC_ARM_REG_R12)==0x12345678 and u.reg_read(UC_ARM_REG_CPSR)&0xf0000000==0xa0000000
print('PASS A32 absolute veneer ARM and Thumb targets, no register/flag clobber')
