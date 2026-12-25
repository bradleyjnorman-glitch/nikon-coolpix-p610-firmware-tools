def pack(b):
    n=len(b);dp=[(0,b'')]*(n+1)
    for i in range(n-1,-1,-1):
        options=[]
        for l in range(1,min(128,n-i)+1):
            options.append(bytes([l-1])+b[i:i+l]+dp[i+l][1])
        for l in range(1,min(64,n-i)+1):
            if b[i+l-1]!=0:break
            options.append(bytes([0x80+l-1])+dp[i+l][1])
        for d in range(1,min(i,255)+1):
            l=0
            while l<min(66,n-i) and b[i+l]==b[i+l-d]:l+=1
            for k in range(3,l+1):
                options.append(bytes([0xc0+k-3,d])+dp[i+k][1])
        s=min(options,key=len);dp[i]=(len(s),s)
    return dp[0][1]
def unpack(p,n):
    b=bytearray();i=0
    while len(b)<n:
        t=p[i];i+=1
        if t<128:
            l=t+1;b+=p[i:i+l];i+=l
        elif t<192:b+=bytes((t&63)+1)
        else:
            d=p[i];i+=1
            for _ in range((t&63)+3):b.append(b[-d])
    assert len(b)==n
    return bytes(b)
if __name__=='__main__':
 from pathlib import Path
 for f in ['v7/DNG_header_prefix.bin','v8/DNG_header_prefix.bin']:
    b=Path(f).read_bytes();p=pack(b);print(f,len(b),len(p));assert unpack(p,len(b))==b
