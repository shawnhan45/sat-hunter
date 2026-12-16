"""Output coordinates and sheet boundaries share one global pixel grid."""
from dataclasses import dataclass
import math
import numpy as np
from pyproj import Transformer
import shapely
from shapely.geometry import shape as shapely_shape
from grid import pixel, offset

@dataclass
class Sheet:
    col: int
    row: int
    west: float
    north: float
    width: int
    height: int
    dx: float
    dy: float
    epsg: int

class Layout:
    def __init__(self, grid, job, epsg, size):
        if epsg not in (4326,4490,4526,4547):
            raise ValueError("不支持此输出坐标系")
        self.grid = grid
        self.epsg = epsg
        self.area = None
        if 'outline' in job:
            raw = job['outline']
            geom = shapely.from_wkb(bytes.fromhex(raw)) if isinstance(raw, str) else shapely_shape(raw)
            if not geom.is_valid:
                geom = shapely.make_valid(geom)
            self.area = geom
        if self.area is not None:
            shapely.prepare(self.area)
            bounds = self.area.bounds
        else:
            bounds = (grid.west, grid.north-grid.height*grid.dy,
                      grid.west+grid.width*grid.dx, grid.north)
        self.west, south, east, self.north = bounds
        self.inverse = None
        self.dx, self.dy = grid.dx, grid.dy
        if epsg not in (4326,4490):
            if epsg in (4526,4547) and not (112 <= self.west < east <= 116):
                raise ValueError('选区偏离 114° 中央经线，请核对投影带')
            forward = Transformer.from_crs(4326, epsg, always_xy=True)
            self.inverse = Transformer.from_crs(epsg,4326,always_xy=True)
            factor = math.cos(math.radians((south+self.north)/2))
            self.dx = self.dy = 2*math.pi*6378137*factor/grid.world
            self.west,south,east,self.north = forward.transform_bounds(*bounds, densify_pts=100)
        self.width = math.ceil((east-self.west)/self.dx)
        self.height = math.ceil((self.north-south)/self.dy)
        if not self.inverse and self.area is None:
            self.width, self.height = grid.width, grid.height
        self.size = size or max(self.width, self.height)
        self.count = math.ceil(self.width/self.size)*math.ceil(self.height/self.size)
        self.blocks = math.ceil(self.width/256)*math.ceil(self.height/256)

    def sheets(self):
        for row in range(0,self.height,self.size):
            for col in range(0,self.width,self.size):
                yield Sheet(col,row,self.west+col*self.dx,self.north-row*self.dy,
                            min(self.size,self.width-col),min(self.size,self.height-row),
                            self.dx,self.dy,self.epsg)

    def sample(self,col,row,w,h):
        g = self.grid
        if self.area is None and self.inverse is None:
            return g.sample(col,row,w,h)
        lon = self.west+(np.arange(col,col+w)+.5)*self.dx
        lat = self.north-(np.arange(row,row+h)+.5)*self.dy
        lon,lat = np.meshgrid(lon,lat)
        if self.inverse:
            lon,lat = self.inverse.transform(lon,lat)
        x,y = pixel(lon,lat,g.world)
        if g.correct:
            dx,dy = offset(x,y,g.world)
            x,y = x+dx,y+dy
        mask = (x>=g.left)&(y>=g.top)&(x<g.left+g.w)&(y<g.top+g.h)
        if self.area is not None:
            mask &= shapely.intersects_xy(self.area,lon,lat)
        return np.floor(x).astype('int64'),np.floor(y).astype('int64'),mask
