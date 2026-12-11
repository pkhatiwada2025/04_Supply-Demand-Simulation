"""Verification artifacts from the exact acquired reference pair; session-only."""
from io import BytesIO
import json, math
from zipfile import ZipFile, ZIP_DEFLATED
import pandas as pd
from profiles import annual_index
from tools.generate_pv_profiles import split_hourly


def capture_data(weather,tilted,poa,ghi,temp,factors):
    idx=annual_index(2021); half=split_hourly(poa)
    correction=[factors[m] for m in idx.month]
    table=pd.DataFrame({'month':idx.month,'day':idx.day,'hour':idx.hour,'minute':idx.minute,
        'poa_kwh_m2':half,'monthly_temperature_factor':correction,
        'temperature_adjusted_irradiation_proxy_kwh_m2':[v*f for v,f in zip(half,correction)]})
    hourly=idx[::2]
    source=pd.DataFrame({'month':hourly.month,'day':hourly.day,'hour':hourly.hour,'ghi_kwh_m2':ghi,'poa_kwh_m2':poa,'air_temperature_degC':temp})
    return {'weather':weather,'tilted':tilted,'intermediate':table,'hourly':source}


def csv_bytes(frame):return frame.to_csv(index=False).encode('utf-8-sig')


def verification_files(profile,result=None,include_source=False):
    """No network calls; scaled values only if snapshot has the matching token."""
    reference={**profile.report,'dataset':'METPV-20','project_latitude':profile.key[0],'project_longitude':profile.key[1],
        'profile_sha256':profile.token,'reference_calendar':'non-leap representative year; simulation leap interpolation and renormalization separately',
        'temperature_method':'B: monthly temperature correction (provisional)',
        'units_and_timestamp_status':'provisional; confirm against official documentation','validation':'reference numerical checks passed, engineering candidate'}
    files={'metpv_reference_weights.csv':csv_bytes(profile.frame),
           'metpv_processing_metadata.json':json.dumps(reference,ensure_ascii=False,indent=2).encode()}
    if include_source and profile.verification:
        a=profile.verification
        files.update({'metpv_original_weather.csv':a['weather'],'metpv_original_tilted.csv':a['tilted'],
            'metpv_reference_hourly.csv':csv_bytes(a['hourly']),
            'metpv_temperature_adjusted_30min.csv':csv_bytes(a['intermediate'])})
    if result is not None and result.prepared.basis.get('pv_details',{}).get('profile_sha256')==profile.token:
        files['simulation_pv_30min.csv']=csv_bytes(result.prepared.frame[['timestamp','pv_kwh']])
        files['simulation_pv_metadata.json']=json.dumps(result.prepared.basis['pv_details'],ensure_ascii=False,indent=2).encode()
    return files


def zip_files(files):
    out=BytesIO()
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    return out.getvalue()
