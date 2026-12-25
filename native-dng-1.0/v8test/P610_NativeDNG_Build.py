#!/usr/bin/env python3
"""Read-only source inputs. Verify an IN-MEMORY diagnostic layout/container round trip.
Writes a validated experimental candidate only after all checks. No camera I/O.
Usage: python P610_FullRAW_Build.py STOCK.bin ORIGINAL_EXPANDED.bin OUTPUT_NOT_APPROVED.bin
"""
import hashlib,struct,re,sys
from pathlib import Path
import P610_NativeDNG_Emulation as em
from container_codec import decode, encode, parse
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

def sha(b): return hashlib.sha256(b).hexdigest()
def word(b,o):return struct.unpack_from('<I',b,o)[0]
def put(b,o,v):struct.pack_into('<I',b,o,v)

# LZSS dictionary: 4096 zero bytes, cursor 0xfee. Keep original tokens unless
# changed dictionary/target requires literalizing them. Repack flag groups.
def parse_tokens(src,n):
    ring=bytearray(4096); pos=0xfee;i=0;out=bytearray()
    while len(out)<n:
        flags=src[i];i+=1
        for k in range(8):
            if len(out)==n:break
            if flags>>k&1:
                val=src[i];i+=1;raw=bytes([val]);literal=True
                dat=raw
            else:
                raw=src[i:i+2];i+=2;literal=False
                lo,hi=raw; offset=lo|((hi&240)<<4); dat=bytearray()
                for j in range((hi&15)+3):
                    v=ring[(offset+j)&4095];dat.append(v)
                    ring[pos]=v;pos=(pos+1)&4095
            if literal: ring[pos]=val;pos=(pos+1)&4095
            out.extend(dat);assert len(out)<=n
            yield literal,raw,bytes(dat)
    assert bytes(src[i:])==b"\xff",(i,len(src),src[i:].hex())

def decompress(src,n):
    out=bytearray()
    for t in parse_tokens(src,n):out.extend(t[2])
    return bytes(out)

def patch_tokens(src,old,target):
    ring=bytearray(4096);pos=0xfee;count=0;o=0
    packed=bytearray();flags=0;items=bytearray(); k=0
    def emit(lit,raw):
        nonlocal flags,k,items
        if lit:flags|=1<<k
        items.extend(raw);k+=1
        if k==8:
            packed.append(flags);packed.extend(items);flags=0;k=0;items.clear()
    for lit,raw,dat in parse_tokens(src,len(old)):
        assert dat==old[o:o+len(dat)]
        want=target[o:o+len(dat)]
        if lit:
            matches=raw==want
        else:
            lo,hi=raw;offset=lo|((hi&240)<<4)
            # Simulate overlap without altering actual ring before choice.
            matches=True
            for j,v in enumerate(want):
                a=(offset+j)&4095;delta=(a-pos)&4095
                if (want[delta] if delta<j else ring[a])!=v:matches=False;break
        if matches:emit(lit,raw)
        else:
            count+=1
            for v in want:emit(True,bytes([v]))
        for v in want:ring[pos]=v;pos=(pos+1)&4095
        o+=len(dat)
    for v in target[o:]:emit(True,bytes([v]))
    if k:packed.append(flags);packed.extend(items)
    return bytes(packed)+b"\xff",count

