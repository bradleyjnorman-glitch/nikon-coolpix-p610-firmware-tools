"""V10.1 experimental: exact V10 base; no physical I/O."""
from pathlib import Path
import json,struct,hashlib,sys
sys.path.insert(0,'v8test')
from layout import asm
V=Path('v10');P=Path('v101');T=0x2800;R=0x6bf800;H=0x8165e800
assert hashlib.sha256((V/'P610_NativeDNG_V10_Experimental_NOT_APPROVED.bin').read_bytes()).hexdigest()=='355942b443026ba4191d9d1ceb6a1038f4e0484ead8ff92358d93ecdf8201df6'
text=bytearray((V/'text.bin').read_bytes());ro=bytearray((V/'rodata.bin').read_bytes());hi=bytearray((V/'prog.bin').read_bytes());hi+=bytes(512)
maps=[(T,text),(R,ro),(H,hi)]
patches=[];addrs={};at=H+0x600
def put(a,b,why):
 for base,buf in maps:
  o=a-base
  if 0<=o<=len(buf)-len(b):
   old=bytes(buf[o:o+len(b)]);buf[o:o+len(b)]=b;patches.append((hex(a),old.hex(),b.hex(),why));return
 raise ValueError(hex(a))
def edit(a,s,why):put(a,asm(s,a),why)
def new(name,s):
 global at
 addrs[name]=at;b=asm(s,at);put(at,b,name);at+=len(b);return addrs[name]
# High helpers on same already reserved executable RAM; old high code remains exact.
buffer=new('adaptive_buffer','''
push {r4-r6,lr}
add r4,r10,#40
mov r5,#0x20000
ldr r6,=0x5d58
try_alloc:
mov r0,r4
mov r1,#1
add r2,r5,#32
blx r6
cmp r0,#0
beq allocated
cmn r0,#10
cmpeq r5,#0x20000
moveq r5,#0x10000
beq try_alloc
mov r5,#0x4000
mov r0,#0
str r0,[r4]
allocated:
add r0,r10,#64
ldr ip,=0x17d88
blx ip
mov r0,#0
str r0,[r10,#72]
cmp r5,#0x4000
ldrne r0,[r4]
addne r0,r0,#31
subeq r0,r10,r5
bic r0,r0,#31
mov r1,r5
mov r2,r10
moveq r2,r0
pop {r4-r6,pc}
''')
# Preserve exact, already physically validated four-word repacker.
swapbody=bytes(ro[0xcc3fa8-R:0xcc4000-R])
addrs['swap_body']=at;put(at,swapbody,'exact relocated V4 repack');at+=len(swapbody)
swap=new('timed_swap',f'''
push {{r0-r4,lr}}
add r0,r10,#68
ldr ip,=0x17d88
blx ip
pop {{r0-r3}}
bl {addrs['swap_body']:#x}
add r0,r10,#76
ldr ip,=0x17d88
blx ip
ldr r0,[r10,#76]
ldr r4,[r10,#68]
subs r0,r0,r4
addmi r0,r0,#0x7d000000
ldr r4,[r10,#72]
add r0,r0,r4
str r0,[r10,#72]
pop {{r4,pc}}
''')
footer=new('timing_footer','''
ldr ip,=0xcc3c6c
blx ip
bne close
add r0,r10,#76
ldr ip,=0x17d88
blx ip
ldr r2,[r10,#76]
ldr r0,[r10,#64]
subs r2,r2,r0
addmi r2,r2,#0x7d000000
ldr r1,[r10,#44]
ldr r0,=0x31303150
ldr r3,[r10,#72]
ldr r5,[r10,#48]
stmia r1,{r0,r2,r3,r5}
mov r0,r8
mov r2,#16
mov r3,#0
ldr ip,=0x1c9180
blx ip
close:
ldr pc,=0xcc3c00
''')
# Low slot: existing 64-byte Thumb helper is wholly replaced by veneers and
# menu-specific mappings. All callsites to it are controlled by the custom core.
assert at<=H+0x800,(hex(at),hex(H+0x800))
edit(0x6bf770,f'ldr pc,[pc,#-4]\n.word {buffer:#x}','adaptive buffer veneer')
edit(0x6bf778,f'bne 0xcc3ba0\nldr pc,[pc,#-4]\n.word {footer:#x}','only successful final chunk reaches footer')
edit(0x6bf784,'push {r4,lr}\nbl 0x353090\nadd r0,r0,#1\ncmp r0,#3\nmoveq r0,#0\npop {r4,pc}','menu cursor mapping; global getter unchanged')
edit(0x6bf79c,'cmp r6,#2\nmoveq r6,#1\nmovne r6,#0\nldr r0,[r7,r6,lsl #2]\nb 0x215214','row-specific bitmap mapping')
edit(0xcc3b60,'bl 0x6bf770','call adaptive ARM buffer veneer')
edit(0xcc3bfc,'b 0x6bf778','final iteration conditional veneer')
edit(0xcc3fa8,f'ldr pc,[pc,#-4]\n.word {swap:#x}','timed swap veneer')
# Menu reorder: keep encoder token, global quality getter, all non-menu
# consumers, PTP and NV serialization unchanged. Map only known cursor paths.
edit(0x6bf568,'moveq r2,#2\nmovlo r2,#3','display index2 Normal; 0/1 Fine')
edit(0x6bf584,'cmp r0,#0','display index0 selects RAW')
# check actual selector addresses for cmp anchored below (journal)
# Rotate content; preserve actual coordinates of row slots.
rows=[list(struct.unpack_from('<5I',text,0x6bf674-T+20*i)) for i in range(3)]
for i,j in enumerate([2,0,1]):
 x=rows[j].copy();x[2:4]=rows[i][2:4]
 put(0x6bf674+20*i,struct.pack('<5I',*x),'menu row content, coordinate preserved')
# Old bitmap callback still uses logical getter for active state, new row index only when r5 == 1.
edit(0x6bf62c,'''cmp r5,#1
movlo r6,r4
movhi r0,#0
bhi 0x215214
beq 0x6bf79c
cmp r6,#1
movhi r6,#0
b 0x6bf7a8''','preserve bitmap current state; remap row index')
for a in (0x35f1b8,0x353388,0x353454,0x3534a0,0x35a914,0x36999c,0x369d30,0x369f40,0x36a1d4):
 assert bytes(text[a-T:a-T+4])==asm('bl 0x353090',a),hex(a)
 edit(a,'bl 0x6bf784','menu cursor logical-to-display conversion')
assert struct.unpack_from('<II',ro,0x75a16c-R)==(0x353090,0x114)
put(0x75a16c,struct.pack('<I',0x6bf784),'native key 0x114 indirect menu cursor callback')
print('high bytes added',at-(H+0x600),'capacity 512',addrs)
for n,b in [('text',text),('rodata',ro),('prog',hi)]: (P/f'prototype_{n}.bin').write_bytes(b)
(P/'patches.json').write_text(json.dumps({'locations':addrs,'patches':patches},indent=2))
