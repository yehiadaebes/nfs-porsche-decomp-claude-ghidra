def unrefpack(b):
    flags=b[0]<<8|b[1]; assert (flags&0x3eff)==0x10fb,hex(flags)
    p=2
    if flags&0x8000: p+=4  # compressed size present? (only in some)
    if flags&0x100:
        ulen=int.from_bytes(b[p:p+4],'big'); p+=4
    else:
        ulen=int.from_bytes(b[p:p+3],'big'); p+=3
    out=bytearray()
    while p<len(b):
        c=b[p]; p+=1
        if c<0x80:
            c2=b[p]; p+=1
            nl=c&3; 
            out+=b[p:p+nl]; p+=nl
            n=((c&0x1c)>>2)+3; off=((c&0x60)<<3)+c2+1
            for _ in range(n): out.append(out[-off])
        elif c<0xc0:
            c2=b[p];c3=b[p+1];p+=2
            nl=c2>>6
            out+=b[p:p+nl]; p+=nl
            n=(c&0x3f)+4; off=((c2&0x3f)<<8)+c3+1
            for _ in range(n): out.append(out[-off])
        elif c<0xe0:
            c2=b[p];c3=b[p+1];c4=b[p+2];p+=3
            nl=c&3
            out+=b[p:p+nl]; p+=nl
            n=((c&0x0c)<<6)+c4+5; off=((c&0x10)<<12)+(c2<<8)+c3+1
            for _ in range(n): out.append(out[-off])
        elif c<0xfc:
            nl=((c&0x1f)<<2)+4
            out+=b[p:p+nl]; p+=nl
        else:
            nl=c&3
            out+=b[p:p+nl]; p+=nl
            break
    return bytes(out),ulen
if __name__=='__main__':
    import sys
    d=open(sys.argv[1],'rb').read()
    o,u=unrefpack(d); print(len(o),u)
    open(sys.argv[2],'wb').write(o)
