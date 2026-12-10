"""Application orchestration, independent of Streamlit. Engine is unchanged."""
from dataclasses import dataclass
from copy import deepcopy
from io import BytesIO
import hashlib
import json
import math
import pandas as pd
from engine import Battery, simulate, flat_chp
from legacy import read_legacy_result
from reporting import legacy_reference, report_frame, monthly_report
from profiles import annual_index, validate_frame, is_full_year, sample_frame
from input_methods import REGISTRY, missing_methods, contextual
from source_profiles import independent_profile, SCALABLE

VERSION='0.3.1'
DEFAULTS={
    'project':'','project_id':'','facility_name':'','voltage':'未指定','pv_capacity_note':'','facility':'未指定','engineer':'','location':'','region':'未指定','scenario':'','remarks':'',
    'latitude':'','longitude':'','gps_tilt':30,'gps_azimuth':0,'gps_profile_id':'',
    'year':2026,'preset':'basic','pv':'math','demand':'daytime','chp':'annual',
    'annual_pv':200000.,'annual_demand':500000.,'annual_chp':288000.,
    'battery_enabled':True,'capacity':430.,'factor':96.,'pcs':100.,'minimum':10.,'maximum':100.,'eta_c':95.,'eta_d':95.,'allocation':'proportional',
    'demand_unit':'kWh','pv_unit':'kWh','chp_unit':'kWh','irradiation_unit':'kWh/m²','demand_sheet':'','demand_headerless':False,'allow_remap':False,
    'saved_battery':True,'saved_allocation':True,'import_chp':'input','chp_rated':40.,'chp_hours':7200.,
}
LEGACY_ALLOC={'比例按分':'proportional','PV優先':'pv_first','CHP優先':'chp_first'}

@dataclass
class Prepared:
    frame: pd.DataFrame
    basis: dict
    legacy_battery: Battery | None = None
    reference: dict | None = None

@dataclass
class Result:
    settings: dict
    prepared: Prepared
    battery: Battery
    allocation: str
    output: pd.DataFrame
    report: pd.DataFrame
    monthly: pd.DataFrame
    checks: dict
    comparison: dict | None
    signature: str
    initial_policy: str
    used_saved_battery: bool
    created: str


def signature(settings, upload=None):
    h=hashlib.sha256(json.dumps(settings,ensure_ascii=False,sort_keys=True).encode())
    if upload:
        if isinstance(upload,dict):
            for key,(name,raw) in sorted(upload.items()):
                h.update(key.encode());h.update(name.encode());h.update(hashlib.sha256(raw).digest())
        else:
            name,raw=upload
            h.update(name.encode()); h.update(raw)
    return h.hexdigest()


def make_battery(s):
    if not s['battery_enabled']:
        return Battery(0,0,0,1,.5,1,1), '蓄電池なし'
    cap,factor,pcs,lo,hi,ec,ed=(float(s[k]) for k in ('capacity','factor','pcs','minimum','maximum','eta_c','eta_d'))
    if not all(math.isfinite(v) for v in (cap,factor,pcs,lo,hi,ec,ed)) or not (cap>=0 and pcs>=0 and 0<factor<=100 and 0<=lo<=hi<=100 and 0<ec<=100 and 0<ed<=100):
        raise ValueError('蓄電池条件を確認してください（容量・効率・SOC範囲） / Invalid battery capacity, efficiencies or SOC bounds.')
    start=min(hi,max(lo,50.))
    b=Battery(cap*factor/100,pcs,lo/100,hi/100,start/100,ec/100,ed/100)
    b.validate()
    return b, f'初期SOC {start:g}%（50%をSOC範囲内に調整）'


def prepare(s, upload=None, cache=None, gps_profile=None):
    preset=s['preset']; reference=None; lb=None
    if preset in ('combined','legacy'):
        if not upload:
            raise ValueError('入力ファイルを選択してください。')
        name,raw=upload
        if preset=='legacy':
            records,lb=read_legacy_result(BytesIO(raw)); x=pd.DataFrame(records)
            reference=legacy_reference(BytesIO(raw))
            basis={'demand':'既存Excel保存値','pv':'既存Excel保存値','chp':'既存Excel保存値','calendar':'比較用2018年暦（実観測日ではない）','file':name}
        else:
            x=pd.read_csv(BytesIO(raw),encoding='utf-8-sig') if name.lower().endswith('.csv') else pd.read_excel(BytesIO(raw),engine='openpyxl')
            basis={'demand':'一括入力ファイル','pv':'一括入力ファイル','chp':'一括入力ファイル' if 'chp_kwh' in x else 'CHP列なし：0','calendar':'入力ファイルの日時（JST）','file':name}
        x=validate_frame(x)
        basis['upload_sha256']=hashlib.sha256(raw).hexdigest()
        if s['import_chp']=='none':
            x['chp_kwh']=0.; basis['chp']='CHPなし'
        elif s['import_chp']=='flat':
            if not is_full_year(x):raise ValueError('年間平均CHPには暦年全体の入力が必要です。')
            x['chp_kwh']=flat_chp(s['chp_rated'],s['chp_hours'],len(x)); basis['chp']='年間平均出力（保守停止なし）'
    elif preset=='demo':
        x=sample_frame(); basis={'demand':'V0.2サンプル','pv':'V0.2サンプル','chp':'なし','calendar':'2026年固定'}
        if s['import_chp']=='flat':
            x['chp_kwh']=flat_chp(s['chp_rated'],s['chp_hours'],len(x));basis['chp']='年間平均出力（保守停止なし）'
    else:
        missing=missing_methods(s)
        if missing:raise ValueError('未実装の入力方式: '+' / '.join(missing))
        idx=annual_index(s['year']); x=pd.DataFrame({'timestamp':idx});basis={'calendar':f'{s["year"]}年・JST'}
        for k,methods in REGISTRY.items():
            method=methods[s[k]]
            if method.adapter is contextual:
                vals,description,details=independent_profile(k,s[k],s,idx,upload or {},cache,gps_profile)
                x[k+'_kwh']=vals;basis[k]=description;basis[k+'_details']=details
            else:
                x[k+'_kwh']=method.adapter(idx,s['annual_'+k]);basis[k]=method.label+'（推定 / assumed）' if s[k]!='none' else method.label
    x=validate_frame(x)
    basis['period']='暦年全体' if is_full_year(x) else '入力期間のみ'
    basis['method']=preset
    return Prepared(x,basis,lb,reference)


