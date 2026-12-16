"""Streaming tiled RGBA GeoTIFF. Offsets are finalized after all blocks are written."""
import struct
import zlib

def spatial_tags(epsg):
    # ArcGIS Desktop 10.2 needs the datum and ellipsoid in addition to the zone code.
    projected = epsg in (4526,4547)
    if not projected and epsg != 4490:
        return [(34735,3,[1,1,0,3,1024,0,1,2,1025,0,1,1,2048,0,1,4326])]
    name = 'CGCS2000_3_Degree_GK_Zone_38' if epsg==4526 else 'CGCS2000_3_Degree_GK_CM_114E'
    pcs = f'PCS Name = {name}|' if projected else ''
    gcs = 'GCS Name = GCS_China_Geodetic_Coordinate_System_2000|Datum = China_2000|Ellipsoid = CGCS2000|Primem = Greenwich||'
    keys = [1,1,0,0,1024,0,1,1 if projected else 2,1025,0,1,1]
    if projected:
        keys.extend([1026,34737,len(pcs),0])
    keys.extend([2048,0,1,4490,2049,34737,len(gcs),len(pcs),2050,0,1,32767,
                 2054,0,1,9102,2056,0,1,32767,2057,34736,1,6,2059,34736,1,7,2061,34736,1,8])
    if projected:
        keys.extend([3072,0,1,epsg,3074,0,1,32767,3075,0,1,1,3076,0,1,9001,
                     3080,34736,1,2,3081,34736,1,1,3082,34736,1,4,3083,34736,1,5,3092,34736,1,3])
    keys[3] = len(keys)//4-1
    params = [0,0,114,1,38500000 if epsg==4526 else 500000,0,6378137,298.257222101,0]
    return [(34735,3,keys),(34736,12,params),(34737,2,list((pcs+gcs).encode())+[0])]

class TiffWriter:
    def __init__(self, stream, grid):
        self.fp,self.grid=stream,grid
        self.offsets,self.counts=[],[]
        self.big=((grid.width+255)//256)*((grid.height+255)//256)*262400 >= 2**32-1048576
        self.ptr='Q' if self.big else 'I'
        stream.write(b'II'+(struct.pack('<HHHQ',43,8,0,0) if self.big else struct.pack('<HI',42,0)))

    def append(self, block):
        data=zlib.compress(memoryview(block),3)
        self.offsets.append(self.fp.tell())
        self.counts.append(len(data))
        self.fp.write(data)

    def finish(self):
        f,g=self.fp,self.grid
        expected=((g.width+255)//256)*((g.height+255)//256)
        if len(self.offsets)!=expected:
            raise ValueError("输出块不完整")
        off_type=16 if self.big else 4
        epsg = getattr(g,'epsg',4326)
        entries=[(256,4,[g.width]),(257,4,[g.height]),(258,3,[8]*4),(259,3,[8]),
                 (262,3,[2]),(277,3,[4]),(284,3,[1]),(322,4,[256]),(323,4,[256]),
                 (324,off_type,self.offsets),(325,off_type,self.counts),(338,3,[2]),
                 (33550,12,[g.dx,g.dy,0]),(33922,12,[0,0,0,g.west,g.north,0])] + spatial_tags(epsg)
        field=8 if self.big else 4
        directory=bytearray(struct.pack('<Q' if self.big else '<H',len(entries)))
        for tag,kind,values in entries:
            fmt={2:'B',3:'H',4:'I',12:'d',16:'Q'}[kind]
            raw=struct.pack('<'+str(len(values))+fmt,*values)
            if len(raw)>field:
                f.write(bytes(-f.tell()%8))
                addr=f.tell()
                f.write(raw)
                raw=struct.pack('<'+self.ptr,addr)
            directory.extend(struct.pack('<HH'+self.ptr,tag,kind,len(values))+raw.ljust(field,b'\0'))
        f.write(bytes(-f.tell()%8))
        addr=f.tell()
        f.write(directory+bytes(field))
        f.seek(8 if self.big else 4)
        f.write(struct.pack('<'+self.ptr,addr))
