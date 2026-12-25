from pathlib import Path
import json,struct,hashlib
from keystone import Ks,KS_ARCH_ARM,KS_MODE_ARM
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
P=Path(__file__).resolve().parent;V=P.parent/'v103'
assert hashlib.sha256((V/'P610_NativeDNG_V10_3_Experimental_NOT_APPROVED.bin').read_bytes()).hexdigest()=='4e73425e549486f4d61ebb7f5b874cf67609020422c1d7f07d28c59ee847d2c5'
H=0x8165e800;hi=bytearray((V/'prog.bin').read_bytes())+bytes(512)
ks=Ks(KS_ARCH_ARM,KS_MODE_ARM);patches=[]
def asm(s,a):return bytes(ks.asm(s,a)[0])
def put(a,b):
 i=a-H;assert 0<=i<=len(hi)-len(b)
 old=bytes(hi[i:i+len(b)]);hi[i:i+len(b)]=b;patches.append([hex(a),old.hex(),b.hex()])
# Compact 8-word main path + original 4-word tail via branch after restoring stack.
# Always at least 16 bytes and divisible by 16; old tail handles 16 exactly.
src=(P/'repack8.S').read_text().split('tail:')[0]+'''tail:
adds r2,r2,#32
popeq {r4-r10,pc}
pop {r4-r10,lr}
b 0x8165ee84
'''
a=0x8165f000;new=asm(src,a);put(a,new);(P/'repack_compact.S').write_text(src)
repack=a;a+=len(new)
# Snapshot protected by same IRQ/FIQ mask as native allocator. Bound critical
# section to 512 extents, exact known stock pool1 descriptor geometry.
# On invalid/incomplete scan store all-ones sentinel, never derive an allocation from it.
snap=f'''
push {{r4-r9,lr}}
mrs r9,cpsr
orr r0,r9,#0xc0
msr cpsr_c,r0
ldr r0,=0x81402900
ldr r1,[r0,#0x10]
ldr r2,=5960
cmp r1,r2
bne fail
ldr r3,[r0,#8]
ldr r4,=0x81662440
cmp r3,r4
bne fail
ldr r3,[r0,#12]
ldr r4,=0x8171c840
cmp r3,r4
bne fail
ldr r0,[r0,#0x14]
cmp r0,r1
bhi fail
sub r1,r1,r0
add r0,r0,r0,lsl #2
add r3,r3,r0,lsl #2
mov r4,#0
mov r5,#0
mov r6,#512
loop:
cmp r1,#0
beq success
subs r6,r6,#1
bmi fail
ldrh r0,[r3,#8]
cmp r0,#2
moveq r2,#1
beq advance
cmp r0,#1
cmpne r0,#3
bne fail
ldr r2,[r3,#16]
cmp r2,#0
beq fail
cmp r2,r1
bhi fail
cmp r0,#1
addeq r4,r4,r2
cmpeq r2,r5
movhi r5,r2
advance:
sub r1,r1,r2
add r2,r2,r2,lsl #2
add r3,r3,r2,lsl #2
b loop
success:
mov r4,r4,lsl #7
mov r5,r5,lsl #7
b done
fail:
mvn r4,#0
mvn r5,#0
done:
msr cpsr_c,r9
str r4,[r10,#80]
str r5,[r10,#84]
pop {{r4-r9,lr}}
push {{r4-r6,lr}}
b 0x8165ee04
'''
# IMPORTANT: movhi must only execute for free descriptors. cmpne condition
# from type3 cannot leak into max update. Explicit branch for type3.
snap=snap.replace('cmp r0,#1\naddeq r4,r4,r2\ncmpeq r2,r5\nmovhi r5,r2','cmp r0,#1\nbne advance\nadd r4,r4,r2\ncmp r2,r5\nmovhi r5,r2')
snapaddr=a;new=asm(snap,a);put(a,new);a+=len(new);(P/'snapshot.S').write_text(snap)
# Footer continuation: r1 still stage, r0 no longer needed (magic already stored).
footer=a
new=asm('ldr r0,[r10,#80]\nstr r0,[r1,#16]\nldr r0,[r10,#84]\nstr r0,[r1,#20]\nmov r0,r8\nb 0x8165ef68',a);put(a,new);a+=len(new)
assert a<=H+0xa00,(hex(a),a-(H+0x800))
assert hi[0x600:0x604]==asm('push {r4-r6,lr}',0x8165ee00)
put(0x8165ee00,asm(f'b {snapaddr:#x}',0x8165ee00))
assert hi[0x6f0:0x6f4]==asm('bl 0x8165ee84',0x8165eef0)
put(0x8165eef0,asm(f'bl {repack:#x}',0x8165eef0))
put(0x8165ef64,asm(f'b {footer:#x}',0x8165ef64))
put(0x8165ef68,asm('mov r2,#24',0x8165ef68))
assert hi[0x784:0x788]==b'P101';put(0x8165ef84,b'P104')
(P/'prototype_prog.bin').write_bytes(hi);(P/'patches.json').write_text(json.dumps(patches,indent=2))
(P/'locations.json').write_text(json.dumps(dict(repack=repack,snapshot=snapaddr,footer=footer,end=a)))
print('new code size',a-(H+0x800),'of 512; repack',hex(repack),'snapshot',hex(snapaddr),'footer',hex(footer))
