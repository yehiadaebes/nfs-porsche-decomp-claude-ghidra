"""Porsche_evo3.exe -> Porsche_evo4.exe
 * year progression is index-based: year = YEARS[number of completed non-bonus main tournaments]
   (was: look the current year up in a table and take the next entry -> repeated years could never advance)
 * new 18-entry table in the .rdata tail cave, code cave in the PACODE padding, start year (in .data) = 1954."""
import struct,subprocess,sys,os,tempfile
src,dst=sys.argv[1],sys.argv[2]
YEARS=[1954,1959,1962,1967,1972, 1974,1975,1976,1978,1988,1988, 1991,1993,1999,2000,2000,2000,2000]
assert len(YEARS)==18
d=bytearray(open(src,'rb').read())
TAB_VA=0x5CAF10; CAVE_VA=0x5B1B00; HOOK=0x503BBC; BACK=0x503BEE
off=lambda va:va-0x400000
assert set(d[off(TAB_VA):off(TAB_VA)+0x60])=={0}, 'table cave not empty'
assert set(d[off(CAVE_VA):off(CAVE_VA)+0x80])=={0}, 'code cave not empty'
assert d[off(HOOK):off(HOOK)+6]==bytes.fromhex('8b1564b75d00')       # mov edx,[year]
assert d[off(BACK):off(BACK)+6]==bytes.fromhex('8b3564 1e6900'.replace(' ',''))  # mov esi,[691e64]
asm=f"""bits 32
org 0x{CAVE_VA:x}
 mov esi,[0x691e64]
 mov edi,[0x691e58]
 xor ecx,ecx
L: cmp dword [edi+4],0x20c
 jge S
 cmp word [edi+0xe4],2
 je S
 cmp word [edi+0xd3c],0
 je S
 inc ecx
S: add edi,0xd40
 dec esi
 jnz L
 cmp ecx,17
 jbe K
 mov ecx,17
K: mov ecx,[ecx*4+0x{TAB_VA:x}]
 mov [0x5db764],ecx
 jmp 0x{BACK:x}
"""
t=tempfile.mkdtemp(); open(t+'/a.asm','w').write(asm)
subprocess.check_call(['nasm','-f','bin',t+'/a.asm','-o',t+'/a.bin']); code=open(t+'/a.bin','rb').read()
print(len(code),'bytes of code'); assert len(code)<0x80
d[off(CAVE_VA):off(CAVE_VA)+len(code)]=code
struct.pack_into('<18I',d,off(TAB_VA),*YEARS)
rel=CAVE_VA-(HOOK+5)
d[off(HOOK):off(BACK)]=b'\xe9'+struct.pack('<i',rel)+b'\x90'*(BACK-HOOK-5)
assert struct.unpack_from('<I',d,0x1db764)[0]==1950
struct.pack_into('<I',d,0x1db764,YEARS[0])
open(dst,'wb').write(d); print('ok',dst)
