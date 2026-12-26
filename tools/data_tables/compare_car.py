import struct, sys
a = open(sys.argv[1], 'rb').read()
b = open(sys.argv[2], 'rb').read()
R = 1648
print("sizes:", len(a), len(b), "records:", len(a) / R, len(b) / R)
for i in range(min(len(a), len(b)) // R):
    ra, rb = a[i*R:(i+1)*R], b[i*R:(i+1)*R]
    if ra != rb:
        d = [j for j in range(R) if ra[j] != rb[j]]
        name = ra[2:52].split(b'\0')[0].decode('latin-1')
        print(i, struct.unpack_from('<H', ra, 0)[0], name, "| bytes differ:", len(d), "| first offsets:", d[:8])
print("done")