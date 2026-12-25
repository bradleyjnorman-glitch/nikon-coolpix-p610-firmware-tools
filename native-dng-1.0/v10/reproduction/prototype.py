"""V10 menu patch model of native menu setting and persistence.
Status art intentionally reuses FINE resource.
"""
from pathlib import Path
import sys,struct,hashlib,json
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
sys.path.insert(0,str(Path('v8test').resolve()))
from layout import asm
ROOT=Path('v91');HERE=Path('v10');TEXT=0x2800;RO=0x6bf800;HI=0x8165e800;FREE=0x6bf560;LIMIT=0x6bf6b0;LABEL=HI+1508;ID=0x7f00;C=0x8151f880
text=bytearray((ROOT/'text.bin').read_bytes());ro=bytearray((ROOT/'rodata.bin').read_bytes());hi=bytearray((ROOT/'prog.bin').read_bytes());maps=[(TEXT,text),(RO,ro),(HI,hi)]
assert not any(text[FREE-TEXT:LIMIT-TEXT]) and not any(hi[1508:])
assert hashlib.sha256((ROOT/'P610_NativeDNG_V9_1_Experimental_NOT_APPROVED.bin').read_bytes()).hexdigest()=='b71aba374bec3343761ca1fe75e0c36682a9cddef251e8ab79d34721a51b1034'
where=FREE;loc={};patches=[]
def put(a,b,why):
 for start,buf in maps:
  if start<=a and a+len(b)<=start+len(buf):
   o=a-start;old=bytes(buf[o:o+len(b)]);buf[o:o+len(b)]=b;patches.append((hex(a),old.hex(),b.hex(),why));return
 raise ValueError(hex(a))
def add(name,s):
 global where
 loc[name]=where;b=asm(s,where);put(where,b,name);where+=len(b);return loc[name]
def edit(a,s,why):put(a,asm(s,a),why)
# Preserve live stock compression 2/3. Packed quality 5 is not emitted by stock
# packer for any known quality 1..7 (stock quality 6 encodes 4).
add('select',f'''cmp r0,#2
bhi 0x273f00
and r2,r0,#1
rsb r2,r2,#3
str r2,[r4,#4]
ldr r1,={C:#x}
ldrb r3,[r1]
bic r3,r3,#7
sub r2,r2,#1
cmp r0,#2
moveq r2,#5
orr r2,r3,r2
strb r2,[r1]
b 0x273f00''')
add('pack',f'''cmp r0,#6
subne r4,r0,#1
moveq r4,#4
cmp r0,#3
ldreq r3,={C:#x}
ldrbeq r3,[r3]
andeq r3,r3,#7
cmpeq r3,#5
moveq r4,#5
b 0x30cba4''')
add('unpack', '''and r1,r0,#7
cmp r1,#5
moveq r1,#2
b 0x30ccc8''')
add('unpack_inline','''and r0,r0,#7
cmp r0,#5
moveq r0,#2
b 0x36d934''')
add('get',f'''ldr r0,={C:#x}
ldrb r0,[r0]
and r0,r0,#7
cmp r0,#5
moveq r0,#2
movne r0,#0
bx lr''')
add('gate',f'''ldr r0,={C:#x}
ldrb r0,[r0]
and r0,r0,#7
cmp r0,#5
bxne lr
ldr r0,=0x8143a1fc
b 0xcc3c70''')
# Bound resource callback accesses to stock two-entry arrays. Reuse FINE art for
# RAW row; actual menu text is custom. Keep r5/r6 and stack restoration stock.
add('resource', '''cmp r5,#1
movlo r6,r4
movhi r0,#0
bhi 0x215214
cmp r6,#1
movhi r6,#0
ldr r0,[r7,r6,lsl #2]
b 0x215214''')
add('overlay','''cmp r0,#1
movhi r0,#0
mov r1,r0
b 0x216ed4''')
add('label',f'''cmp r0,#{ID:#x}
ldreq r0,={LABEL:#x}
bxeq lr
push {{r4,lr}}
b 0x699d54''')
# table and label in already-reserved extension regions
row=ro[0x7533c0-RO:0x7533e8-RO];assert len(row)==40
loc['table']=where;row+=struct.pack('<5I',LABEL,0x2151b8,0x00bc003c,0x00bc0028,ID);put(where,row,'3 native row records');where+=len(row)
put(LABEL,'Fine+RAW\0'.encode('utf-16-le'),'new string')
print('code/table bytes',where-FREE,'limit',LIMIT-FREE,'remaining',LIMIT-where)
assert where<=LIMIT
for a,k in [(0x273ef0,'select'),(0x30cb98,'pack'),(0x30ccc4,'unpack'),(0x36d930,'unpack_inline'),(0xcc3c6c,'gate'),(0x215204,'resource'),(0x216ed0,'overlay'),(0x699d50,'label')]:
 edit(a,f'b {loc[k]:#x}',k)
# Unsupported stock modes must not falsely display the new RAW row.
edit(0x3530a8,"movne r0,#1","unsupported quality fallback Normal, not RAW")
edit(0x3530ac,f'beq {loc["get"]:#x}','quality Fine -> RAW selector')
# Replace duplicate active menu index conversions with the native getter.
for a,b in [(0x35f1b8,0x35f1d8),(0x353384,0x353434),(0x353450,0x353470),(0x35349c,0x353470),(0x35a914,0x35a8ec)]:
 code=('mov r4,#0x4c\n' if a in (0x353384,0x353450,0x35349c) else '')+'bl 0x353090\nb '+hex(b)
 edit(a,code,'consistent menu index')
# Old inline quality case is now an unconditional branch out at 0x35338c.
# Prove no direct ARM branch or absolute pointer into its dead tail.
island=0x353390
for start,buf in maps:
 for o in range(0,len(buf)-3,4):
  w=struct.unpack_from('<I',buf,o)[0]
  assert not island<=w<island+24,(hex(start+o),hex(w))
  if start==TEXT and (w>>28)!=15 and w&0x0e000000==0x0a000000:
   disp=w&0xffffff
   if disp&0x800000:disp-=0x1000000
   target=start+o+8+disp*4
   assert not island<=target<island+24,(hex(start+o),hex(target))
edit(island,f"""and r1,r0,#7
cmp r1,#5
eoreq r0,r0,#7
ldr r1,={C:#x}
b 0x29bc20""","PTP setter clears RAW token on explicit standard compression selection")
edit(0x29bc1c,f"b {island:#x}","PTP setting detour")
put(0x75ce6c,struct.pack('<I',loc['table']),'relocated row pointer')
put(0x75ce70,bytes([3]),'third selectable row')
for k,v in loc.items():print(k,hex(v))
(HERE/'prototype_text.bin').write_bytes(text);(HERE/'prototype_rodata.bin').write_bytes(ro);(HERE/'prototype_prog.bin').write_bytes(hi)
(HERE/'prototype_patches.json').write_text(json.dumps({'locations':loc,'patches':patches,'status':'experimental V10 candidate patch; physical test unapproved'},indent=2))
