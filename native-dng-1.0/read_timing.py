"""Read optional P101, P104 or P105 timing footer from original in-camera DNG."""
from pathlib import Path
import struct,sys
SIZE=24068944
for arg in sys.argv[1:]:
 p=Path(arg);n=p.stat().st_size-SIZE
 if n not in (16,24):
  print(f'{p.name}: no complete diagnostic footer');continue
 with p.open('rb') as f:
  f.seek(SIZE);raw=f.read(n)
 magic,total,repack,chunk=struct.unpack('<4sIII',raw[:16])
 if magic not in ((b'P101',) if n==16 else (b'P104',b'P105')) or chunk not in (16384,65536,131072) or total<repack:
  print(f'{p.name}: invalid timing record');continue
 print(f'{p.name}: total {total} ms; repack {repack} ms; residual {total-repack} ms; used {chunk//1024} KiB')
 if n==24:
  free,largest=struct.unpack('<II',raw[16:])
  if (free,largest)==(0xffffffff,0xffffffff):print('Pool snapshot unavailable (geometry invalid or walk bound reached)')
  elif not 0<=largest<=free<=(6016 if magic==b'P105' else 5960)*128 or free%128 or largest%128:print('Invalid pool snapshot')
  else:
   print(f'Pool1 before staging allocation: free {free} bytes; largest contiguous {largest} bytes')
   print('Capacity by snapshot (including alignment overhead): '+', '.join(f'{k} KiB: {"yes" if largest>=k*1024+32 else "no"}' for k in (64,96,112,128,256,512)))
