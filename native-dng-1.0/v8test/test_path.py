"""Actual ARM926 name helper and stock snprintf, FS operations modeled."""
import sys
from pathlib import Path
import P610_NativeDNG_Emulation as m
m.ROM=Path(sys.argv[1]).read_bytes();m.p3.verify_rom(m.ROM);m.CODE,m.DETOUR=m.assemble();m.SWAP,m.NAME=m.helpers()
for dirnum,folder,suffix,counter in [(100,b'100NIKON',b'NIKON',0),(101,b'101NIKON',b'NIKON',8),(999,b'999ABC12',b'ABC12',9998)]:
    r=m.Run(m.replace(m.Config(),desired_dir=dirnum,counter=counter),folder_name=folder,folder_suffix=suffix)
    assert len(r.data)==m.HEADER_SIZE+m.FULL_SIZE and not r.lockset and not r.allocated
    assert r.get(0x81447584)==counter
    print('PASS',folder,counter+1,'exact path checked at probe and create; no counter change; stack',m.S-r.low_sp,flush=True)
for folder,suffix,d in [(b'100NIKON',b'NIKON',101),(b'100NIKON',b'ABC12',100),(b'100\0IKON',b'\0IKON',100)]:
    r=m.Run(m.replace(m.Config(),desired_dir=d),folder_name=folder,folder_suffix=suffix)
    assert not r.data and 'probe' not in r.events and 'create' not in r.events and not r.lockset
    print('PASS reject folder mismatch or short formatted name',repr(folder),flush=True)
print('ALL PASS')
