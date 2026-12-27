import gzip,json
from shapely.geometry import shape,Point
from shapely.ops import transform
from pyproj import Transformer
T=Transformer.from_crs(4326,2154,always_xy=True).transform
P=Point(*T(6.968757,44.091079))
for f in('bat','par'):
  for g in json.load(gzip.open(f+'.json.gz'))['features']:
    s=transform(T,shape(g['geometry']))
    if s.distance(P)<18:
      r=s.minimum_rotated_rectangle; c=list(r.exterior.coords); from math import dist
      print(f,round(s.distance(P),1),'aire',round(s.area,1),'rect',round(dist(c[0],c[1]),2),round(dist(c[1],c[2]),2),g['properties'].get('type'),g['properties'].get('contenance'),[(round(x-P.x,2),round(y-P.y,2)) for x,y in (s.exterior.coords if s.geom_type=='Polygon' else s.geoms[0].exterior.coords)])
