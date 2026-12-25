"""Offline recompression capacity check, no updater image produced."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('v8test').resolve()))
from P610_NativeDNG_Build import patch_tokens,decompress,word
v=Path('v91');p=Path('v10');m=(v/'main_payload.bin').read_bytes()
for name,off,lenoff,limit in [('text',0x2800,0x1208,0x40b800),('rodata',0x40b800,0x122c,0x6f2000)]:
 old=(v/f'{name}.bin').read_bytes();new=(p/f'prototype_{name}.bin').read_bytes();orig=m[off:off+word(m,lenoff)];assert decompress(orig,len(old))==old
 out,report=patch_tokens(orig,old,new);assert decompress(out,len(new))==new and len(out)<=limit-off
 print('PASS exact recompression',name,'packed',len(out),'remaining',limit-off-len(out),flush=True)
print('No flashable package created.')
