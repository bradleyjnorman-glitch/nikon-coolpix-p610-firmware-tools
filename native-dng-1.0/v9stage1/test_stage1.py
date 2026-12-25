"""Offline integration prototype, V8 native writer + split capture seam.
No flash image, no storage I/O; RTC, acquisition source and predicate mocked.
Stock diagnostic non-service branch executes; V8 FS/RTOS model retained.
"""
import sys,struct,datetime,re,zipfile,ctypes
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'v8test'))
import P610_NativeDNG_Emulation as m
from layout import asm
from unicorn.arm_const import *
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
m.ROM=(root/'stock/inputs/p610-expanded').read_bytes();m.p3.verify_rom(m.ROM)
m.CODE,m.DETOUR=m.assemble();m.SWAP,m.NAME=m.helpers()
oldcode=m.CODE
# In-memory test-only detours above the occupied load extents. No claim of physical capacity.
EXTRA=0xcc4000; CORE=0xcc4400
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
core_src=(root/'v8test/P610_NativeDNG_Hook.S').read_text()
# identify gate address in ORIGINAL V8 blob via first gate call after quality check
from capstone.arm import ARM_OP_IMM
md.detail=True
ins=list(md.disasm(oldcode[:792],m.HOOK))
gate=next(i.operands[0].imm for i in ins if i.mnemonic=='bl' and m.HOOK<=i.operands[0].imm<m.HOOK+792)
pieces=(Path(__file__).with_name('stage1.S').read_text()).split('/* SPLIT */')
p=EXTRA; extra=bytearray(); entries=[]
for s in pieces:
 for k,v in {'GATE_ADDR':gate,'SOURCE_ADDR':m.LOC['SOURCE_HELPER'],'META_ADDR':m.LOC['META_HELPER'],'FILL_ADDR':m.LOC['FILL_HELPER']}.items():s=s.replace(k,hex(v))
 entries.append(p); b=asm(s,p);extra+=b;p+=len(b)
assert p<=CORE,(hex(p),hex(CORE))
early,wb,copy_exif,finish=entries
print('Stage 1 new helpers bytes',len(extra),'addresses',[hex(x) for x in entries],flush=True)
core_src=core_src.replace('bl 0x144810                    /* displaced 147E60 */','').replace('mov r0,r5                      /* displaced 147E64 */','').replace('bl 0x147A94                    /* displaced 147E68 */','')
core_src=core_src.replace('ldr r0,[r11,#-8]','ldr r0,[r11]')
core_src=core_src.replace('ldr r6,[r10,#36]','ldr r6,[r10,#36]\n    ldr r0,[r11,#52]\n    cmp r0,r6\n    bne give110',1)
core_src=core_src.replace('blx META_HELPER','bl '+hex(copy_exif)).replace('blx FILL_HELPER','bl '+hex(finish))
core_src=core_src.replace('b 0x147e6c','ldrb r0,[r4,#0x90]\n    b 0x147f90')
for k,v in m.LOC.items():core_src=core_src.replace(k,hex(v))
newcore=asm(core_src,CORE);print('Relocated late core size',len(newcore),flush=True)
print('Original gate',hex(gate),flush=True)
# Hook old stock entry in the emulator before its original branch executes.
class Run(m.Run):
 def step(self,uc,a,size,user):
  if a==m.ENTRY and not getattr(self,'installed',False):
   self.installed=True
   uc.mem_write(EXTRA,bytes(extra));uc.mem_write(CORE,newcore)
   uc.mem_write(m.ENTRY,asm('b '+hex(early),m.ENTRY))
   # Unicorn may already have translated old entry; jump current PC explicitly.
   uc.mem_write(0x147f88,asm('bleq '+hex(wb),0x147f88))
   uc.mem_write(0x147f8c,asm('b '+hex(CORE),0x147f8c))
   uc.ctl_remove_cache(0x147e60,0x147f94)
   self.swap_call=next(i.address for i in md.disasm(newcore,CORE) if i.mnemonic=='bl' and i.op_str==f'#{m.SWAP_VA:#x}')
   uc.hook_add(m.UC_HOOK_CODE,self.step,begin=EXTRA,end=CORE+len(newcore))
   self.put(0x81406ed0,0x814b0000);self.put(0x814b007e,0,2)
   self.put(m.REQ+0x8f,self.f.get('wb_flag',0),1)
   self.put(m.REQ+0x54,self.f.get('wb_dest',0))
   if self.f.get('invalid_exposure'):self.put(0x81542240,0)
   uc.reg_write(UC_ARM_REG_PC,early);return
  if a==0x147e6c:
   self.events.append('stock:147e6c')
   # Optional injected buffer replacement between early and late capture.
   if self.f.get('changed_source'):
    for dest in (m.WORD_PTR,m.REQ+4,m.REQ+8,m.WORKER+0x310,m.WORKER+0x314):self.put(dest,m.WORD+0x200)
    self.put(m.POOL+0x2b4,m.SLOT+0x800)
   return
  if a==0x147f90:
   self.events.append('stock:147f90');self.stopped=True;uc.emu_stop();return
  if a==0x1fc6b4:
   assert not self.lockset
   self.events.append('rtc');self.ret(self.f.get('epoch',1798070400));return
  if a==0x1444c8:
   self.events.append('wb-predicate');self.ret(self.f.get('wb_pred',1));return
  if a==0x1442f4:
   self.events.append('wb-acq')
   uc.mem_write(uc.reg_read(UC_ARM_REG_R2),struct.pack('<5I',*self.f.get('wb_gains',(321,512,512,768)),self.f.get('scalar',1024)))
   self.ret();return
  if a==0x186c3c:self.ret(0);return
  return super().step(uc,a,size,user)
 def watch_write(self,uc,access,address,size,value,user):
  if m.S<=address and address+size<=m.S+72:return
  if 0x81423f98<=address and address+size<=0x81423fa8:return
  return super().watch_write(uc,access,address,size,value,user)
