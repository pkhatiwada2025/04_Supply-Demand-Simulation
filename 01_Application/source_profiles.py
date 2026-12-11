"""Independent input adapters. No dispatch logic; no persistent customer uploads."""
from pathlib import Path
from io import BytesIO, StringIO
import hashlib, json, math, csv
import numpy as np
import pandas as pd
from profiles import annual_index, scale_weights
from demand_patterns import facility_weights
from tools import generate_pv_profiles as nedo
from tools.process_demand_data import process_file

ROOT=Path(__file__).resolve().parent
REGION_NAMES=dict(zip(['北海道','東北','関東','中部','北陸','関西','中国','四国','九州','沖縄'],nedo.REGIONS))
CAL=['month','day','hour','minute']
FILE_METHODS={'pv':{'weights','irradiation','actual','normalized','hourly','nedo_raw'},'demand':{'normalized','actual','raw'},'chp':{'profile'}}
SCALABLE={'pv':{'math','regional','gps','weights','irradiation','nedo_raw'},'demand':{'daytime','constant','facility','normalized'},'chp':{'annual'}}
MAX_BYTES=20*1024*1024

def digest(upload):
    return hashlib.sha256(upload[1]).hexdigest()

def get_file(files,key):
    if key not in files:raise ValueError(f'{key}: ファイル未選択 / Select required file.')
    name,raw=files[key]
    if len(raw)>MAX_BYTES:raise ValueError('ファイル上限20 MB / File exceeds 20 MB.')
    return name,raw

def read_table(file):
    name,raw=file
    if name.lower().endswith('.xlsx'):
        with pd.ExcelFile(BytesIO(raw),engine='openpyxl') as book:
            return book.parse('Input_Data' if 'Input_Data' in book.sheet_names else book.sheet_names[0])
    if not name.lower().endswith('.csv'):raise ValueError('CSV または XLSX / Use CSV or XLSX.')
    try:return pd.read_csv(BytesIO(raw),encoding='utf-8-sig')
    except UnicodeDecodeError:return pd.read_csv(BytesIO(raw),encoding='cp932')

def numeric(x,k):
    if k not in x:raise ValueError(f'必須列 / Required column: {k}')
    v=pd.to_numeric(x[k],errors='raise').to_numpy(dtype=float)
    if not len(v) or not np.isfinite(v).all() or (v<0).any():raise ValueError(f'{k}: 欠損・負値・非有限値 / Missing, negative or nonfinite value.')
    return v

def calendar_keys(idx):
    return list(zip(idx.month,idx.day,idx.hour,idx.minute))

def strict_calendar(x,idx):
    if not all(k in x for k in CAL):raise ValueError('必須列 / Required: '+', '.join(CAL))
    vals=np.column_stack([numeric(x,k) for k in CAL])
    if not np.equal(vals,vals.astype(int)).all() or list(map(tuple,vals.astype(int)))!=calendar_keys(idx):
        raise ValueError('暦・時刻順序・件数不一致 / Calendar, time order or row count mismatch.')

def weights_on_year(x,idx,k):
    # Calendar weights can be non-leap references, or exact target calendar.
    v=numeric(x,k)
    if len(v)==17520:
        strict_calendar(x,annual_index(2021))
        if len(idx)==17568:
            pos=59*48;v=np.concatenate([v[:pos],(v[pos-48:pos]+v[pos:pos+48])/2,v[pos:]])
    else:strict_calendar(x,idx)
    if len(v)!=len(idx) or v.sum()<=0 or not math.isfinite(float(v.sum())):raise ValueError('分布データ不正 / Invalid annual weights.')
    return v

def actual_on_year(x,idx,k,unit='kWh',hourly=False,remap=False):
    v=numeric(x,k)
    step=60 if hourly else 30
    target=idx[::2] if hourly else idx
    if 'timestamp' in x:
        t=pd.DatetimeIndex(pd.to_datetime(x.timestamp,errors='raise'))
        if t.tz is not None or t.hasnans or any(t.second) or any(t.microsecond) or any(t.nanosecond) or any(t.minute%step):raise ValueError('JST開始時刻（秒・タイムゾーンなし） / Local JST interval starts required.')
        if not t.equals(target):
            if not remap or not t.equals(pd.date_range(t[0],periods=len(t),freq=f'{step}min')) or calendar_keys(t)!=calendar_keys(target):
                raise ValueError('実測暦不一致 / Actual data calendar differs; select matching year or explicitly permit remapping.')
    else:
        strict_calendar(x,target)
        if not remap:raise ValueError('年なしデータ：暦対応を明示承認 / Explicit calendar remapping required for yearless energy data.')
    if unit not in ('kWh','kW'):raise ValueError('単位不正 / Invalid unit.')
    v=v*(step/60 if unit=='kW' else 1)
    return np.repeat(v/2,2) if hourly else v

def regional_path(region):
    if region not in REGION_NAMES:raise ValueError('地域を選択 / Select a region.')
    path=ROOT/'data/pv_profiles'/f'{REGION_NAMES[region]}.csv'
    if not path.is_file():raise ValueError('地域データ未配置・配布承認待ち / Regional profile unavailable; install approved data first.')
    return path

