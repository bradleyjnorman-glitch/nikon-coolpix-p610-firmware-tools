"""V7 ARM926 replays actual V5 captured inputs; caches reconstructed by actual stock native routines.
Other context remains synthetic. Synthetic mode selection tests exercise exact stock branching.
"""
import sys,struct,zipfile,hashlib
from pathlib import Path
import P610_NativeDNG_Emulation as m
from P610_EXIF_reference import jpeg_exif,tiff_fields
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_LITTLE_ENDIAN
from unicorn.arm_const import *
m.ROM=Path(sys.argv[1]).read_bytes();m.p3.verify_rom(m.ROM)
m.CODE,m.DETOUR=m.assemble();m.SWAP,m.NAME=m.helpers()
def getfields(h):
    ifd=tiff_fields(h,struct.unpack_from('<I',h,4)[0],'<')
    e=tiff_fields(h,struct.unpack('<I',ifd[34665][2])[0],'<')
    out={}
    for k,(t,n,p) in e.items():
        if t==3:out[k]=p[:2]
        else:out[k]=h[struct.unpack('<I',p)[0]:][:8]
    return out
def lens_cache(sample):
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM|UC_MODE_LITTLE_ENDIAN)
    u.ctl_set_cpu_model(UC_CPU_ARM_926)
    u.mem_map(0,0xcd0000);u.mem_write(0x2800,m.ROM);u.mem_write(0x6bf800,m.RODATA)
    u.mem_map(0x81000000,0x10000)
    def call(a,x,y=0):
        u.reg_write(UC_ARM_REG_R0,x);u.reg_write(UC_ARM_REG_R1,y)
        u.reg_write(UC_ARM_REG_SP,0x8100f000);u.reg_write(UC_ARM_REG_LR,0x1000)
        u.emu_start(a,0x1000,count=100000);assert u.reg_read(UC_ARM_REG_PC)==0x1000
        return u.reg_read(UC_ARM_REG_R0)
    return [(0x81542240,0xffffffff),(0x81542290,call(0x943e0,sample[2],sample[6])),(0x81542294,call(0x946b0,sample[6]))]
def check(sample,extra,expect_exif,shutter_source=None):
    r=m.Run(meta_sample=sample,meta_extra=extra)
    fields=getfields(r.data[:1024]);diag=struct.unpack_from('<3I',r.data,576)
    assert bool(fields)==expect_exif,(fields,diag)
    if shutter_source is not None:assert diag[2]==shutter_source,(diag,shutter_source)
    assert r.data[1024:]==m.swapped(m.PAYLOAD) and not r.allocated and not r.lockset
    return fields,diag,r
with zipfile.ZipFile(sys.argv[2]) as z:
 for stem in ('DSCN3406','DSCN3407'):
    p='P610 V5/'+stem
    d=z.read(p+'.DNG');j=jpeg_exif(z.read(p+'.JPG'));j.pop(0x9003)
    sample=struct.unpack_from('<7I',d,516);m.PAYLOAD=m.swapped(d[1024:])
    cache=lens_cache(sample)
    fields,diag,r=check(sample,cache,True,sample[0])
    print(stem,'cached native EXIF equals actual JPEG',fields==j,'diagnostics',diag,flush=True)
    assert fields==j,(fields,j)
    print('Bayer unchanged SHA256',hashlib.sha256(r.data[1024:]).hexdigest(),'stack depth',m.S-r.low_sp,flush=True)
    # cache values intentionally different from raw zoom/aperture inputs: emitted fields follow stock cache.
    altered=[(0x81542240,0xffffffff),(0x81542290,53),(0x81542294,63)]
    f,_,_=check(sample,altered,True,sample[0])
    assert f[0x829d]==struct.pack('<II',53,10) and f[0x920a]==struct.pack('<II',63,10)
    # Synthetic capture state scenarios. Use moderate exposure so native limits remain well-defined.
    state=0x814128c4
    for label,extras,chosen in [
      ('mode2',[(state+0x50,2)],sample[0]),
      ('mode4 source 74',[(state+0x50,4),(state+0x74,5000)],5000),
      ('mode1 source 74',[(state+0x50,1),(state+0x74,16666)],16666),
      ('mode1 C1=1 source 134',[(state+0x50,1),(state+0x74,16666),(state+0xc1,1)],sample[0]),
      ('mode1 74=-1 -> 1dc',[(state+0x50,1),(state+0x74,0xffffffff),(state+0x1dc,16666)],16666),
      ('nonzero unrelated c8/3ec',[(state+0xc8,2),(state+0x3ec,2)],sample[0]),
      ('c8=5 substitute 3f0',[(state+0xc8,5),(state+0x3f0,40000)],40000),
      ('3ec=1,3c5=1 substitute 3f0',[(state+0x3ec,1),(state+0x3c5,1),(state+0x3f0,40000)],40000)]:
        f,diag,_=check(sample,cache+extras,True,chosen)
        print(label,'selected',diag[2],'EXIF shutter',struct.unpack('<II',f[0x829a]),flush=True)
    for label,extra in [('unsupported mode',[(state+0x50,5)]),('inactive cache',[(0x81542240,0)]),('zero cached aperture',[(0x81542290,0)]),('zero cached focal',[(0x81542294,0)]),('zero shutter',[(state+0x134,0)])]:
        _,diag,_=check(sample,cache+extra,False)
        print(label,'rejected, diagnostic',diag,flush=True)
print('PASS')
