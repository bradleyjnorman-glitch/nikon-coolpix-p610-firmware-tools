"""Decode exact V9.1 for test harness, prove independent source relink equals raw section."""
from link_v9 import *
from container_codec import decode,parse
from P610_NativeDNG_Build import decompress,word
import hashlib
here=Path(__file__).parent
raw=(here/'P610_NativeDNG_V9_1_Experimental_NOT_APPROVED.bin').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='b71aba374bec3343761ca1fe75e0c36682a9cddef251e8ab79d34721a51b1034'
m=parse(decode(raw))[0][0]['payload']
for name,off,packed,sz in [('text',0x2800,0x1208,0x10e0),('rodata',0x40b800,0x122c,0x1100),('data',0x6f2000,0x1250,0x1a40)]:
 b=decompress(m[off:off+word(m,packed)],word(m,sz));assert b==(root/'v9stage4'/f'{name}.bin').read_bytes()
 (here/f'{name}.bin').write_bytes(b);print('PASS unchanged exact',name,len(b),flush=True)
b=m[0x73fa00:0x740000];assert b==high
(here/'prog.bin').write_bytes(b);(here/'main_payload.bin').write_bytes(m)
for i in (0x254,0x260):
 ins=next(md.disasm(b[i:i+4],HIGH+i));assert ins.mnemonic=='lsl' and ins.op_str.endswith('#2')
 print('PASS relink exact',hex(ins.address),ins.mnemonic,ins.op_str,flush=True)
