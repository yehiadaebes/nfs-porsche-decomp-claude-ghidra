def refpack_literal(raw):
    n=len(raw); out=bytearray([0x10,0xfb]); out+=n.to_bytes(3,'big')
    p=0
    while n-p>=4:
        k=min(112,(n-p)//4*4)   # literal run 4..112 multiple of 4
        out.append(0xe0+((k-4)>>2)); out+=raw[p:p+k]; p+=k
    r=n-p; out.append(0xfc+r); out+=raw[p:p+r]
    return bytes(out)
