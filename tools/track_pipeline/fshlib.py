import struct
from PIL import Image
def parse(b):
    n=struct.unpack_from('<I',b,8)[0]; out=[]
    for i in range(n):
        nm=b[16+8*i:20+8*i]; off=struct.unpack_from('<I',b,20+8*i)[0]
        code=b[off]; w,h=struct.unpack_from('<HH',b,off+4)
        out.append(dict(name=nm.decode('latin1'),off=off,code=code,w=w,h=h))
    return out
def img(b,e):
    off=e['off'];w,h=e['w'],e['h'];code=e['code']&0x7f
    if code==125:
        d=b[off+16:off+16+w*h*4]; return Image.frombuffer('RGBA',(w,h),d,'raw','BGRA',0,1)
    if code==120:
        d=b[off+16:off+16+w*h*2]; im=Image.new('RGB',(w,h)); px=im.load()
        for y in range(h):
            for x in range(w):
                v=struct.unpack_from('<H',d,2*(y*w+x))[0]; px[x,y]=(((v>>11)&31)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
        return im.convert('RGBA')
    return None
