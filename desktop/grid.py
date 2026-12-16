"""Tile-space and geographic output grids. Bounds are expressed in the preview's coordinates."""
import math
import numpy as np

def pixel(lon, lat, world):
    return (lon + 180) * world / 360, (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) * world / 2

def latitude(py, world):
    return np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * py / world))))

def offset(px, py, world):
    lon = px / world * 360 - 180
    lat = latitude(py, world)
    x, y = lon - 105, lat - 35
    wave = lambda v, f: np.sin(v * f * np.pi)
    both = (20 * wave(x, 6) + 20 * wave(x, 2)) * 2 / 3
    dlat = (-100 + 2*x + 3*y + .2*y*y + .1*x*y + .2*np.sqrt(abs(x)) + both
            + (20*wave(y,1)+40*wave(y,1/3)+160*wave(y,1/12)+320*wave(y,1/30))*2/3)
    dlon = (300 + x + 2*y + .1*x*x + .1*x*y + .1*np.sqrt(abs(x)) + both
            + (20*wave(x,1)+40*wave(x,1/3)+150*wave(x,1/12)+300*wave(x,1/30))*2/3)
    rad = np.radians(lat)
    e = .006693421622965943
    m = 1 - e*np.sin(rad)**2
    qx,qy = pixel(lon + np.degrees(dlon*np.sqrt(m)/(6378245*np.cos(rad))),
                  lat + np.degrees(dlat*m**1.5/(6378245*(1-e))),world)
    return qx-px,qy-py

class Grid:
    def __init__(self, job):
        west,south,east,north = job['bounds']
        self.world = world = 256 * 2**job['zoom']
        self.left,self.top = pixel(west,north,world)
        right,bottom = pixel(east,south,world)
        self.w,self.h = int(right-self.left),int(bottom-self.top)
        if min(self.w,self.h)<1:
            raise ValueError("选区不足一个像素")
        self.tx0,self.ty0 = math.floor(self.left/256),math.floor(self.top/256)
        self.tx1,self.ty1 = math.ceil(right/256)-1,math.ceil(bottom/256)-1
        self.ox,self.oy,self.width,self.height = self.left,self.top,self.w,self.h
        self.correct = job['correctGcj']
        if self.correct and max(self.w,self.h)>4000000:
            raise ValueError("选区过大，请分区选择或降低级别")
        if self.correct:
            # Invert the same GCJ transform along all four edges.
            xs=np.append(np.arange(0,self.w,16),self.w)
            ys=np.append(np.arange(0,self.h,16),self.h)
            x=self.left+np.concatenate([xs,xs,np.zeros_like(ys),np.full_like(ys,self.w)])
            y=self.top+np.concatenate([np.zeros_like(xs),np.full_like(xs,self.h),ys,ys])
            px,py=x,y
            for _ in range(4):
                dx,dy=offset(px,py,world)
                px,py=x-dx,y-dy
            self.ox,self.oy=math.floor(px.min())-1,math.floor(py.min())-1
            self.width,self.height=math.ceil(px.max())-self.ox+1,math.ceil(py.max())-self.oy+1
        self.west=self.ox*360/world-180
        self.north=latitude(self.oy,world)
        self.dx=360/world
        self.dy=(self.north-latitude(self.oy+self.height,world))/self.height

    def tile_ids(self):
        for y in range(self.ty0,self.ty1+1):
            for x in range(self.tx0,self.tx1+1):
                yield x,y

    def sample(self,col,row,w,h):
        x = self.ox + np.arange(col,col+w)[None,:]+.5
        lat = self.north-(np.arange(row,row+h)[:,None]+.5)*self.dy
        y = pixel(0,lat,self.world)[1]
        if self.correct:
            dx,dy=offset(x,y,self.world)
            x,y=x+dx,y+dy
        # Snap to the cropped image's pixel centers, then into the original XYZ tiles.
        i,j=np.broadcast_arrays(np.floor(x-self.left).astype('int64'),
                                 np.floor(y-self.top).astype('int64'))
        mask=(i>=0)&(j>=0)&(i<self.w)&(j<self.h)
        return i+math.floor(self.left+.5),j+math.floor(self.top+.5),mask
