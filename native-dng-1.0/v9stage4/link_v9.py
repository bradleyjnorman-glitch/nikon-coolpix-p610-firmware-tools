"""Exact linked layout for V9. Uses checked V8 sources and Stage 1/3 data.
All branches linked to final addresses, no virtual demonstration addresses.
"""
import re,struct,sys
from pathlib import Path
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
from capstone.arm import ARM_OP_IMM
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'v8test'))
from layout import asm,layout
_,loc,_,_=layout()
md=Cs(CS_ARCH_ARM,CS_MODE_ARM);md.detail=True
HOOK=0xcc3a20;BASE=0x6bf540;SWAP=0xcc3fa8;HIGH=0x8165e800
stubs=[BASE+8*i for i in range(4)]
early_stub,wb_stub,copy_stub,finish_stub=stubs
core=(root/'v8test/P610_NativeDNG_Hook.S').read_text()
for a,b in [('bl 0x144810                    /* displaced 147E60 */',''),('mov r0,r5                      /* displaced 147E64 */',''),('bl 0x147A94                    /* displaced 147E68 */',''),('ldr r0,[r11,#-8]','ldr r0,[r11]'),('blx META_HELPER','bl '+hex(copy_stub)),('blx FILL_HELPER','bl '+hex(finish_stub)),('b 0x147e6c','ldrb r0,[r4,#0x90]\n    b 0x147f90')]:
 assert a in core;core=core.replace(a,b)
core=core.replace('ldr r6,[r10,#36]','ldr r6,[r10,#36]\n    ldr r0,[r11,#52]\n    cmp r0,r6\n    bne give110',1)
# Shift trailing helpers in the low rodata extension by exactly 4 bytes.
for k in ['LOCK_HELPER','SOURCE_HELPER','META_HELPER','PROBE_HELPER','MARKER_ADDR']:loc[k]+=4
for k,v in loc.items():core=core.replace(k,hex(v))
newcore=asm(core,HOOK);assert len(newcore)==796
gate=next(i.operands[0].imm for i in md.disasm(newcore,HOOK) if i.mnemonic=='bl' and HOOK<=i.operands[0].imm<HOOK+len(newcore))
main=bytearray(newcore)
for key,f in [('LOCK_HELPER','try_thumb.S'),('SOURCE_HELPER','source_thumb.S'),('META_HELPER','meta_thumb.S'),('PROBE_HELPER',None)]:
 assert HOOK+len(main)==loc[key]
 s=(root/'v8test'/f).read_text() if f else 'mov r1,#0x20\nmov r2,#0\nb 0x1c8798'
 main+=asm(s,loc[key],bool(f))
assert HOOK+len(main)==loc['MARKER_ADDR']
main+=b'\\RAWOFF.TXT\0'
assert HOOK+len(main)==SWAP
main+=asm((root/'v8test/P610_NativeDNG_Swap.S').read_text().split('*/',1)[1],SWAP)
assert HOOK+len(main)==0xcc4000
# High code: patch every out-of-range numeric branch to a local absolute veneer.
pieces=(root/'v9stage1/stage1.S').read_text().split('/* SPLIT */')
addr=HIGH;high=bytearray();entries=[]
for idx,s in enumerate(pieces):
 s=re.sub(r'/\*.*?\*/','',s,flags=re.S)
 for k,v in {'GATE_ADDR':gate,'SOURCE_ADDR':loc['SOURCE_HELPER'],'META_ADDR':loc['META_HELPER'],'FILL_ADDR':loc['FILL_HELPER']}.items():s=s.replace(k,hex(v))
 if idx==3:s=s.replace('blx '+hex(loc['FILL_HELPER']),'blx '+hex(loc['FILL_HELPER'])+'\n    mov r0,r4\n    ldr r1,[r10,#16]\n    bl profile_entry')
 veneers={}
 def repl(m):
  op,t=m.group(1,2);n=int(t,16)|(op=='blx');label=veneers.setdefault(n,'veneer_'+str(len(veneers)))
  return ('bl' if op=='blx' else op)+' '+label
 s=re.sub(r'\b(b(?:l[x]?|ne)?)\s+(0x[0-9a-fA-F]+)',repl,s)
 s+='\n.align 2\n'
 for target,label in veneers.items():s+=f'{label}:\n ldr pc,[pc,#-4]\n .word {target:#x}\n'
 if idx==3:s+='profile_entry:\n'
 entries.append(addr);code=asm(s,addr);high+=code;addr+=len(code)
profile_source=(root/'v9stage3/profile.py').read_text().split('SOURCE="""',1)[1].split('"""',1)[0]
profile=asm(profile_source,addr)+(root/'v9stage3/profile_full.bin').read_bytes()
assert len(profile)==572;high+=profile
assert len(high)==1508;high=bytes(high).ljust(0x600,b'\0')
# First extension now contains four low veneers, header/name/buffer/fill helpers.
extension=bytearray()
for a,target in zip(stubs,entries):
 assert BASE+len(extension)==a
 extension+=asm('ldr pc,[pc,#-4]',a)+struct.pack('<I',target)
extension=extension.ljust(loc['HEADER_HELPER']-BASE,b'\0')
parts=(root/'v8test/P610_DNG_Extra.S').read_text().split('/* SPLIT */')
for key,s in [('HEADER_HELPER',parts[0].replace('0x6bf540','0x80d75c6c')),('NAME_HELPER',(root/'v8test/name_thumb.S').read_text()),('BUFFER_HELPER',parts[1]),('FILL_HELPER',(root/'v8test/fill_thumb.S').read_text())]:
 assert BASE+len(extension)==loc[key]
 extension+=asm(s,loc[key],True)
assert BASE+len(extension)==0x6bf800
detours={0x147e60:asm('b '+hex(early_stub),0x147e60),0x147f88:asm('bleq '+hex(wb_stub),0x147f88),0x147f8c:asm('b '+hex(HOOK),0x147f8c)}
# Correct early acquisition pushes result before executing displaced calls and
# jumps past the other two unmodified instructions. Verify conditional branch.
assert [i.mnemonic for i in md.disasm(detours[0x147f88],0x147f88)]==['bleq']
for a,d in detours.items():
 i=next(md.disasm(d,a));assert i.operands[0].imm=={0x147e60:early_stub,0x147f88:wb_stub,0x147f8c:HOOK}[a]
header=(root/'v9stage3/DNG_header_prefix.bin').read_bytes();assert len(header)==648
prefix=bytearray()
for i in range(0,len(header),8):
 q=header[i:i+8];prefix.append(sum((x!=0)<<j for j,x in enumerate(q)));prefix.extend(x for x in q if x)
assert len(prefix)<=368;prefix=bytes(prefix).ljust(368,b'\0')
print('V9 linked gate',hex(gate),'main',len(main),'text extension',len(extension),'high',len(high),'actual high 1508 bytes',flush=True)
print('low veneers',[hex(x) for x in stubs],'high entries',[hex(x) for x in entries],'profile',hex(addr),'marker',hex(loc['MARKER_ADDR']),flush=True)
