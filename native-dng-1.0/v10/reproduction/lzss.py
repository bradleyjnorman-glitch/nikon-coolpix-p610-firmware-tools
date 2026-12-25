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