def run(stock,expanded,output):
    raw=Path(stock).read_bytes(); original=Path(expanded).read_bytes()
    assert sha(raw)=='0c77d166e3002ad0661b5212762a8de3088f4c234cb91665c0a589687ceba9ed'
    em.p3.verify_rom(original)
    decoded=decode(raw); records,tail=parse(decoded)
    assert encode(decoded)==raw
    m=bytearray(records[0]['payload']); mout=bytes(m)
    # The section names in older reports are shorthand; offsets are decisive.
    assert (word(m,0x10dc),word(m,0x10e0),word(m,0x1204),word(m,0x1208))==(0x2800,0x6bcd40,0x10002800,0x408966)
    assert (word(m,0x10fc),word(m,0x1100),word(m,0x1228),word(m,0x122c))==(0x6bf800,0x604214,0x1040b800,0x2e60ac)
    assert (word(m,0x111c),word(m,0x1120),word(m,0x124c))==(0xcc3a20,0,0x106f2000)
    aoff,boff,limit=0x2800,0x40b800,0x6f2000
    a=m[aoff:aoff+word(m,0x1208)]
    b=m[boff:boff+word(m,0x122c)]
    aa=decompress(a,word(m,0x10e0));bb=decompress(b,word(m,0x1100))
    assert aa==original[:len(aa)]
    print('stock six records and inverse transform PASS; original code section matches retained ROM, exact true length',hex(len(aa)),flush=True)
    # Low vector (raw loaded section) confirms poll ABI; actual semaphore routine in aa.
    assert m[0x6e4:0x6f0]==bytes.fromhex('0020a0e30210a0e1c51700ea') or [(i.mnemonic,i.op_str) for i in Cs(CS_ARCH_ARM,CS_MODE_ARM).disasm(bytes(m[0x6e4:0x6f0]),0x6e4)]==[('mov','r2, #0'),('mov','r1, r2'),('b','#0x6608')]
    assert m[0x198:0x1c0]==em.IRQ_NATIVE # actual stock timer IRQ primitives used in emulation
    code,branch=em.assemble(); swap,name=em.helpers(); assert len(code)<=1504
    insert=em.ENTRY-0x2800; assert aa[insert:insert+4]==original[insert:insert+4]
    at=aa[:insert]+branch+aa[insert+4:]
    assert em.PREFIX_VA==0x2800+len(at)
    extension=em.EXTENSION
    assert len(extension)<=704
    at+=extension
    assert 0x2800+len(at)<=0x6bf800
    pad=em.HOOK-(0x6bf800+len(bb)); assert pad==12
    bt=bb+b'\0'*pad+code; end=0x6bf800+len(bt)
    assert end<=0xcc4000
    ac,ar=patch_tokens(a,aa,at);bc,br=patch_tokens(b,bb,bt)
    assert len(ac)<=boff-aoff and len(bc)<=limit-boff
    assert decompress(ac,len(at))==at and decompress(bc,len(bt))==bt
    assert sum(x!=y for x,y in zip(aa,at))<=4 and aa!=at[:len(aa)]
    assert b==bc[:len(b)] or br==0 # original tokens preserved; last flags group may change
    print('DNG template+helper extension',hex(em.PREFIX_VA),'bytes',len(extension),'end',hex(0x2800+len(at)),flush=True)
    print('hook VA',hex(em.HOOK),'end',hex(end),'bytes',len(code),'uncompressed margin',0xcc4000-end,flush=True)
    print('section 1 packed',len(a),'->',len(ac),'literalized tokens',ar,'margin',boff-aoff-len(ac),flush=True)
    print('section 2 packed',len(b),'->',len(bc),'literalized tokens',br,'margin',limit-boff-len(bc),flush=True)
    # Preserve stock offsets, neighbors and all other main payload bytes, extending
    # the second load extent plus moving its zero-length end marker (as in prior trial).
    m[aoff:aoff+len(ac)]=ac; m[boff:boff+len(bc)]=bc
    put(m,0x10e0,len(at));put(m,0x1208,len(ac));put(m,0x1100,len(bt));put(m,0x122c,len(bc));put(m,0x111c,end)
    spans=[(aoff,aoff+max(len(a),len(ac))),(boff,boff+len(bc)),(0x10e0,0x10e4),(0x1208,0x120c),(0x1100,0x1104),(0x122c,0x1230),(0x111c,0x1120)]
    pos=0
    for lo,hi in sorted(spans):
        assert m[pos:lo]==mout[pos:lo];pos=hi
    assert m[pos:]==mout[pos:]
    h=records[0]['header'];match=re.search(rb'SUM=(\d+)',h);assert match
    new_sum=str(sum(m)&0xffffffff).encode()
    assert len(new_sum)==len(match.group(1))
    h=h[:match.start(1)]+new_sum+h[match.end(1):]
    out=encode(h+bytes(m)+decoded[records[0]['end']:])
    assert len(out)==len(raw)
    check,tail2=parse(decode(out));assert tail2==tail
    assert all(x['header']==y['header'] and x['payload']==y['payload'] for x,y in zip(records[1:],check[1:]))
    mm=check[0]['payload']; assert decompress(mm[aoff:aoff+word(mm,0x1208)],word(mm,0x10e0))==at
    assert decompress(mm[boff:boff+word(mm,0x122c)],word(mm,0x1100))==bt
    print('all six checksums, unchanged five other records, unchanged non-target bytes, exact expanded sections PASS')
    print('source SHA256',sha(raw))
    dest=Path(output); assert not dest.exists() and dest.name.endswith('_NOT_APPROVED.bin')
    with dest.open('xb') as f: f.write(out)
    assert dest.read_bytes()==out
    print('candidate output',dest.name,'size',len(out),'SHA256',sha(out))
    print('candidate hook SHA256',sha(code)); print('candidate first extension SHA256',sha(extension))
if __name__=='__main__':run(*sys.argv[1:4])
