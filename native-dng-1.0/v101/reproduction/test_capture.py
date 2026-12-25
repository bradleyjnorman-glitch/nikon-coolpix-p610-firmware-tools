"""Offline integration prototype, V8 native writer + split capture seam.
No flash image, no storage I/O; RTC, acquisition source and predicate mocked.
Stock diagnostic non-service branch executes; V8 FS/RTOS model retained.
"""
import sys,struct,datetime,re,zipfile,ctypes
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'v8test'))
import speed_em as m
from layout import asm
from unicorn.arm_const import *
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
from link_v9 import HIGH,HOOK,SWAP,BASE,loc,detours,entries,newcore
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
import json
here=Path(__file__).parent
SWAP_BODY=json.loads((here/'patches.json').read_text())['locations']['swap_body']
orig=(root/'stock/inputs/p610-expanded').read_bytes();m.p3.verify_rom(orig)
m.ROM=(here/'prototype_text.bin').read_bytes()
m.RODATA=(here/'prototype_rodata.bin').read_bytes()
m.CODE=m.RODATA[HOOK-0x6bf800:0xcc4000-0x6bf800]
m.EXTENSION=m.ROM[BASE-0x2800:]
m.DETOUR=detours[m.ENTRY]
m.SWAP=m.CODE[SWAP-HOOK:]
m.MARKER_VA=loc['MARKER_ADDR']
m.HEADER=(root/'v9stage3/DNG_header_prefix.bin').read_bytes().ljust(1024,b"\0")
m.DIAG_HEADER=m.HEADER
P=json.loads((root/'v9stage3/profile_full.json').read_text());Q=dict(zip(P['focal_tenths'],P['q13']))
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
class Run(m.Run):
 def step(self,uc,a,size,user):
  if a==m.ENTRY and not getattr(self,'installed',False):
   self.installed=True
   self.put(0x8151f880,self.f.get('raw_token',5),1)
   if self.patched:
    # Load sections exactly read back from the candidate container. No
    # dynamic detours or code replacement during the emulated capture.
    uc.mem_map(0x8165e000,0x2000)
    uc.mem_write(HIGH,(here/'prototype_prog.bin').read_bytes())
    uc.mem_protect(0x8165e000,0x2000,5)
    uc.mem_map(0x80d75000,0x1000)
    uc.mem_write(0x80d75c6c,(root/'v91'/'data.bin').read_bytes()[-368:])
    uc.mem_protect(0x80d75000,0x1000,1)
    uc.hook_add(m.UC_HOOK_CODE,self.step,begin=HIGH,end=SWAP_BODY-1)
    uc.hook_add(m.UC_HOOK_CODE,self.step,begin=SWAP_BODY,end=SWAP_BODY)
    uc.hook_add(m.UC_HOOK_CODE,self.step,begin=SWAP_BODY+88,end=HIGH+0x800)
   self.put(0x81406ed0,0x814b0000);self.put(0x814b007e,0,2)
   self.put(m.REQ+0x8f,self.f.get('wb_flag',0),1)
   self.put(m.REQ+0x54,self.f.get('wb_dest',0))
   if self.f.get('invalid_exposure'):self.put(0x81542240,0)
   if self.f.get('focal') is not None:self.put(0x81542294,self.f['focal'])
   return
  if a==SWAP_BODY:self.swap_tick(uc,a,size,user);return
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
 assert len(r.data)==m.HEADER_SIZE+m.FULL_SIZE+16 and bytes(r.data[1024:-16])==real[1024:] and r.footer is not None
 assert r.footer[2]==r.chunk and r.sample_reads==(m.FULL_SIZE+r.chunk-1)//r.chunk
 assert not r.lockset and not r.allocated and r.events.count('rtc')==1 and r.events.count('wb-predicate')<=1
 h=bytes(r.data[:1024]);d,e=fields(h)
 exposure={}
 for k,(t,n,p) in e.items():
  if k==0x9003:continue
  exposure[k]=p[:2] if t==3 else h[struct.unpack('<I',p)[0]:][:8]
 expected=dict(original_exif)
 if r.f.get('focal') is not None:expected[0x920a]=struct.pack('<II',r.f['focal'],10)
 assert exposure==({} if r.f.get('invalid_exposure') else expected),(exposure,expected)
 assert h[370:442]==m.HEADER[370:442]
 focal=r.f.get('focal',43);q=Q.get(focal) if not r.f.get('invalid_exposure') else None
 assert struct.unpack_from('<II',h,302)==((88,560) if q else (4,0))
 if q:assert struct.unpack_from('>3d',h,584)==tuple(x/8192 for x in q)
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
 if wb:
  r0,r1,r2,r3=r.f.get('wb_gains',(321,512,512,768));assert r.f.get('scalar',1024)==1024
  assert raw==(r1+r2,4*r0,1,1,r1+r2,4*r3),raw
 else:assert raw==struct.unpack_from('<6I',m.HEADER,442),raw
 assert r.events.index('rtc')<r.events.index('poll:109')
 print('PASS full RAW',date,wb,'chunk',r.chunk,'payload calls',r.sample_reads,'synthetic footer',r.footer,flush=True)
 return h
if __name__=='__main__':
 cases=[({},True,True),({'wb_pred':0},True,False),({'wb_flag':1},True,False),({'wb_gains':(0,512,512,768)},True,False),({'wb_gains':(321,512,1024,768)},True,False),({'epoch':0xffffffff},False,True),({'alloc_128_fail':True},True,True),({'alloc_fail':True},True,True),({'invalid_exposure':True},True,True),({'focal':50},True,True),({'focal':188},True,True),({'focal':2580},True,True)]
 for f,d,w in cases:validate(Run(meta_sample=meta,meta_extra=cache,**f),d,w)
 for c,f in [(m.replace(m.Config(),quality=2),{}),(m.replace(m.Config(),acquisition=-115),{}),(m.Config(),{'changed_source':True}),(m.Config(),{'late_source':True}),(m.Config(),{'wb_dest':0x80000000})]:
  r=Run(c,meta_sample=meta,meta_extra=cache,**f)
  assert len(r.data)==(1024 if f.get('late_source') else 0) and not r.lockset and not r.allocated
  if c.quality!=3 or c.acquisition!=0 or f.get('wb_dest'):assert 'rtc' not in r.events
  print('PASS rejection',c.quality,c.acquisition,f,flush=True)

 for f,expected in [({'toggle':0},0),({'probe':0},0),({'busy_109':True},0),({'busy_110':True},0),({'queue_changed':True},0),({'create':-4},0),({'header':512},512),({'sample':4096},1024+4096),({'mid_word':True,'change_at':1},1024+131072),({'late_new_surface':True},1024)]:
  r=Run(meta_sample=meta,meta_extra=cache,**f)
  assert len(r.data)==expected,(f,len(r.data),expected)
  assert not r.lockset and not r.allocated and r.handle is None,(f,r.lockset)
  print('PASS storage fault',f,flush=True)

if __name__=='__main__':
 for (quality,token,expected) in [(2,1,0),(3,2,0),(3,5,1024+m.FULL_SIZE+16),(2,5,0),(1,5,0),(3,0,0),(3,7,0)]:
  r=Run(m.replace(m.Config(),quality=quality),meta_sample=meta,meta_extra=cache,raw_token=token)
  assert len(r.data)==expected,(quality,token,len(r.data),expected)
  assert not r.lockset and not r.allocated and r.get(0x8143abd8)==quality
  print('PASS raw menu capture matrix',quality,token,expected,flush=True)
