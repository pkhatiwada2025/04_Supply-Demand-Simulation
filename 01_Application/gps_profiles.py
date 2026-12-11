"""Session-local NEDO GPS acquisition. No calls to the network during simulation.
The only live entry point is an explicit fetch action, gated by developer configuration.
"""
from dataclasses import dataclass, replace
from copy import deepcopy
import hashlib, json, math, time
from urllib.error import HTTPError, URLError
import pandas as pd
from profiles import annual_index, scale_weights
from tools import download_nedo_data as nedo

METHOD='B'
REFERENCE_YEAR=2021
MAX_DISTANCE_KM=100
FALLBACK='代替方法：地域選択（利用可能な場合）、METPV-20生データ、正規化PV分布、簡易分布。 / Alternatives: regional (if available), raw METPV-20 upload, normalized PV weights, basic profile.'


def request_key(s):
    try:
        lat=float(s['latitude']); lon=float(s['longitude'])
        tilt=float(s['gps_tilt']); az=float(s['gps_azimuth'])
    except (ValueError,TypeError,KeyError):
        raise ValueError('緯度・経度を入力してください / Enter valid latitude and longitude.') from None
    if not (math.isfinite(lat) and math.isfinite(lon) and -90<=lat<=90 and -180<=lon<=180):
        raise ValueError('緯度・経度範囲外 / Coordinates out of range.')
    if not (math.isfinite(tilt) and tilt.is_integer() and 0<=tilt<=90 and math.isfinite(az) and az.is_integer() and 0<=az<360):
        raise ValueError('傾斜角0～90°・方位角0～359°の整数 / Integer tilt 0–90°, NEDO azimuth 0–359° required.')
    return (lat,lon,int(tilt),int(az),'METPV-20','average',METHOD,'monthly-v0.2')

@dataclass(frozen=True)
class GPSProfile:
    key: tuple
    token: str
    frame: pd.DataFrame
    report: dict
    verification: dict | None = None


def validated_profile(key, rows, report):
    # Validate the exact reference calendar, not simply the row count.
    from source_profiles import strict_calendar, numeric
    x=pd.DataFrame(rows)
    strict_calendar(x,annual_index(REFERENCE_YEAR))
    w=numeric(x,'pv_weight')
    if not math.isclose(math.fsum(w),1.,abs_tol=1e-9,rel_tol=0):
        raise ValueError('重み合計不正 / PV weights must sum to 1.')
    if report['inclination']!=key[2] or report['azimuth']!=key[3] or report['method']!=METHOD or report['representative_year']!='average' or report['year']!=REFERENCE_YEAR:
        raise ValueError('取得条件不一致 / Downloaded profile does not match requested conditions.')
    if not math.isfinite(report['distance_km']) or not 0<=report['distance_km']<=MAX_DISTANCE_KM:
        raise ValueError('観測地点が遠すぎます / Station outside provisional 100 km limit.')
    if report['rows']!=len(x) or not math.isclose(report['weight_sum'],1.,abs_tol=1e-9,rel_tol=0):
        raise ValueError('取得検証情報不一致 / Invalid profile validation metadata.')
    token=hashlib.sha256((json.dumps([key,report],sort_keys=True)+x.to_csv(index=False)).encode()).hexdigest()
    return GPSProfile(key,token,x,deepcopy(report))

class GPSSession:
    """One catalog and one active reference profile per browser session.
    Explicit fetch reuses an exact match; never uses an old profile for a changed request.
    """
    def __init__(self):
        self.catalog=None
        self.active=None
        self.last_attempt=None

    def acquire(self,s,*,fetcher=None):
        # fetcher injection is exclusively for offline verification; UI never supplies it.
        if fetcher is None and not nedo.live_enabled():
            raise PermissionError('自動取得は無効です / Live acquisition is disabled.')
        key=request_key(s)
        if self.active is not None and self.active.key==key:return self.active
        if fetcher is None:
            now=time.monotonic()
            if getattr(self,'last_attempt',None) is not None and now-self.last_attempt<10:
                raise ValueError("連続取得を制限中 / Wait 10 seconds between new acquisition attempts.")
            self.last_attempt=now
        self.active=None
        fetcher=nedo.fetch if fetcher is None else fetcher
        if self.catalog is None:self.catalog=nedo.parse_stations(fetcher(nedo.BASE+'data/amedas_point.txt'))
        from metpv_exports import capture_data
        verification={}
        def capture(*args):verification.update(capture_data(*args))
        rows,report=nedo.generate_location_profile(*key[:4],method=METHOD,year=REFERENCE_YEAR,stations=self.catalog,max_distance_km=MAX_DISTANCE_KM,fetcher=fetcher,capture=capture)
        self.active=replace(validated_profile(key,rows,report),verification=verification)
        return self.active

    def clear_profile(self):
        self.active=None


def require_profile(s,profile):
    if profile is None or profile.key!=request_key(s) or s.get('gps_profile_id')!=profile.token:
        raise ValueError('GPSプロファイル未取得・条件変更済 / Fetch and validate the matching GPS profile first.')
    return profile


def profile_energy(s,idx,profile):
    from source_profiles import weights_on_year
    p=require_profile(s,profile)
    w=weights_on_year(p.frame,idx,'pv_weight')
    out=scale_weights(s['annual_pv'],w)
    r=deepcopy(p.report)
    r.update(project_latitude=p.key[0],project_longitude=p.key[1],dataset='METPV-20',profile_sha256=p.token,reference_calendar='non-leap; Feb 29 interpolation and renormalization if needed',simulation_year=int(idx[0].year),simulation_rows=len(idx),validation='passed numerical checks; engineering candidate',status='experimental; official units/timestamps, representative-year and nonzero orientation verification pending',temperature_method='B: monthly temperature correction (provisional)')
    r['simulation_weight_sum']=math.fsum(scale_weights(1.,w))
    r['annual_pv_kwh']=float(math.fsum(out))
    basis=f'GPS METPV-20 {r["station"]["name"]} ({r["distance_km"]:.1f} km) · tilt {r["inclination"]}° / az {r["azimuth"]}° · Method B · 実験 / experimental'
    return out,basis,r


def error_message(exc):
    if isinstance(exc,PermissionError):msg='自動取得無効 / Live acquisition disabled'
    elif isinstance(exc,HTTPError):msg=f'NEDOサーバー応答エラー / Server HTTP error ({exc.code})'
    elif isinstance(exc,TimeoutError) or (isinstance(exc,URLError) and isinstance(exc.reason,TimeoutError)):msg='通信タイムアウト / Network timeout'
    elif isinstance(exc,(URLError,OSError)):msg='通信エラー / Network connection or server unavailable'
    else:msg='GPS・方位・データ検証エラー / GPS, orientation or response validation error: '+str(exc)
    return msg+'。'+FALLBACK
