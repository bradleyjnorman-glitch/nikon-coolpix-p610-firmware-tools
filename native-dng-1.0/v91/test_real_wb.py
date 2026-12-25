"""Replay the 5 physical V9 header gain tuples on V9 and V9.1.
Physical Bayer is supplied from existing V8 fixture; this is not a sensor/ISP emulation."""
import test_v9 as t
from test_v9 import *
import hashlib
fixed=t.here
files=sorted((root/'v9colour/P610 V9').glob('*.DNG'));assert len(files)==5
for f in files:
 b=f.read_bytes();ng,rd,one,one2,ng2,bd=struct.unpack_from('<6I',b,442)
 assert ng==ng2 and one==one2==1 and ng%2==rd%2==bd%2==0
 gains=(rd//2,ng//2,ng//2,bd//2)
 # Check physical V9 gain output is reproduced by the old writer, then change
 # only the gain math and compare complete output (same modeled shot).
 opts=dict(meta_sample=meta,meta_extra=cache,wb_gains=gains)
 t.here=root/'v9stage4';old=bytes(Run(**opts).data);assert len(old)==len(b) and old[442:466]==b[442:466]
 t.here=fixed;new=Run(**opts);h=validate(new)
 expected=bytearray(old)
 for off in (446,462):struct.pack_into('<I',expected,off,2*struct.unpack_from('<I',old,off)[0])
 assert new.data==expected
 print('PASS physical gain replay',f.stem,gains,struct.unpack_from('<6I',h,442),'entire DNG except WB unchanged',flush=True)
r=Run(meta_sample=meta,meta_extra=cache,wb_gains=(4095,4095,4095,4095));h=validate(r)
assert struct.unpack_from('<6I',h,442)==(8190,16380,1,1,8190,16380)
print('PASS maximum accepted gain: no 16-bit overflow',flush=True)
