"""Full 43-position lookup and optional DNG WarpRectilinear writer prototype.
Measured/interpolated profile is deliberately absent beyond 105 mm eq.
No flash binary. The Q13 conversion is executed on emulated ARM926.
"""
from pathlib import Path
import struct,sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from unicorn import *
from unicorn.arm_const import *
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'v8test'))
from layout import asm
import json
P=json.loads((root/'v9stage3/profile_full.json').read_text())
F=P['focal_tenths']
Q=dict(zip(F,map(tuple,P['q13'])))
def coefficients(f):return Q.get(f,(0,0,0))
table=b''.join(struct.pack('<Hhhh',f,*coefficients(f)) for f in F)
SOURCE="""
    push {r4-r8,lr}
    mov r4,r0
    add r8,r4,#256
    mov r0,#4
    strh r0,[r8,#46]
    mov r0,#0
    strh r0,[r8,#50]
    ldrh r0,[r4,#186]
    cmp r0,#476
    bne finish
    adr r2,table
    mov r3,#43
find:
    ldrh r0,[r2]
    cmp r0,r1
    beq found
    add r2,r2,#8
    subs r3,r3,#1
    bne find
    b finish
found:
    ldrh r0,[r2,#2]
    cmp r0,#0
    beq finish
    mov r0,#88
    strh r0,[r8,#46]
    mov r0,#560
    strh r0,[r8,#50]
    add r5,r2,#2
    add r6,r4,#584
    mov r7,#3
loop:
    ldrsh r0,[r5],#2
    cmp r0,#0
    moveq r2,#0
    beq store
    and r2,r0,#0x80000000
    rsbmi r0,r0,#0
    clz r1,r0
    rsb r1,r1,#31
    rsb r3,r1,#20
    mov r0,r0,lsl r3
    bic r0,r0,#0x100000
    add r1,r1,#1008
    add r1,r1,#2
    orr r2,r2,r1,lsl #20
    orr r2,r2,r0
store:
    mov r0,r2,lsr #24
    strb r0,[r6]
    mov r0,r2,lsr #16
    strb r0,[r6,#1]
    mov r0,r2,lsr #8
    strb r0,[r6,#2]
    strb r2,[r6,#3]
    mov r0,#0
    str r0,[r6,#4]
    add r6,r6,#8
    subs r7,r7,#1
    bne loop
finish:
    pop {r4-r8,pc}
table:
"""
base=0x8165e800;code=asm(SOURCE,base)+table
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_926)
u.mem_map(0x8165e000,0x2000);u.mem_write(base,code);u.mem_map(0x81000000,0x2000);u.mem_map(0,0x1000)
header=(root/'v8test/DNG_header_prefix.bin').read_bytes()
assert len(header)==648
ptr=0x81000000;sp=0x81002000
for focal in F+[0,44,2590,0xffffffff]:
 for valid in (True,False):
  h=bytearray(header+bytes(376));struct.pack_into('<H',h,186,476 if valid else 0)
  # Simulate existing wide fill before new writer. Never leak wide opcode on other positions.
  struct.pack_into('<II',h,302,88,560)
  u.mem_write(ptr,bytes(h));u.reg_write(UC_ARM_REG_R0,ptr);u.reg_write(UC_ARM_REG_R1,focal);u.reg_write(UC_ARM_REG_CPSR,0x1f);u.reg_write(UC_ARM_REG_SP,sp);u.reg_write(UC_ARM_REG_LR,0x100)
  u.emu_start(base,0x100,count=2000)
  out=bytes(u.mem_read(ptr,1024));q=coefficients(focal) if focal in F and valid else (0,0,0)
  assert struct.unpack_from('<II',out,302)==((88,560) if q[0] else (4,0))
  if q[0]:assert struct.unpack_from('>3d',out,584)==tuple(x/8192 for x in q),(focal,q,struct.unpack_from('>3d',out,584))
  assert out[:302]==h[:302] and out[310:584]==h[310:584] and out[608:]==h[608:]
  assert u.reg_read(UC_ARM_REG_SP)==sp and u.reg_read(UC_ARM_REG_PC)==0x100
print('PASS 94 actual ARM926 executions (43 zoom positions + 4 invalid inputs, valid and invalid EXIF)')
print('Profile code/table bytes',len(code),'=',len(code)-len(table),'+',len(table),'enabled',sum(bool(coefficients(x)[0]) for x in F),'unmeasured/no opcode',sum(not coefficients(x)[0] for x in F))
