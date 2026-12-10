"""METPV-20 annual CSV preprocessing, v0.2. Python 3.10+, standard library only."""
import argparse, calendar, csv, math, json, hashlib, io
from pathlib import Path
from datetime import date, timedelta
from collections import defaultdict

REGIONS = {'hokkaido':('Hokkaido','ASAHIKAWA'), 'tohoku':('Tohoku','MORIOKA'), 'kanto':('Saitama','SAITAMA'), 'chubu':('Chubu','NAGOYA'), 'hokuriku':('Hokuriku','KANAZAWA'), 'kansai':('Kansai','KYOTO'), 'chugoku':('Chugoku','HIROSHIMA'), 'shikoku':('Shikoku','KOCHI'), 'kyushu':('Kyushu','KUMAMOTO'), 'okinawa':('Naha','NAHA')}
DAYS=[(d.month,d.day) for i in range(365) for d in [date(2021,1,1)+timedelta(days=i)]]

def read_csv(path):
    if hasattr(path, 'read'):
        rows=list(csv.reader(io.StringIO(path.read().decode('cp932'))))
    else:
        with path.open(encoding='cp932',newline='') as f:
            rows=list(csv.reader(f))
    if not rows: raise ValueError('Empty METPV file')
    return rows[0], rows[1:]

def number(x):
    v=float(x)
    if not math.isfinite(v) or v in (8888,9999,-9999,-8888): raise ValueError(f'Invalid hourly value {x}')
    return v

def parse_pair(weather, tilted, station, *, azimuth=0, inclination=30):
    h, rows=read_csv(weather); r, tr=read_csv(tilted)
    if h!=r or h[1].strip().upper()!=station: raise ValueError(f'Expected {station}; found {h[1]} / {r[1]}')
    if len(rows)!=3650 or len(tr)!=365: raise ValueError('Unexpected annual row count')
    data={}
    for row in rows:
        element,m,d,y=map(lambda x:int(float(x)),row[:4]); key=(element,m,d)
        if key in data: raise ValueError(f'Duplicate {key}')
        data[key]=(y,row[4:28])
    if set(data)!={(e,m,d) for e in range(1,11) for m,d in DAYS}: raise ValueError('Invalid weather calendar')
    poa=[]; temp=[]; ghi=[]; seen=set()
    for row in tr:
        az,tilt,m,d,y=map(int,row[:5]); key=(m,d)
        if (az,tilt)!=(azimuth,inclination) or key in seen: raise ValueError('Invalid orientation or duplicate date')
        seen.add(key)
        if key!=DAYS[len(seen)-1]: raise ValueError('Unexpected tilted date order')
        for e in (1,5,7):
            if data[e,m,d][0]!=y: raise ValueError(f'Source year mismatch {key}, element {e}')
        vals=[number(x) for x in row[5:29]]; g=[number(x) for x in data[1,m,d][1]]; t=[number(x)/10 for x in data[5,m,d][1]]
        wind=[number(x)/10 for x in data[7,m,d][1]]
        if any(len(x)!=24 for x in (vals,g,t,wind)) or min(vals+g+wind)<0 or min(t)<-60 or max(t)>60: raise ValueError(f'Invalid hourly data {key}')
        if abs(sum(vals)-float(row[31]))>0.01: raise ValueError(f'Tilted daily total mismatch {key}')
        poa.extend(v/360 for v in vals); ghi.extend(v/360 for v in g); temp.extend(t)
    return h,poa,ghi,temp

def split_hourly(values):
    out=[]
    for i,e in enumerate(values):
        p=values[i-1] if i else 0; n=values[i+1] if i+1<len(values) else 0
        a=e*(2*p+n)/(3*(p+n)) if p+n else e/2
        out.extend((a,e-a))
    return out

def normalize(values):
    total=math.fsum(values)
    if total<=0 or min(values)<0: raise ValueError('Invalid profile energy')
    return [v/total for v in values]

def build_profiles(poa,temp,gamma=-0.0035,delta_t=18.4):
    a=split_hourly(poa)
    monthly=defaultdict(list)
    for i,t in enumerate(temp): monthly[DAYS[i//24][0]].append(t)
    factors={m:1+gamma*(math.fsum(v)/len(v)+delta_t-25) for m,v in monthly.items()}
    if min(factors.values())<=0: raise ValueError('Invalid temperature factor')
    b=[e*factors[DAYS[i//48][0]] for i,e in enumerate(a)]
    if not math.isclose(math.fsum(a),math.fsum(poa),abs_tol=1e-9): raise ValueError('Energy not conserved')
    return normalize(a),normalize(b),factors

def profile_rows(weights,year=2021):
    if len(weights)!=17520: raise ValueError('Expected 17520 weights')
    rows=[(m,d,h//2,(h%2)*30,weights[i*48+h]) for i,(m,d) in enumerate(DAYS) for h in range(48)]
    if calendar.isleap(year):
        idx=DAYS.index((2,28))*48
        extra=[(2,29,h//2,h%2*30,(weights[idx+h]+weights[idx+48+h])/2) for h in range(48)]
        rows[idx+48:idx+48]=extra
        w=normalize([r[4] for r in rows]); rows=[(*r[:4],v) for r,v in zip(rows,w)]
    return rows

def write_profile(path,weights):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['month','day','hour','minute','pv_weight']); w.writerows(profile_rows(weights))

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--raw',type=Path,required=True); p.add_argument('--out',type=Path,required=True); args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True); report=[]
    if any(args.out.iterdir()): raise SystemExit("Output directory must be empty to avoid stale profiles")
    for region,(folder,station) in REGIONS.items():
        try:
            base=args.raw/folder
            if not base.exists(): base=args.raw/region
            h,=base.glob('hm*year.csv'); r,=base.glob('rm*year_d000s30.csv')
            meta,poa,ghi,temp=parse_pair(h,r,station); a,b,factors=build_profiles(poa,temp)
            for method,weights in [('method_a',a),('method_b',b)]: write_profile(args.out/method/f'{region}.csv',weights)
            report.append(dict(region=region,station=meta[1],station_id=meta[0],status='OK',ghi_kwh_m2=math.fsum(ghi),poa_kwh_m2=math.fsum(poa),rows=len(a),sum_a=math.fsum(a),sum_b=math.fsum(b),monthly_factors=factors,monthly_share_a=[math.fsum(v for i,v in enumerate(a) if DAYS[i//48][0]==m) for m in range(1,13)],monthly_share_b=[math.fsum(v for i,v in enumerate(b) if DAYS[i//48][0]==m) for m in range(1,13)],source_sha256={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (h,r)}))
        except (ValueError,OSError) as e:
            report.append(dict(region=region,status='ERROR',error=str(e)))
        print(region,report[-1]['status'],report[-1].get('error',''))
    (args.out/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return int(any(r['status']!='OK' for r in report))

if __name__=='__main__': raise SystemExit(main())
