# NFSPU track .crp format (reverse engineered, in progress)

Container (after EA refpack decompress; header 10 FB + 3-byte length):
- Header 16 bytes: tag 'Trak'(u32 "karT"), flags u32, nEntries u32, offs u32.
  - extra = flags>>5  -> number of 16-byte 'Arti' (mesh) records stored right after the header
  - real resource table starts at offs*16 + extra*16, nEntries x 16 bytes
- Resource entry: tag(4) flags(4; bit1 = offset is relative to the entry itself) a(4) off(4); data = entry_pos+off
- Tags: 'CmAn' camera anims, 'Desc' object library paths (I:\NFS5Tracks\ModelLibrary\...), 'RMth' render methods,
  'SimD' / 'SimT' sim data, 'mt' materials (tag = index + 'tm'), 'sn' string/name table, 'Vis ' (some tracks)
- 'Arti' (itrA) record = one mesh: a list of items (tag, flags, count, offset-relative-to-item):
  'Base'(transform/bounds), 'Name'(string in 'sn'), then per LOD 0..3:  fd, pr, vu, tv streams
  - tv = vertex positions, 16 bytes (x,y,z,w=1) float32 (LOD0)
  - vu = per-vertex grid coordinates (float u,v) 8 bytes (LOD0); 6 bytes in lower LODs
  - fd = 4 byte records (0xffffffff in road chunks), 3 bytes in lower LODs
  - pr = polygon stream (header + 3-byte records) - NOT yet decoded
- Mesh names: road = 'RD0000C (1 PRIMARY)' (36 in skidpad, 224 in canyon); terrain 'CNK0056L (1 SKIDPADINNER_SECONDARY LOD0)';
  scenery 'MESH###', 'tree..', 'TIREWALL..'; objects (Smackable etc.)
- Road chunk example: 9 x 3 vertex grid (27 verts), 32 triangles.
Side files per track: .edg (collision segments), .map, .jnc, .key (forward/backwards), .env, .fsh (textures), .dtx,
 _fstart/_bstart/_audio/_cameras .scn, Cops\*.cop.
