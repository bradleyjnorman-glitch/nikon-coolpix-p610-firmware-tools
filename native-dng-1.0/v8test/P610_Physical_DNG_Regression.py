"""Replay genuine V4 DNG Bayer payload in V5, synthetic metadata inputs only."""
import sys,hashlib
from pathlib import Path
import P610_NativeDNG_Emulation as m
m.ROM=Path(sys.argv[1]).read_bytes();m.p3.verify_rom(m.ROM)
m.CODE,m.DETOUR=m.assemble();m.SWAP,m.NAME=m.helpers()
p=Path(sys.argv[2]);d=p.read_bytes()
assert len(d)==1024+m.FULL_SIZE+16 and d[:1024]==m.HEADER
m.PAYLOAD=m.swapped(d[1024:1024+m.FULL_SIZE])
r=m.Run()
assert r.data[:512]==d[:512] and r.data[544:]==d[544:1024+m.FULL_SIZE]
assert r.data[512:544]==m.SNAPSHOT and r.sample_reads==m.NCHUNKS and not r.allocated and not r.lockset
print('PASS: real V4 DNG Bayer payload SHA-256',hashlib.sha256(r.data[1024:]).hexdigest(), 'all bytes unchanged; diagnostic padding is only header change; no footer')