def raw_nedo(files):
    w=get_file(files,'nedo_weather'); t=get_file(files,'nedo_tilted')
    # Reuse parser with in-memory CP932 CSV streams (no customer file writes).
    h=next(csv.reader(StringIO(w[1].decode('cp932'))),[])
    if len(h)<2 or not h[1].strip():raise ValueError('METPV地点情報不正 / Invalid station header.')
    meta,poa,ghi,temp=nedo.parse_pair(BytesIO(w[1]),BytesIO(t[1]),h[1].strip().upper())
    _,b,factors=nedo.build_profiles(poa,temp)
    return pd.DataFrame(nedo.profile_rows(b),columns=CAL+['pv_weight']),f'{meta[1]} · Method B · south 30° · provisional units/time · monthly temperature',{'station':meta[1],'method':'B','monthly_factors':factors,'poa_kwh_m2':math.fsum(poa),'source_sha256':{'weather':digest(w),'tilted':digest(t)},'status':'engineering candidate'}

def independent_profile(k,method,s,idx,files,cache=None,gps_profile=None):
    """Return energy vector and provenance. Cache only parsed inputs in this session."""
    total=s['annual_'+k]; cache={} if cache is None else cache
    if len(cache)>12:cache.clear()
    if k=='demand' and method=='facility':
        return scale_weights(total,facility_weights(idx,s['facility'])),f'{s["facility"]}・仮定施設パターン / theoretical weekday/weekend (no holidays)',{}
    if k=='pv' and method=='gps':
        from gps_profiles import profile_energy
        return profile_energy(s,idx,gps_profile)
    if method=='regional':
        path=regional_path(s['region']); raw=path.read_bytes(); key=('regional',hashlib.sha256(raw).hexdigest())
        if key not in cache:cache[key]=read_table((path.name,raw))
        x=cache[key]; w=weights_on_year(x,idx,'pv_weight')
        if not math.isclose(float(numeric(x,'pv_weight').sum()),1,abs_tol=1e-9):raise ValueError('地域重み合計が1ではありません / Regional weights must sum to one.')
        station=nedo.REGIONS[REGION_NAMES[s['region']]][1]
        return scale_weights(total,w),f'NEDO METPV-20 {s["region"]} / {station} · Method B · 30° south · 候補 / candidate',{'profile_sha256':key[1],'reference_calendar':'non-leap; Feb 29 interpolation if needed','status':'engineering candidate; official units, timestamps and representative-year selection pending'}
    if method=='nedo_raw':
        key=('nedo',digest(get_file(files,'nedo_weather')),digest(get_file(files,'nedo_tilted')))
        if key not in cache:cache[key]=raw_nedo(files)
        x,basis,report=cache[key]
        return scale_weights(total,weights_on_year(x,idx,'pv_weight')),basis,report
    if method=='raw' and k=='demand':
        f=get_file(files,k); unit=s['demand_unit']; sheet=s['demand_sheet'] or None; headerless=s['demand_headerless']
        key=('raw_demand',digest(f),f[0],unit,sheet,headerless)
        if key not in cache:cache[key]=process_file(f[1],filename=f[0],unit=unit,sheet=sheet,headerless=headerless,leap_policy='reject')
        records,report=cache[key]; x=pd.DataFrame(records)
        strict_calendar(x,idx)
        exact=report['source_start']==f'{idx[0].year}-01-01' and report['source_end']==f'{idx[0].year}-12-31'
        if not exact and not s['allow_remap']:raise ValueError('需要元暦と対象年が異なります。暦対応の承認が必要 / Demand source calendar differs; explicit remapping approval required.')
        return numeric(x,'demand_kwh'),f'需要生データ / raw demand · {unit} · {report["source_start"]}–{report["source_end"]} · '+('remapped / 暦対応' if not exact else 'actual calendar'),{**report,'remapped_to_year':idx[0].year if not exact else None,'file_sha256':key[1]}
    f=get_file(files,k); key=('table',f[0],digest(f))
    if key not in cache:cache[key]=read_table(f)
    x=cache[key]
    if method in ('weights','irradiation') or (method=='normalized' and k=='demand'):
        col=k+'_weight' if method!='irradiation' else 'irradiation'
        w=weights_on_year(x,idx,col)
        unit=s.get('irradiation_unit','kWh/m²')
        if method=='irradiation':
            if unit=='W/m²':w=w*.5/1000
            elif unit!='kWh/m²':raise ValueError('日射単位不正 / Invalid irradiation unit.')
        return scale_weights(total,w),f'アップロード分布 / uploaded {col} · '+(unit if method=='irradiation' else 'dimensionless')+' · scaled',{'file_sha256':key[2]}
    hourly=method=='hourly'; unit=s.get(k+'_unit','kWh')
    v=actual_on_year(x,idx,k+'_kwh' if unit=='kWh' else k+'_kw',unit,hourly,s['allow_remap'])
    return v,f'入力電力量（実績・モデル等） / uploaded energy {k} · {unit} · '+('hourly equal split / 均等分割' if hourly else '30 min'),{'file_sha256':key[2],'allow_calendar_remap':s['allow_remap'],'source_timestamp_start':str(x.timestamp.iloc[0]) if 'timestamp' in x else 'yearless'}

def input_template(k,method,year,unit='kWh'):
    idx=annual_index(year)
    if method in ('weights','irradiation') or (method=='normalized' and k=='demand'):
        col='irradiation' if method=='irradiation' else k+'_weight'
        x=pd.DataFrame(calendar_keys(idx),columns=CAL);x[col]=''
    else:
        x=pd.DataFrame({'timestamp':idx[::2] if method=='hourly' else idx});x[k+('_kw' if unit=='kW' else '_kwh')]=''
    return x.to_csv(index=False).encode('utf-8-sig')
