import struct, sys
d = open(sys.argv[1], "rb").read()
pe = struct.unpack_from("<I", d, 0x3C)[0]
nsec = struct.unpack_from("<H", d, pe + 6)[0]
opt_size = struct.unpack_from("<H", d, pe + 20)[0]
opt = pe + 24
image_base = struct.unpack_from("<I", d, opt + 28)[0]
sect_align = struct.unpack_from("<I", d, opt + 32)[0]
file_align = struct.unpack_from("<I", d, opt + 36)[0]
image_size = struct.unpack_from("<I", d, opt + 56)[0]
print("image base %08x  section align %#x  file align %#x  image size %#x" % (image_base, sect_align, file_align, image_size))
sec = opt + opt_size
for i in range(nsec):
    o = sec + i * 40
    name = d[o:o+8].rstrip(b"\0").decode("latin-1")
    vsize, va, rawsize, rawptr = struct.unpack_from("<IIII", d, o + 8)
    flags = struct.unpack_from("<I", d, o + 36)[0]
    print("%-8s virtual %08x size %#9x  raw offset %#9x size %#9x  flags %08x  ends at %08x" %
          (name, image_base + va, vsize, rawptr, rawsize, flags, image_base + va + vsize))