# Use real Bayer payload from last physical V8 and valid known EXIF source sample.
real=(root/'v9research/photos/DSCN3423.DNG').read_bytes()
m.PAYLOAD=m.swapped(real[1024:])
from P610_EXIF_reference import jpeg_exif
with zipfile.ZipFile(next(root.glob('chat_files/**/P610 V5(1).zip'))) as z:
 sample=z.read('P610 V5/DSCN3406.DNG');original_exif=jpeg_exif(z.read('P610 V5/DSCN3406.JPG'));original_exif.pop(0x9003)
 meta=struct.unpack_from('<7I',sample,516)
 ap=struct.unpack('<II',original_exif[0x829d]);fl=struct.unpack('<II',original_exif[0x920a])
 cache=[(0x81542240,0xffffffff),(0x81542290,ap[0]*10//ap[1]),(0x81542294,fl[0]*10//fl[1])]
lib=ctypes.CDLL('libraw.so.23');lib.libraw_init.argtypes=[ctypes.c_uint];lib.libraw_init.restype=ctypes.c_void_p
lib.libraw_open_buffer.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];lib.libraw_open_buffer.restype=ctypes.c_int
lib.libraw_unpack.argtypes=[ctypes.c_void_p];lib.libraw_unpack.restype=ctypes.c_int;lib.libraw_close.argtypes=[ctypes.c_void_p]
# header writer suppresses baseline header check if meta_sample provided.
def fields(h):
 from P610_EXIF_reference import tiff_fields
 d=tiff_fields(h,8,'<');ex=tiff_fields(h,struct.unpack('<I',d[34665][2])[0],'<')
 return d,ex
def validate(r,date=True,wb=True):
 assert len(r.data)==m.HEADER_SIZE+m.FULL_SIZE and bytes(r.data[1024:])==real[1024:]
 assert not r.lockset and not r.allocated and r.events.count('rtc')==1 and r.events.count('wb-predicate')<=1
 h=bytes(r.data[:1024]);d,e=fields(h)
 exposure={}
 for k,(t,n,p) in e.items():
  if k==0x9003:continue
  exposure[k]=p[:2] if t==3 else h[struct.unpack('<I',p)[0]:][:8]
 assert exposure==({} if r.f.get('invalid_exposure') else original_exif),(exposure,original_exif)
 assert struct.unpack('<I',d[273][2])[0]==1024
 assert struct.unpack('<I',d[279][2])[0]==m.FULL_SIZE
 # Reader compatibility, actual LibRaw opens/unpacks the 24 MB output.
 b=ctypes.create_string_buffer(bytes(r.data));obj=lib.libraw_init(0)
 try:assert lib.libraw_open_buffer(obj,b,len(b)-1)==0 and lib.libraw_unpack(obj)==0
 finally:lib.libraw_close(obj)
 if date:
  t,n,p=e[0x9003];assert (t,n)==(2,20)
  actual=h[struct.unpack('<I',p)[0]:][:20]
  expected=datetime.datetime.fromtimestamp(r.f.get('epoch',1798070400),datetime.timezone.utc).strftime('%Y:%m:%d %H:%M:%S').encode()+b'\0'
  assert actual==expected,(actual,expected)
 else: assert 0x9003 not in e
 raw=struct.unpack_from('<6I',h,442)
 if wb:assert raw==(1024,642,1,1,1024,1536),raw
 else:assert raw==struct.unpack_from('<6I',m.HEADER,442),raw
 assert r.events.index('rtc')<r.events.index('poll:109')
 print('PASS full RAW',date,wb,'events',r.events[:9],flush=True)
 return h
if __name__=='__main__':
 cases=[({},True,True),({'wb_pred':0},True,False),({'wb_flag':1},True,False),({'wb_gains':(0,512,512,768)},True,False),({'wb_gains':(321,512,1024,768)},True,False),({'epoch':0xffffffff},False,True),({'alloc_fail':True},True,True),({'invalid_exposure':True},True,True)]
 for f,d,w in cases:validate(Run(meta_sample=meta,meta_extra=cache,**f),d,w)
 for c,f in [(m.replace(m.Config(),quality=2),{}),(m.replace(m.Config(),acquisition=-115),{}),(m.Config(),{'changed_source':True}),(m.Config(),{'late_source':True}),(m.Config(),{'wb_dest':0x80000000})]:
  r=Run(c,meta_sample=meta,meta_extra=cache,**f)
  assert len(r.data)==(1024 if f.get('late_source') else 0) and not r.lockset and not r.allocated
  if c.quality!=3 or c.acquisition!=0 or f.get('wb_dest'):assert 'rtc' not in r.events
  print('PASS rejection',c.quality,c.acquisition,f,flush=True)
