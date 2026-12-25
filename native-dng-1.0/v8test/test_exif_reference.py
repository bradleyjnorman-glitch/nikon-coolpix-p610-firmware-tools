"""Generate two synthetic EXIF segments and validate all five values and original Bayer data."""
import struct,sys
from pathlib import Path
from P610_EXIF_reference import jpeg_exif,encode_dng,tiff_fields,EXIF_FIELDS
d=Path(sys.argv[1]).read_bytes()
expect={0x829a:struct.pack('<II',1,125),0x829d:struct.pack('<II',33,10),0x8827:struct.pack('<H',400),0x9003:b'2026:12:23 10:15:29\0',0x920a:struct.pack('<II',43,10)}
for e,magic in [('<',b'II'),('>',b'MM')]:
    t=bytearray(magic+struct.pack(e+'HI',42,8))
    t+=struct.pack(e+'H',1)+struct.pack(e+'HHII',34665,4,1,26)+b'\0'*4
    assert len(t)==26
    t+=struct.pack(e+'H',5)+b'\0'*(5*12+4)
    for i,(tag,b) in enumerate(sorted(expect.items())):
        typ,cnt=EXIF_FIELDS[tag];p=28+12*i
        struct.pack_into(e+'HHI',t,p,tag,typ,cnt)
        if typ==5:b=struct.pack(e+'II',*struct.unpack('<II',b))
        if typ==3:b=struct.pack(e+'H',*struct.unpack('<H',b))
        if len(b)<=4:t[p+8:p+12]=b.ljust(4,b'\0')
        else:struct.pack_into(e+'I',t,p+8,len(t));t+=b
    jpg=b'\xff\xd8\xff\xe1'+struct.pack('>H',len(t)+8)+b'Exif\0\0'+t+b'\xff\xd9'
    assert jpeg_exif(jpg)==expect
    out=encode_dng(d,jpeg_exif(jpg))
    assert out[1024:]==d[1024:]
    h=out[:1024];ifd=tiff_fields(h,struct.unpack_from('<I',h,4)[0],'<')
    tags=tiff_fields(h,struct.unpack('<I',ifd[34665][2])[0],'<')
    for tag,b in expect.items():
        typ,cnt,buf=tags[tag];assert (typ,cnt)==EXIF_FIELDS[tag]
        if len(b)>4:
            offset=struct.unpack('<I',buf)[0];assert h[offset:offset+len(b)]==b
        else:assert buf[:len(b)]==b
print('PASS: both JPEG TIFF byte orders; five exact metadata tags; physical DNG Bayer payload unchanged')
