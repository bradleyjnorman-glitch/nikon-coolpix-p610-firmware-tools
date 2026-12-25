#!/usr/bin/env python3
"""Offline reference for the five desired standard EXIF tags. Not camera firmware.
Uses ORIGINAL matching JPEG only; refuses missing/invalid tags and name mismatch.
Never rewrites source, raw payload, calibration, crop or orientation.
Usage: python P610_EXIF_reference.py DSCNxxxx.DNG DSCNxxxx.JPG output.DNG
"""
import struct, sys
from pathlib import Path

EXIF_FIELDS={0x829a:(5,1),0x829d:(5,1),0x8827:(3,1),0x9003:(2,20),0x920a:(5,1)}
SIZE={2:1,3:2,4:4,5:8}
RAW_END=1024+24067920
def tiff_fields(tif,offset,endian):
    if offset<8 or offset+2>len(tif):raise ValueError('bad IFD offset')
    n=struct.unpack_from(endian+'H',tif,offset)[0]
    if n>1024 or offset+2+12*n+4>len(tif):raise ValueError('bad IFD size')
    d={}
    for i in range(n):
        p=offset+2+12*i
        tag,typ,count=struct.unpack_from(endian+'HHI',tif,p)
        if tag in d:raise ValueError('duplicate tag')
        d[tag]=(typ,count,tif[p+8:p+12])
    return d
def jpeg_exif(jpeg):
    if jpeg[:2]!=b'\xff\xd8':raise ValueError('not original JPEG')
    p=2
    while p+4<=len(jpeg):
        if jpeg[p]!=255:raise ValueError('bad marker')
        p+=1
        while p<len(jpeg) and jpeg[p]==255:p+=1
        if p>=len(jpeg):break
        marker=jpeg[p];p+=1
        if marker in (0xda,0xd9):break
        n=struct.unpack_from('>H',jpeg,p)[0]
        if n<2 or p+n>len(jpeg):raise ValueError('invalid segment')
        if marker==0xe1 and jpeg[p+2:p+8]==b'Exif\0\0':
            tif=jpeg[p+8:p+n]; break
        p+=n
    else:raise ValueError('missing EXIF')
    if 'tif' not in locals():raise ValueError('missing EXIF')
    endian={b'II':'<',b'MM':'>'}.get(tif[:2])
    if not endian or struct.unpack_from(endian+'H',tif,2)[0]!=42:raise ValueError('bad TIFF')
    ifd=tiff_fields(tif,struct.unpack_from(endian+'I',tif,4)[0],endian)
    typ,cnt,buf=ifd[34665]
    if (typ,cnt)!=(4,1):raise ValueError('bad EXIF pointer')
    exif=tiff_fields(tif,struct.unpack(endian+'I',buf)[0],endian)
    fields={}
    for tag,(typ,cnt) in EXIF_FIELDS.items():
        t,c,b=exif[tag]
        if (t,c)!=(typ,cnt):raise ValueError(f'wrong type/count {tag:#x}')
        size=SIZE[t]*c
        if size>4:
            o=struct.unpack(endian+'I',b)[0]
            if o<8 or o+size>len(tif):raise ValueError('bad value offset')
            b=tif[o:o+size]
        else:b=b[:size]
        if typ==5:
            a,b=struct.unpack(endian+'II',b)
            if not a or not b:raise ValueError('zero rational')
            fields[tag]=struct.pack('<II',a,b)
        elif typ==3:
            i=struct.unpack(endian+'H',b)[0]
            if not i:raise ValueError('ISO zero')
            fields[tag]=struct.pack('<H',i)
        else:
            import datetime
            if b[-1:]!=b'\0':raise ValueError('bad date')
            datetime.datetime.strptime(b[:-1].decode('ascii'),'%Y:%m:%d %H:%M:%S')
            fields[tag]=b
    return fields
def encode_dng(dng,fields):
    if len(dng) not in (RAW_END,RAW_END+16):raise ValueError('not complete P610 DNG')
    prefix=Path(__file__).with_name('DNG_header_prefix.bin').read_bytes()
    if dng[:len(prefix)]!=prefix:raise ValueError('not matching native P610 header')
    h=bytearray(dng[:1024])
    if any(h[544:]):raise ValueError('reserved region is not empty')
    n=struct.unpack_from('<H',h,8)[0]
    entries=[struct.unpack_from('<HHII',h,10+12*i) for i in range(n)]
    # Preserve all original out-of-line values (offsets are TIFF-relative).
    new_ifd=544
    exif_ifd=new_ifd+2+12*(n+1)+4
    entries.append((34665,4,1,exif_ifd));entries.sort()
    struct.pack_into('<I',h,4,new_ifd)
    struct.pack_into('<H',h,new_ifd,len(entries))
    for i,e in enumerate(entries):struct.pack_into('<HHII',h,new_ifd+2+12*i,*e)
    o=exif_ifd+2+12*len(fields)+4
    struct.pack_into('<H',h,exif_ifd,len(fields))
    for i,(tag,b) in enumerate(sorted(fields.items())):
        typ,cnt=EXIF_FIELDS[tag]
        pos=exif_ifd+2+12*i
        struct.pack_into('<HHI',h,pos,tag,typ,cnt)
        if len(b)<=4:h[pos+8:pos+12]=b.ljust(4,b'\0')
        else:
            if o+len(b)>1024:raise ValueError('header overflow')
            struct.pack_into('<I',h,pos+8,o);h[o:o+len(b)]=b;o+=len(b)
    assert o<=1024
    out=bytes(h)+dng[1024:]
    assert out[1024:]==dng[1024:]
    return out
if __name__=='__main__':
    if len(sys.argv)!=4:sys.exit(__doc__)
    d,j,o=map(Path,sys.argv[1:])
    if d.stem.casefold()!=j.stem.casefold():raise ValueError('paired original JPEG filename must match DNG')
    result=encode_dng(d.read_bytes(),jpeg_exif(j.read_bytes()))
    with o.open('xb') as f:f.write(result)
    print('Written new DNG, Bayer payload unchanged. Metadata sourced from matching JPEG.')
