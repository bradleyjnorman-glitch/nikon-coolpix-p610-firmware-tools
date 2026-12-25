import struct,sys
from pathlib import Path
labels=['state_134','state_13c','state_144','state_50','state_74','state_1dc','zoom_state']
for f in sys.argv[1:]:
    with Path(f).open('rb') as fp:fp.seek(512);b=fp.read(32)
    magic,*values=struct.unpack('<4s7I',b)
    if magic!=b'P6M5':raise ValueError(f'{f}: no V5 metadata snapshot')
    print(f,dict(zip(labels,values)))
