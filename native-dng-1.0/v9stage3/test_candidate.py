"""Only in-memory DNG metadata replacement; preserve original 12-bit payload.
Colour matrix is provisional JPEG rendering proxy, not calibrated spectral data.
"""
import json,struct,ctypes,hashlib,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
P=json.loads((root/'v9stage3/profile_full.json').read_text());Q=dict(zip(P['focal_tenths'],P['q13']))
C=np.array(json.loads((root/'v9stage3/colour.json').read_text())['C'])
N=np.array([.572,1,.706])
XYZ=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
assert np.max(abs(C@XYZ.sum(axis=1)-N))<1e-6
matrix=b''.join(struct.pack('<ii',round(x*1000000),1000000) for x in C.ravel())
# Preserve existing white balance fallback for V8 baseline comparability, stage1
# writes fresh per-shot neutral where valid. New matrix based on measured paper.
# For a valid D65 fallback use the independently measured neutral.
neutral=struct.pack('<6I',572,1000,1,1,706,1000)
h=bytearray((root/'v8test/DNG_header_prefix.bin').read_bytes())
assert len(h)==648
h[370:442]=matrix;h[442:466]=neutral
(root/'v9stage3/DNG_header_prefix.bin').write_bytes(h)
# actual physical header ColorMatrix1 at same offsets; check per pair.
lib=ctypes.CDLL('libraw.so.23')
lib.libraw_init.argtypes=[ctypes.c_uint];lib.libraw_init.restype=ctypes.c_void_p
lib.libraw_open_buffer.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];lib.libraw_open_buffer.restype=ctypes.c_int
lib.libraw_unpack.argtypes=[ctypes.c_void_p];lib.libraw_unpack.restype=ctypes.c_int;lib.libraw_close.argtypes=[ctypes.c_void_p]
for item in json.loads((root/'v9stage3/fit_lens.json').read_text()):
 original=(root/'v9stage3/pairs'/(item['file']+'.DNG')).read_bytes()
 h=bytearray(original[:1024]);assert struct.unpack_from('<H',h,186)[0]==476
 h[370:442]=matrix;h[442:466]=neutral
 struct.pack_into('<II',h,302,88,560)
 struct.pack_into('>6I8d',h,560,1,1,0x01030000,1,68,1,*[q/8192 for q in Q[item['focal']]],0,0,0,.5,.5)
 result=bytes(h)+original[1024:];assert result[1024:]==original[1024:]
 b=ctypes.create_string_buffer(result);o=lib.libraw_init(0)
 try:assert lib.libraw_open_buffer(o,b,len(result))==0 and lib.libraw_unpack(o)==0,item['file']
 finally:lib.libraw_close(o)
 print('PASS full LibRaw decode and unchanged Bayer',item['file'],flush=True)
print('Matrix rational numerators',list(struct.unpack('<18i',matrix)[::2]))
print('D65 fallback neutral',N.tolist())
