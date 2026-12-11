"""METPV-20 GPS acquisition candidate; Python 3.10+, standard library."""
import argparse, csv, io, math, json, os, hashlib
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlencode
from dataclasses import dataclass, asdict
try:
    from .generate_pv_profiles import parse_pair, build_profiles, profile_rows
except ImportError:
    from generate_pv_profiles import parse_pair, build_profiles, profile_rows

# Default deny; a review build carries a marker that also denies environment opt-in.
def live_enabled():
    return (os.getenv('SMARTSOLAR_NEDO_LIVE','') == '1' and
            not (Path(__file__).resolve().parents[1]/'REVIEW_BUILD.json').exists())

BASE = 'https://domessolar.infop.nedo.go.jp/appww/'
@dataclass(frozen=True)
class Station:
    id: str
    name: str
    latitude: float
    longitude: float
    elevation: float

def fetch(url):
    if not live_enabled(): raise PermissionError("自動取得無効 / Live NEDO acquisition disabled")
    with urlopen(Request(url, headers={'User-Agent':'METPV-profile-tool/0.1'}), timeout=30) as response:
        data = response.read(5_000_001)
    if len(data)>5_000_000: raise ValueError('Response too large')
    return data

def parse_stations(data):
    for encoding in ('utf-8-sig','cp932'):
        try: text=data.decode(encoding); break
        except UnicodeDecodeError: continue
    else: raise ValueError('Unknown station encoding')
    stations=[]
    for row in csv.reader(io.StringIO(text)):
        if not row: continue
        sid,name,area,lat,lon,elev=row
        if not sid.isdigit(): raise ValueError('Invalid station list')
        station=Station(sid,name,float(lat),float(lon),float(elev))
        if not name.strip() or not all(map(math.isfinite,(station.latitude,station.longitude,station.elevation))) or not (-90<=station.latitude<=90 and -180<=station.longitude<=180): raise ValueError('Invalid station coordinates')
        stations.append(station)
    if not stations or len({s.id for s in stations})!=len(stations): raise ValueError('Invalid station catalog')
    return stations

def nearest_stations(latitude, longitude, stations, count=3):
    if not (-90<=latitude<=90 and -180<=longitude<=180): raise ValueError('Invalid GPS coordinates')
    def distance(s):
        a,b=map(math.radians,(latitude,s.latitude)); d=math.radians(s.longitude-longitude)
        h=math.sin((b-a)/2)**2+math.cos(a)*math.cos(b)*math.sin(d/2)**2
        return 6371.0088*2*math.asin(math.sqrt(min(1,h)))
    return sorted(((s,distance(s)) for s in stations),key=lambda x:x[1])[:count]

def download_pair(station, inclination=30, azimuth=0, *, fetcher=fetch):
    if not isinstance(inclination,int) or not 0<=inclination<=90: raise ValueError('Inclination must be integer 0–90')
    if not isinstance(azimuth,int) or not 0<=azimuth<360: raise ValueError('NEDO azimuth must be integer 0–359')
    p=dict(f=0,kk=5,p=station.id,y=0,mode=0)
    h=fetcher(BASE+'cgi-bin/download.cgi?'+urlencode(p))
    p.update(mode=1,deg1=inclination,deg2=azimuth,dt=2,ds=1)
    r=fetcher(BASE+'cgi-bin/download.cgi?'+urlencode(p))
    for data,n in ((h,3651),(r,366)):
        if len(data.splitlines())!=n or not data.startswith(station.id.encode()+b','): raise ValueError('Unexpected NEDO annual CSV response')
    return h,r

def generate_location_profile(latitude, longitude, inclination=30, azimuth=0, *, method='B', year=2021, stations=None, station_id=None, max_distance_km=100, fetcher=fetch, capture=None):
    if not (-90<=latitude<=90 and -180<=longitude<=180): raise ValueError('Invalid GPS coordinates')
    if type(inclination) is not int or not 0<=inclination<=90: raise ValueError('Inclination must be integer 0–90')
    if type(azimuth) is not int or not 0<=azimuth<360: raise ValueError('NEDO azimuth must be integer 0–359')
    if method not in ('A','B'): raise ValueError('Method must be A or B')
    if stations is None: stations=parse_stations(fetcher(BASE+'data/amedas_point.txt'))
    candidates=nearest_stations(latitude,longitude,stations,len(stations))
    selected=next(((s,d) for s,d in candidates if station_id is None or s.id==station_id),None)
    if selected is None: raise ValueError('Station not found')
    s,d=selected
    if d>max_distance_km: raise ValueError(f'Station {s.name} is {d:.1f} km away; review site suitability')
    h,r=download_pair(s,inclination,azimuth,fetcher=fetcher)
    name=h.splitlines()[0].decode('cp932').split(',')[1].strip().upper()
    meta,poa,ghi,temp=parse_pair(io.BytesIO(h),io.BytesIO(r),name,azimuth=azimuth,inclination=inclination)
    a,b,factors=build_profiles(poa,temp)
    rows=[dict(zip(('month','day','hour','minute','pv_weight'),row)) for row in profile_rows(a if method=='A' else b,year)]
    report=dict(station=asdict(s),distance_km=d,inclination=inclination,azimuth=azimuth,method=method,year=year,representative_year='average',rows=len(rows),weight_sum=math.fsum(x['pv_weight'] for x in rows),poa_kwh_m2=math.fsum(poa),monthly_factors=factors,source_sha256={'weather':hashlib.sha256(h).hexdigest(),'tilted':hashlib.sha256(r).hexdigest()},source_station_name=name)
    if capture is not None:capture(h,r,poa,ghi,temp,factors)
    return rows,report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lat',type=float,required=True); p.add_argument('--lon',type=float,required=True)
    p.add_argument('--tilt',type=int,default=30); p.add_argument('--azimuth',type=int,default=0)
    p.add_argument('--method',choices=['A','B'],default='B'); p.add_argument('--year',type=int,default=2021)
    p.add_argument('--station'); p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); rows,report=generate_location_profile(a.lat,a.lon,a.tilt,a.azimuth,method=a.method,year=a.year,station_id=a.station)
    with a.out.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
