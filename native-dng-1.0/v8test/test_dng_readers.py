"""Check actual emitted headers against original tag values and LibRaw decode."""
import ctypes,struct,sys,zipfile,hashlib
from pathlib import Path
import P610_NativeDNG_Emulation as m
from P610_EXIF_reference import tiff_fields
lib=ctypes.CDLL('libraw.so.23')
lib.libraw_init.argtypes=[ctypes.c_uint];lib.libraw_init.restype=ctypes.c_void_p
lib.libraw_open_buffer.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];lib.libraw_open_buffer.restype=ctypes.c_int
lib.libraw_unpack.argtypes=[ctypes.c_void_p];lib.libraw_unpack.restype=ctypes.c_int
lib.libraw_close.argtypes=[ctypes.c_void_p]
def check(data):
    buf=ctypes.create_string_buffer(bytes(data));p=lib.libraw_init(0)
    try:
        assert lib.libraw_open_buffer(p,buf,len(data))==0
        assert lib.libraw_unpack(p)==0
    finally:lib.libraw_close(p)
def main_values(h):
    d=tiff_fields(h,struct.unpack_from('<I',h,4)[0],'<')
    sizes={1:1,2:1,3:2,4:4,5:8,10:8}
    return {k:(t,n,p[:sizes[t]*n] if sizes[t]*n<=4 else h[struct.unpack('<I',p)[0]:][:sizes[t]*n]) for k,(t,n,p) in d.items() if k!=34665}
m.ROM=Path(sys.argv[1]).read_bytes();m.CODE,m.DETOUR=m.assemble();m.SWAP,m.NAME=m.helpers()
with zipfile.ZipFile(sys.argv[2]) as z:
    d=z.read('P610 V5/DSCN3406.DNG')
m.PAYLOAD=m.swapped(d[1024:])
sample=struct.unpack_from('<7I',d,516)
cache=[(0x81542240,0xffffffff),(0x81542290,38),(0x81542294,43)]
for description,kwargs in [('native four-field EXIF',{}),('valid metadata + stack fallback',{'alloc_fail':True}),('unsupported mode, empty EXIF',{'meta_extra':cache+[(0x814128c4+0x50,5)]})]:
    kwargs.setdefault("meta_extra",cache)
    p=m.Run(meta_sample=sample,**kwargs)
    assert main_values(p.data[:1024])==main_values(d[:1024])
    assert p.data[1024:]==d[1024:]
    assert not p.allocated and not p.lockset
    check(p.data)
    print(description,'all original TIFF/calibration values identical, LibRaw open+unpack PASS, stack depth',m.S-p.low_sp,flush=True)
