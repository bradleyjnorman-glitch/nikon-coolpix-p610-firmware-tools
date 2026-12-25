from pathlib import Path
import struct
p=Path(__file__).parent
h=bytearray((p.parent/'v7/DNG_header_prefix.bin').read_bytes())
n=struct.unpack_from('<H',h,8)[0]
entries=[struct.unpack_from('<HHII',h,10+12*i) for i in range(n)]
# NewSubfileType=0 is the default; optional empty opcode replaces it:
assert entries[0]==(254,4,1,0)
entries=entries[1:]
entries=[(t,ty,c,200 if t==50714 else (0x301 if t==50706 else (648 if t==34665 else v))) for t,ty,c,v in entries]
entries.append((51022,7,4,0)) # empty inline opcode list on non-wide or invalid metadata
assert len(entries)==n
for i,e in enumerate(entries):struct.pack_into('<HHII',h,10+12*i,*e)
# Append validated wide-only optional opcode; header bytes beyond 648 zeroed.
s=(.993896692+.993843981)/2;k=(-.163435496-.163415807)/2;k2=(.0358572241+.0357867981)/2
scale=1+(3470/4624)**2
payload=struct.pack('>I8d',1,*(round(v*8192)/8192 for v in (s,k*scale,k2*scale**2)),0.,0.,0.,.5,.5)
h+=struct.pack('>5I',1,1,0x01030000,1,len(payload))+payload
assert len(h)==648
# AsShotNeutral green 1000000/1000000 is exactly 1/1; four fewer stored nonzero bytes.
assert struct.unpack_from('<II',h,450)==(1000000,1000000)
struct.pack_into('<II',h,450,1,1)
(p/'DNG_header_prefix.bin').write_bytes(h)
print('EXIF entry value offset',10+12*next(i for i,e in enumerate(entries) if e[0]==34665)+8,'opcode count offset',10+12*(n-1)+4)
