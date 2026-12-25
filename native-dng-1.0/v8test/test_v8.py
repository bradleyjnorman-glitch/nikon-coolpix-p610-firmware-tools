"""Native ARM926 output + LibRaw decode, using prior V5 snapshots and real sensor payload."""
import sys,struct,zipfile,hashlib,ctypes,math
from pathlib import Path
import P610_NativeDNG_Emulation as m
from P610_EXIF_reference import jpeg_exif,tiff_fields
m.ROM=Path(sys.argv[1]).read_bytes();m.p3.verify_rom(m.ROM);m.CODE,m.DETOUR=m.assemble();m.SWAP,m.NAME=m.helpers()
lib=ctypes.CDLL('libraw.so.23');lib.libraw_init.argtypes=[ctypes.c_uint];lib.libraw_init.restype=ctypes.c_void_p
lib.libraw_open_buffer.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];lib.libraw_open_buffer.restype=ctypes.c_int
lib.libraw_unpack.argtypes=[ctypes.c_void_p];lib.libraw_unpack.restype=ctypes.c_int;lib.libraw_close.argtypes=[ctypes.c_void_p]
def values(h,o):
    d=tiff_fields(h,o,'<');out={}
    for k,(t,n,p) in d.items():
        size={1:1,2:1,3:2,4:4,5:8,7:1,10:8}[t]*n
        out[k]=(t,n,p[:size] if size<=4 else h[struct.unpack('<I',p)[0]:][:size])
    return out
def check(data,fields,wide):
    h=bytes(data[:1024]);main=values(h,8)
    old=values((Path(__file__).parent.parent/'v7/DNG_header_prefix.bin').read_bytes(),8)
    assert set(main)==set(old)-{254}|{51022}
    for k in old:
        if k not in (254,34665,50706,50714,50728):assert old[k]==main[k],k
    assert main[50728][2]==old[50728][2][:8]+struct.pack('<II',1,1)+old[50728][2][16:]
    assert main[50714]==(3,1,struct.pack('<H',200))
    assert main[50706]==(1,4,b'\1\3\0\0')
    o=struct.unpack('<I',main[34665][2])[0];ex=values(h,o)
    assert h[o+2+12*len(ex):o+6+12*len(ex)]==bytes(4)
    assert {k:v[2] for k,v in ex.items()}==fields,(ex,fields)
    op=main[51022][2]
    if wide:
        assert len(op)==88 and struct.unpack_from('>5I',op)==(1,1,0x01030000,1,68)
        n,*coeff=struct.unpack('>I8d',op[20:]);assert n==1
        assert coeff==[.993896484375,-.2554931640625,.0875244140625,0,0,0,.5,.5]
        for i in range(101):
            r=i/100;assert coeff[0]+3*coeff[1]*r*r+5*coeff[2]*r**4>0
    else:assert op==bytes(4)
    assert bytes(data[1024:])==m.swapped(m.PAYLOAD)
    p=lib.libraw_init(0);b=ctypes.create_string_buffer(bytes(data))
    try:assert lib.libraw_open_buffer(p,b,len(b)-1)==0 and lib.libraw_unpack(p)==0
    finally:lib.libraw_close(p)
    print('PASS fields',len(ex),'wide',wide,'black 200, calibration unchanged, exact Bayer, LibRaw',flush=True)
with zipfile.ZipFile(sys.argv[2]) as z:
 for stem in ('DSCN3406','DSCN3407'):
    base='P610 V5/'+stem;d=z.read(base+'.DNG');j=jpeg_exif(z.read(base+'.JPG'));j.pop(0x9003);sample=struct.unpack_from('<7I',d,516);m.PAYLOAD=m.swapped(d[1024:])
    a=struct.unpack('<II',j[0x829d]);f=struct.unpack('<II',j[0x920a])
    cache=[(0x81542240,0xffffffff),(0x81542290,a[0]*10//a[1]),(0x81542294,f[0]*10//f[1])]
    r=m.Run(meta_sample=sample,meta_extra=cache);check(r.data,j,f[0]*10==43*f[1]);assert not r.allocated and not r.lockset
    # Change only focal cache and test 4.3 mm / other focal, and stack fallback.
    for focal in (43,50):
        c=cache[:2]+[(0x81542294,focal)];expected=dict(j);expected[0x920a]=struct.pack('<II',focal,10)
        r=m.Run(meta_sample=sample,meta_extra=c,alloc_fail=focal==43);check(r.data,expected,focal==43);assert not r.allocated and not r.lockset
    r=m.Run(meta_sample=sample,meta_extra=cache+[(0x81542240,0)]);check(r.data,{},False)
print('ALL PASS')