def checks_for(out,b):
    initial=b.capacity*b.initial
    previous=out.soc_kwh.shift(1,fill_value=initial)
    delta=out.soc_kwh-previous
    supply=out.pv_direct_kwh+out.chp_direct_kwh+out.discharge_kwh+out.buy_kwh-out.demand_kwh
    stored=(out.charge_kwh*b.eta_charge-out.discharge_kwh/b.eta_discharge)-delta
    soc_violation=max(0.,float((b.capacity*b.minimum-out.soc_kwh).max()),float((out.soc_kwh-b.capacity*b.maximum).max()))
    pcs_violation=max(0.,float(out.charge_kwh.max()-b.pcs*.5),float(out.discharge_kwh.max()-b.pcs*.5))
    return {'AC residual (kWh)':float(out.balance_error_kwh.abs().max()),'Supply residual (kWh)':float(supply.abs().max()),'Storage residual (kWh)':float(stored.abs().max()),'SOC violation (kWh)':soc_violation,'PCS violation (kWh/30min)':pcs_violation,'Annual/period balance residual (kWh)':float(out.generation_kwh.sum()+out.buy_kwh.sum()-out.demand_kwh.sum()-out.sell_kwh.sum()-out.loss_kwh.sum()-(out.soc_kwh.iloc[-1]-initial))}


def compute(s, upload=None, prepared=None, cache=None, gps_profile=None):
    p=prepared if prepared is not None else prepare(s,upload,cache,gps_profile=gps_profile)
    p=Prepared(p.frame,deepcopy(p.basis),p.legacy_battery,deepcopy(p.reference))
    saved=bool(p.legacy_battery is not None and s['saved_battery'])
    if saved:
        b=p.legacy_battery; policy='Excel保存時の初期SOCを使用'
    else:
        b,policy=make_battery(s)
    alloc=s['allocation']
    if p.reference and s['saved_allocation']:
        alloc=LEGACY_ALLOC.get(str(p.reference['allocation']).strip(),alloc)
    x=p.frame
    out=pd.DataFrame(simulate(x.demand_kwh,x.pv_kwh,x.chp_kwh,b,alloc));out.insert(0,'timestamp',x.timestamp)
    checks=checks_for(out,b)
    if any(abs(v)>1e-6 for v in checks.values()):raise ValueError('電力量収支・蓄電池制約の検証に失敗 / Energy balance or battery constraint validation failed.')
    compare=None
    if b.capacity>0 and b.pcs>0:
        base=pd.DataFrame(simulate(x.demand_kwh,x.pv_kwh,x.chp_kwh,Battery(0,0,0,1,.5,1,1),alloc))
        compare={'buy_kwh':float(base.buy_kwh.sum()),'sell_kwh':float(base.sell_kwh.sum()),'peak_buy_kw':float(2*base.buy_kwh.max())}
    r=report_frame(out)
    return Result(deepcopy(s),p,b,alloc,out,r,monthly_report(r),checks,compare,signature(s,upload),policy,saved,pd.Timestamp.now(tz='Asia/Tokyo').isoformat(timespec='seconds'))


def metadata(r):
    return {'version':VERSION,'calculated_at_jst':r.created,'settings':r.settings,'effective_battery':vars(r.battery),'used_saved_battery':r.used_saved_battery,'initial_soc_policy':r.initial_policy,'allocation':r.allocation,'basis':r.prepared.basis,'interval_count':len(r.output),'start':str(r.output.timestamp.iloc[0]),'last_interval_start':str(r.output.timestamp.iloc[-1]),'input_signature':r.signature,'checks':r.checks,'limitations':['Preliminary review only','No tariff calculations','No attribution of battery energy origin','Initial/final storage may differ','No grid charging or export limitation']}


BATTERY_FIELDS={'battery_enabled','capacity','factor','pcs','minimum','maximum','eta_c','eta_d','allocation','saved_battery','saved_allocation'}
def source_signature(s,upload=None):
    return signature({k:v for k,v in s.items() if k not in BATTERY_FIELDS},upload)
