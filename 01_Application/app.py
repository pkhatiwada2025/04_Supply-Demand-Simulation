"""SMART SOLAR V0.3.2 — guided input, explicit runs, snapshot-based results."""
from copy import deepcopy
import json
import hashlib
from time import perf_counter
from zipfile import BadZipFile
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from openpyxl.utils.exceptions import InvalidFileException
from engine import Battery
from input_methods import PRESETS, REGISTRY, missing_methods, PRESET_HELP
from profiles import template_csv
from simulation import DEFAULTS, VERSION, prepare, compute, make_battery, signature, metadata, source_signature
from source_profiles import SCALABLE, FILE_METHODS, REGION_NAMES, ROOT, input_template, MAX_BYTES
from demand_patterns import FACILITIES, PATTERNS, facility_weights
from gps_profiles import GPSSession, require_profile, request_key, error_message, FALLBACK
from tools.download_nedo_data import live_enabled
from profiles import annual_index, scale_weights
from io import BytesIO
from openpyxl import load_workbook
from ui import subheading, time_navigation
from review_config import user_defaults, developer_tools, visible_methods, enforce_visible, export_allowed, ISSUE_DATE, SECURITY_JA, SECURITY_EN
from review_ui import security_notice, feedback, welcome_page, filename
from template_exports import csv_template, excel_template
from metpv_exports import verification_files, zip_files
from reporting import average_profile, power_frame, ENERGY
from report_view import report_sections
from labels import L, ALLOC, CHP
from ui import brand, operation_chart, supply_chart, soc_chart, finish, COLORS, section, battery_diagram, supply_donut, comparison_html

st.set_page_config(page_title='需給シミュレーション | SMART SOLAR', page_icon=str(ROOT/'assets/sms_logo2.webp'), layout='wide', initial_sidebar_state='expanded')
brand(st)
ss=st.session_state
if 'draft' not in ss:
    ss.draft=user_defaults()
    ss.uploads={}
    ss.result=None
    ss.preview=None
    ss.error=None
ss.setdefault('source_cache',{})
ss.setdefault('gps_session',GPSSession())
ss.setdefault('gps_error',None)
ss.setdefault('prepared_cache',None)
ss.setdefault('auto_calc',True)
ss.setdefault('template_cache',{})
ss.setdefault('csv_template_cache',{})
ss.setdefault('verification_cache',None)
ss.setdefault('export_cache',None)
ss.setdefault('run_duration',None)
ss.setdefault('view',{'month_from':1,'month_to':12,'day':None,'days':10})
# New optional metadata fields are added without overwriting an existing session.
for name,value in DEFAULTS.items():
    ss.draft.setdefault(name,deepcopy(value))
s=ss.draft
if enforce_visible(s):
    ss.mode_reset=True
    ss.preview=None;ss.prepared_cache=None;ss.result=None;ss.pdf_export=None;ss.verification_cache=None;ss.export_cache=None;ss.gps_session.clear_profile();s['gps_profile_id']=''
PAGES={'home':'01  ホーム / Home','input':'02  案件・入力条件 / Inputs','results':'03  試算結果 / Results','data':'04  詳細データ・検証 / Validation','export':'05  レポート出力 / Reports'}
if 'go_to' in ss:
    ss.nav=ss.pop('go_to')


def goto(page):
    if page=='results':ss.scroll_results_top=True
    ss.go_to=page
    st.rerun()


def upload():
    if s['preset'] in ('combined','legacy'):return ss.uploads.get(s['preset'])
    if s['preset']=='demo':return None
    keys=[k for k in ('pv','demand','chp') if s[k] in FILE_METHODS[k] and s[k]!='nedo_raw']
    if s['pv']=='nedo_raw':keys.extend(['nedo_weather','nedo_tilted'])
    return {k:ss.uploads[k] for k in keys if k in ss.uploads}


def sig():
    return signature(s,upload())


def change_field(name,key):
    s[name]=ss[key]
    if name in ('latitude','longitude','gps_tilt','gps_azimuth'):
        s['gps_profile_id']='';ss.preview=None;ss.prepared_cache=None;ss.gps_error=None
    if name=='preset':
        s.update(PRESETS[s[name]][1])
        if s[name]=='custom':
            if enforce_visible(s):ss.mode_reset=True
        if s[name] in ('basic','regional','gps') and s['facility'] in PATTERNS:s['demand']='facility'
    if name in ('pv','demand','chp'):
        ss.preview=None;ss.prepared_cache=None
    if name=='facility' and s['preset']!='custom' and s['demand'] in ('daytime','constant','facility'):
        s['demand']='facility' if s['facility'] in PATTERNS else ('daytime' if s['demand']=='facility' else s['demand'])


def field(name, label, typ='number_input', prefix='input', host=st, **kwargs):
    """Persist values independently of page-specific widget lifetime."""
    key=f'w_{prefix}_{name}'
    ss[key]=s[name]
    return getattr(host,typ)(label,key=key,on_change=change_field,args=(name,key),**kwargs)


SOURCE_LABELS={'年間発電量':'年間発電量 / Annual energy','1時間発電データ':'1時間発電データ / Hourly','30分発電データ':'30分発電データ / 30-min','設備容量から推定':'設備容量から推定 / Capacity estimate','PVなし':'PVなし / No PV','年間需要量':'年間需要量 / Annual demand','月別需要量':'月別需要量 / Monthly','需要生データ':'需要生データ / Raw data','30分正規化済データ':'30分正規化済データ / Normalized','1時間需要データ':'1時間需要データ / Hourly'}

def method_choice(name, group, label, choices, default_map, prefix='input'):
    """Switch available-data category without duplicating the method registry."""
    key=f'w_{prefix}_{name}_{group}'
    current=next((g for g,ids in choices.items() if s[name] in ids),next(iter(choices)))
    ss[key]=current
    def changed():
        s[name]=default_map[ss[key]]
    return st.selectbox(label,list(choices),key=key,on_change=changed,format_func=lambda v: SOURCE_LABELS.get(v,v))


def fmt_method(name,k):
    m=REGISTRY[name][k]
    return m.label if m.available else m.label+f'（開発予定 V{m.release}）'


def annual_field(k,label,prefix='input',host=st):
    return field('annual_'+k,label,prefix=prefix,host=host,min_value=0.,step=1000.,format='%.1f')


def table(rows, labels=('項目','内容')):
    st.dataframe(pd.DataFrame(rows,columns=list(labels)),hide_index=True,use_container_width=True)


def template(kind, caption='入力形式サンプル【CSV template】'):
    st.download_button(caption,template_csv(kind),file_name=f'{kind}_template.csv',mime='text/csv',key='tpl_'+kind)
    st.caption('1日分の記入例。年間試算には全期間のデータを準備してください。開始時刻（JST）、各コマの電力量 kWh。')


def method_status(k):
    m=REGISTRY[k][s[k]]
    if m.available:
        if m.guidance:st.info(m.guidance)
    else:
        st.warning(f'開発予定 V{m.release}：{m.guidance or m.label}。現在は年間入力（簡易分布）を選択してください。 / Not implemented; choose an available method.')
        if m.template:template(m.template,'標準形式の記入例【Download template】')


def file_field(key,label,types=('csv','xlsx')):
    # Uploader value is scoped to this browser session. Clearing removes cached inputs.
    epoch=ss.get('upload_epoch_'+key,0)
    widget_key=f'ind_upload_{key}_{epoch}'
    def on_upload_change():
        if ss.get(widget_key) is None and key in ss.uploads:
            ss.uploads.pop(key,None);ss.source_cache.clear();ss.prepared_cache=None;ss.preview=None;ss.result=None;ss.pdf_export=None;ss.export_cache=None;ss.verification_cache=None
    st.caption('⚠️ ダミーデータ専用 / Dummy data only; do not upload customer or confidential files.')
    f=st.file_uploader(label,type=list(types),key=widget_key,on_change=on_upload_change)
    if f is not None:
        raw=f.getvalue()
        if len(raw)>MAX_BYTES:
            ss.uploads.pop(key,None);ss.source_cache.clear();ss.prepared_cache=None;ss.preview=None
            st.error('上限20 MB / Maximum file size 20 MB.')
        elif ss.uploads.get(key)!=(f.name,raw):
            ss.uploads[key]=(f.name,raw);ss.source_cache.clear();ss.prepared_cache=None;ss.preview=None
    if key in ss.uploads:
        st.caption('選択中 / Selected: '+ss.uploads[key][0])
        if st.button('解除 / Clear',key='clear_ind_'+key):
            ss.uploads.pop(key,None);ss.source_cache.clear();ss.prepared_cache=None;ss.preview=None;ss.result=None;ss.pdf_export=None;ss.export_cache=None;ss.verification_cache=None
            ss['upload_epoch_'+key]=epoch+1;st.rerun()


def template_downloads(k,method,unit):
    key=(k,method,s['year'],unit)
    try:
        if k not in ss.csv_template_cache or ss.csv_template_cache[k][0]!=key:
            ss.csv_template_cache[k]=(key,csv_template(*key))
        data=ss.csv_template_cache[k][1]
    except ValueError as exc:
        st.warning(str(exc));return
    base=f'{k}_{method}_{s["year"]}'
    a,b=st.columns(2)
    a.download_button('CSV書式【CSV template】',data,base+'.csv','text/csv',key='csv_tpl_'+k)
    if b.button('Excel書式を準備【Prepare XLSX】',key='xlsx_prepare_'+k):
        try:
            with st.spinner('Excel書式を作成中 / Preparing template…'):
                ss.template_cache[k]=(key,excel_template(*key))
        except ERRORS as exc:st.error(safe_error(exc))
    if k in ss.template_cache and ss.template_cache[k][0]==key:
        b.download_button('Excel書式【Download XLSX】',ss.template_cache[k][1],base+'.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',key='xlsx_tpl_'+k)
    st.caption('書式を取得→空欄を入力→アップロード / Download template, fill all blanks, then upload.')


def source_upload(k):
    method=s[k]
    if method=='nedo_raw':
        st.warning('METPV-20の候補モデル。南向き30°・月別温度補正、単位・時刻・代表年未承認。 / Experimental candidate; confirm units, clock and source year.')
        file_field('nedo_weather','気象データ hm…year.csv【Weather】',('csv',))
        file_field('nedo_tilted','傾斜面日射 rm…year_d000s30.csv【Tilted irradiation】',('csv',))
        return
    if method=='raw':
        field('demand_unit','入力単位【Input unit】','selectbox',options=['kWh','kW'],help='kWh/30分 または30分平均kW（×0.5） / Interval energy or average power.')
        template_downloads(k,method,s['demand_unit'])
        file_field(k,'需要生データ【Raw demand file】')
        if k in ss.uploads and ss.uploads[k][0].lower().endswith('.xlsx'):
            try:
                wb=load_workbook(BytesIO(ss.uploads[k][1]),read_only=True,data_only=True); names=wb.sheetnames;wb.close()
                if s['demand_sheet'] not in names:s['demand_sheet']='Input_Data' if 'Input_Data' in names else (names[0] if len(names)==1 else '')
                field('demand_sheet','ワークシート【Worksheet】','selectbox',options=['']+names,format_func=lambda v:v or '選択してください / Select sheet')
            except ERRORS as exc:st.error(safe_error(exc))
        field('demand_headerless','ヘッダーなし（先頭列日付＋48値）【Headerless】','checkbox')
        st.caption('365日連続の元データ。2月29日は自動削除しません。 / Complete consecutive 365 days; leap day rejected, no silent deletion.')
        st.caption('Excelの数式は保存済み計算値を使用。値の保存を確認 / Excel formulas need cached values.')
        return
    if method=='irradiation':field('irradiation_unit','日射単位【Irradiation unit】','selectbox',options=['kWh/m²','W/m²'])
    if method not in ('weights','irradiation') and not (method=='normalized' and k=='demand'):
        field(k+'_unit','入力単位【Input unit】','selectbox',options=['kWh','kW'],prefix='unit_'+k)
    template_downloads(k,method,s['irradiation_unit'] if method=='irradiation' else s[k+'_unit'])
    st.caption('全コマ必須・空白不可。実データは開始時刻JST。分布は月日・時分と重み。 / Complete calendar, no blanks. Actual data: JST interval starts.')
    file_field(k,'データ取込【Upload data】')


def gps_ready():
    if not live_enabled():return False
    try:require_profile(s,ss.gps_session.active);return True
    except ValueError:return False


def gps_controls():
    subheading(st,'pv','設置条件（実験機能）','Site conditions · experimental')

    st.caption('設置地点の緯度・経度を入力 / Enter project coordinates.')

    a,b=st.columns(2)
    field('latitude','緯度【Latitude】','text_input',host=a,placeholder='35.68')
    field('longitude','経度【Longitude】','text_input',host=b,placeholder='139.76')

    a,b=st.columns(2)
    field('gps_tilt','傾斜角【Tilt】 (°)',host=a,min_value=0,max_value=90,step=1)
    field('gps_azimuth','方位角【Azimuth】 (°)',host=b,min_value=0,max_value=359,step=1)
    st.caption('NEDO基準：南 0°、西 90°、北 180°、東 270°（整数）。南以外の角度は要検証 / Nonzero orientations require verification.')
    angle=int(s['gps_azimuth'])
    st.markdown(f'<svg role="img" aria-label="NEDO azimuth {angle} degrees" viewBox="0 0 180 110" style="width:180px;max-width:100%;height:110px"><circle cx="90" cy="55" r="35" fill="#FFF5DA" stroke="#956510"/><g fill="#62511E" font-size="10" text-anchor="middle"><text x="90" y="12">北 N 180°</text><text x="90" y="106">南 S 0°</text><text x="24" y="58">西 W 90°</text><text x="156" y="58">東 E 270°</text></g><g transform="rotate({angle} 90 55)"><path d="M90 85 L80 59 L87 61 L87 30 L93 30 L93 61 L100 59 Z" fill="#956510"/></g><circle cx="90" cy="55" r="3" fill="#304675"/></svg>',unsafe_allow_html=True)
    st.warning('⚠️ 試験運用：初回取得成功（開発者報告）。取得安定性・方位角と傾斜角・地点代表性・利用条件は要確認。年間発電量は指定値。 / Experimental: initial live success reported by developer; stability, orientations, station suitability and usage permissions need confirmation. Not annual yield estimation.')
    if not live_enabled():
        st.info('自動取得は無効（開発者設定・許可確認が必要） / Live acquisition disabled pending authorization.')
        st.caption(FALLBACK)
        return
    try:request_key(s);valid=True
    except ValueError as exc:st.warning(str(exc));valid=False
    if st.button('NEDOデータ取得・処理【Fetch & process】',key='gps_fetch',disabled=not valid,type='primary'):
        s['gps_profile_id']='';ss.preview=None;ss.prepared_cache=None;ss.verification_cache=None
        try:
            with st.spinner('NEDO取得・検証中 / Fetching and validating…'):
                p=ss.gps_session.acquire(s)
            s['gps_profile_id']=p.token
            ss.error=None;ss.gps_error=None
        except Exception as exc:
            ss.gps_session.clear_profile()
            ss.gps_error=error_message(exc)
    if ss.gps_error:st.error(ss.gps_error)
    if gps_ready():
        p=ss.gps_session.active; r=p.report
        station=r['station']
        st.success(f'取得・数値検証完了 / Validated: {station["name"]} ({station["id"]}) · {r["distance_km"]:.2f} km')
        st.caption(f'指定地点 / Requested location: {p.key[0]:.5f}°, {p.key[1]:.5f}°')
        st.caption(f'観測地点 / Actual station: {station["latitude"]:.5f}°, {station["longitude"]:.5f}° · 標高 / Elevation {station["elevation"]:g} m')
        st.caption(f'参照年 / Reference: {r["year"]} · 傾斜角 / Tilt {r["inclination"]}° · 方位角 / Azimuth {r["azimuth"]}° · 気象＋傾斜面日射 / Weather + plane-of-array irradiation')
        st.caption(f'METPV-20 平均年 / Average representative year · Method B (monthly temperature) · {r["rows"]:,} reference intervals · Σ weights {r["weight_sum"]:.10f}')
        st.caption('100 km上限は暫定。最寄り地点が設置地点を代表するとは限りません / Provisional 100 km limit; nearest is not necessarily representative.')
        with st.expander('取得分布・詳細情報【Acquired profile & details】'):
            idx=annual_index(s['year'])
            from gps_profiles import profile_energy
            v,_,_=profile_energy(s,idx,p)
            monthly=pd.Series(v,index=idx).groupby(idx.month).sum()
            fig=go.Figure(go.Bar(x=list(monthly.index),y=monthly.values,marker_color=COLORS['pv_kwh'],name='PV'))
            chart(finish(fig,'kWh','category',220),'gps_monthly_preview')
            # Download the reference profile even if annual PV energy is zero.
            st.download_button('PV正規化分布【Reference weights CSV】',p.frame.to_csv(index=False).encode('utf-8-sig'),'gps_pv_reference.csv','text/csv',key='gps_weights_download')
            st.caption('取得・検証情報 / Source validation')
            st.json(r)
        metpv_export_block(p,ss.result,'gps_input')
        if st.button('取得データを解除 / Clear GPS profile',key='gps_clear'):
            ss.gps_session.clear_profile();s['gps_profile_id']='';ss.prepared_cache=None;ss.preview=None;ss.result=None;ss.pdf_export=None;ss.error=None;ss.gps_error=None;ss.verification_cache=None;ss.export_cache=None;st.rerun()
    else:
        st.caption('条件に一致する取得済みデータが必要です / Fetch a profile matching these conditions before running.')
        st.caption(FALLBACK)


def metpv_export_block(profile,result,prefix):
    with st.expander('METPV処理データ出力【METPV Processing Data Export】'):
        st.caption('取得済み参照データのみ。再通信なし。試算電力量は一致する計算スナップショットのみ / Acquired reference only; no network. Scaled energy only for matching completed calculation.')
        approved=export_allowed()
        if not approved:st.warning('原本・中間データ出力は利用条件承認後のみ / Raw and intermediate exports require permission.')
        # Generate bytes only on explicit preparation, not every navigation or battery adjustment.
        # Retain at most one prepared export bundle, scoped to this browser session.
        if st.checkbox('出力ファイルを準備【Prepare verification files】',key=prefix+'_prepare_exports'):
            with st.spinner('出力準備中 / Preparing exports…'):
                key=(profile.token,result.signature if result is not None else None,result.created if result is not None else None,approved)
                if not ss.verification_cache or ss.verification_cache[0]!=key:
                    files=verification_files(profile,result,include_source=approved)
                    ss.verification_cache=(key,files,zip_files(files) if approved else None)
                _,files,bundle=ss.verification_cache
                if result is not None and 'simulation_pv_30min.csv' in files:
                    st.caption('試算日時 / Snapshot: '+result.created)
                for name,data in files.items():
                    st.download_button(name,data,name,'application/json' if name.endswith('.json') else 'text/csv',key=prefix+name)
                if approved:st.download_button('一括出力【Download ZIP】',bundle,'metpv_verification.zip','application/zip',key=prefix+'_zip')


def source_card(k,j,e):
    with st.container(border=True):
        section(st,k,j,e)
        field(k,'使用するデータ【Data source】','selectbox',options=visible_methods(k),format_func=lambda v:fmt_method(k,v))
        method_status(k)
        if s[k] in SCALABLE[k]:
            subheading(st,k,'年間電力量','Annual energy')
            annual_field(k,{'pv':'年間PV発電量 / Annual PV','demand':'年間需要電力量 / Annual demand','chp':'年間CHP発電量 / Annual CHP'}[k]+' (kWh/年)')
        if k=='pv' and s[k]=='gps':gps_controls()
        if k=='pv' and s[k]=='regional':
            field('region','地域【Region】','selectbox',options=['未指定']+list(REGION_NAMES))
            from tools.generate_pv_profiles import REGIONS
            region_key=REGION_NAMES.get(s['region'])
            if region_key in REGIONS:
                st.caption(f'代表観測地点 / Reference station: {REGIONS[region_key][1]} · 南向き / South-facing · 30°')
            st.warning('候補データ：再配布許可・工学承認未確認 / Candidate data; redistribution and engineering approval pending.')
            from source_profiles import regional_path
            try:regional_path(s['region'])
            except ValueError as exc:st.warning(str(exc))
        if k=='demand' and s[k]=='facility':
            choices=['未指定']+list(PATTERNS)
            if s['facility'] not in choices:choices.append(s['facility'])
            field('facility','施設種別【Facility type】','selectbox',options=choices,format_func=lambda v:v+' / '+FACILITIES[v])
            if s['facility'] not in PATTERNS:st.warning('施設を選択、または昼間・一定需要型を使用 / Choose a facility or another profile.')
            else:
                with st.expander('需要分布を確認【Assumed demand profile】'):
                    subheading(st,k,'需要分布（仮定）','Assumed weekday/weekend profile')
                    idx=annual_index(s['year']); v=scale_weights(s['annual_demand'],facility_weights(idx,s['facility']))*2
                    temp=pd.DataFrame({'hour':idx.strftime('%H:%M'),'weekday':idx.dayofweek<5,'kw':v})
                    fig=go.Figure()
                    for wd,label,color in [(True,'平日 / Weekday','#ED503C'),(False,'土日 / Weekend','#305B9A')]:
                        q=temp[temp.weekday==wd].groupby('hour').kw.mean();fig.add_scatter(x=q.index,y=q.values,name=label,line=dict(color=color))
                    chart(finish(fig,'kW','category',240),'facility_preview')
        if k=='chp' and s[k]=='annual':st.caption(f'年間平均出力 / Average: {s["annual_chp"]/(len(annual_index(s["year"]))/2):,.2f} kW')
        if s[k] in FILE_METHODS[k]:
            subheading(st,k,'入力書式・ファイル取込','Templates & upload')
            source_upload(k)
        if k=='chp':
            if s['chp']!='none' and s['pv']!='none':
                field('allocation','PV・CHP直接供給配分【Allocation】','selectbox',options=list(ALLOC),format_func=ALLOC.get,help='直接供給量の帰属のみ変更。発電の運転順序・買売電制御ではありません / Attribution only; not dispatch or grid control.')
            else:
                st.caption('PV・CHP両方を使用する場合に直接供給配分を設定できます。 / Allocation is relevant when both sources are enabled.')


def source_cards():
    pv,chp=st.columns(2,gap='medium')
    with pv:source_card('pv','太陽光発電','PV generation')
    with chp:source_card('chp','CHP発電','CHP generation')
    source_card('demand','需要電力量','Demand')
    if any(s[k] in FILE_METHODS[k] for k in ('pv','demand','chp')):
        field('allow_remap','実測データの月日対応を明示承認【Permit calendar remapping】','checkbox',help='年の違いのみ許可。日数は変更しません。曜日が変わる可能性あり / No day insertion or removal; weekday alignment may change.')

def import_controls():
    mode=s['preset']
    if mode=='demo':
        st.info('V0.2のサンプルデータ（2026年）を再現します。実案件ではありません。')
        if st.button('V0.2の蓄電池条件を設定',key='demo_defaults'):
            s.update(battery_enabled=True,capacity=120.,factor=100.,pcs=60.,minimum=30.,maximum=100.,eta_c=95.,eta_d=95.,allocation='proportional',import_chp='input')
            st.rerun()
    else:
        f=st.file_uploader('保存済みExcel結果【Legacy workbook】 (.xlsx)' if mode=='legacy' else '標準形式データ【Combined data】 (CSV / XLSX)',type=['xlsx'] if mode=='legacy' else ['csv','xlsx'],key=f'upload_{mode}_{ss.get("upload_epoch_"+mode,0)}')
        if f is not None:
            raw=f.getvalue()
            if len(raw)>MAX_BYTES:st.error('上限20 MB / Maximum file size 20 MB.');ss.uploads.pop(mode,None)
            else:ss.uploads[mode]=(f.name,raw)
        if upload():
            st.caption('選択中：'+upload()[0])
            if st.button('ファイル選択を解除',key='clear_'+mode):
                ss.uploads.pop(mode,None);ss.prepared_cache=None;ss.preview=None;ss.result=None;ss.pdf_export=None;ss.source_cache.clear()
                # Use a generation-specific uploader key on next render to discard its value.
                ss['upload_epoch_'+mode]=ss.get('upload_epoch_'+mode,0)+1
                st.rerun()
        if mode=='combined':
            st.caption('timestamp, demand_kwh, pv_kwh（必須）、chp_kwh（任意）。30分開始時刻、kWh/コマ。')
            template('combined')
        else:
            st.warning('比較用2018年暦へ行順を対応。元の観測日時・料金日付ではありません。')
            field('saved_battery','Excel保存時の蓄電池条件を使用','checkbox')
            field('saved_allocation','Excel保存時の配分方式を使用（保存値がある場合）','checkbox')
    field('import_chp','CHP運転モード【CHP mode】','selectbox',options=list(CHP),format_func=CHP.get)
    if s['import_chp']=='flat':
        a,b=st.columns(2)
        field('chp_rated','CHP定格出力 (kW)',host=a,min_value=0.,step=1.)
        field('chp_hours','年間相当運転時間 (h)',host=b,min_value=0.,step=100.)
        st.caption('一定出力の近似。暦年全体のデータが必要です。')


def battery_fields(prefix='input',legacy_battery=None):
    if prefix=='input':st.caption('⚠️ 劣化・高度制御・系統充電は未モデル化 / No degradation, advanced dispatch or grid charging.')
    if s['preset']=='legacy' and s['saved_battery']:
        st.info('Excel保存時の蓄電池条件を使用します。')
        if legacy_battery:
            st.caption(f'SOC基準容量 {legacy_battery.capacity:g} kWh / PCS {legacy_battery.pcs:g} kW / SOC {legacy_battery.minimum:.0%}–{legacy_battery.maximum:.0%}')
            if st.button('保存条件を編集値にコピー',key='copy_saved_'+prefix):
                b=legacy_battery
                s.update(saved_battery=False,battery_enabled=b.capacity>0,capacity=b.capacity,factor=100.,pcs=b.pcs,minimum=100*b.minimum,maximum=100*b.maximum,eta_c=100*b.eta_charge,eta_d=100*b.eta_discharge)
                st.rerun()
        if prefix!='input':field('saved_battery','Excel保存条件を使用','checkbox',prefix=prefix)
    else:
        if s['preset']=='legacy' and prefix!='input':field('saved_battery','Excel保存条件を使用','checkbox',prefix=prefix)
        field('battery_enabled','蓄電池を使用する【Include battery】','checkbox',prefix=prefix)
        if s['battery_enabled']:
            a,b,c=(st,st,st) if prefix=='quick' else st.columns(3)
            field('capacity','システム容量【System capacity】 (kWh)',prefix=prefix,host=a,min_value=0.,step=10.,help='SOC補正前の容量。既に補正済みの基準容量なら係数100%を設定。')
            field('factor','容量補正係数【Capacity factor】 (%)',prefix=prefix,host=b,min_value=.01,max_value=100.,step=1.,help='充放電効率とは別の容量補正。SOC予備容量を二重控除しないこと。')
            field('pcs','蓄電池PCS定格【Rated power】 (kW)',prefix=prefix,host=c,min_value=0.,step=10.)
            if prefix=='input':subheading(st,'battery','SOC運転範囲','SOC operating range')
            else:st.markdown('**SOC運転範囲【SOC operating range】**')
            # Full range on each slider avoids invalid widget bounds when limits change.
            if prefix=='quick' and s['minimum']<=s['maximum']:
                key='quick_soc_range';ss[key]=(float(s['minimum']),float(s['maximum']))
                def range_changed():s['minimum'],s['maximum']=ss[key]
                st.slider('SOC下限・上限【SOC range】',0.,100.,step=1.,key=key,on_change=range_changed)
            else:
                field('minimum','SOC下限【Minimum SOC】 (%)','slider',prefix=prefix,min_value=0.,max_value=100.,step=1.)
                field('maximum','SOC上限【Maximum SOC】 (%)','slider',prefix=prefix,min_value=0.,max_value=100.,step=1.)
            if prefix=='input':subheading(st,'battery','充放電効率','Charge & discharge efficiencies')
            a,b=(st,st) if prefix=='quick' else st.columns(2)
            field('eta_c','充電効率【Charge efficiency】 (%)',prefix=prefix,host=a,min_value=.01,max_value=100.,step=1.)
            field('eta_d','放電効率【Discharge efficiency】 (%)',prefix=prefix,host=b,min_value=.01,max_value=100.,step=1.)
            try:
                b,policy=make_battery(s)
                st.markdown(battery_diagram(b),unsafe_allow_html=True)
                if prefix=='quick':st.caption(f'実効 / Effective {b.capacity:,.2f} kWh · 使用可能 / Usable {b.capacity*(b.maximum-b.minimum):,.2f} kWh')
                else:
                    a,c,d=st.columns(3)
                    a.metric('実効容量 / Effective',f'{b.capacity:,.2f} kWh');c.metric('使用DOD',f'{100*(b.maximum-b.minimum):g}%');d.metric('使用可能容量 / Usable',f'{b.capacity*(b.maximum-b.minimum):,.2f} kWh')
                st.caption(f'{policy} ｜ 往復効率 {100*b.eta_charge*b.eta_discharge:.2f}% ｜ SOC定義は暫定仕様')
                if b.initial!=.5:st.warning('50%がSOC範囲外のため、近い境界値を初期SOCとします。 / Initial SOC adjusted to nearest limit.')
            except ValueError as exc:st.error(str(exc))
        else:st.caption('蓄電池なしで試算します。')
    if s['preset']=='legacy' and prefix!='input':field('saved_allocation','Excel保存時の配分方式を使用','checkbox',prefix=prefix)
    if not (s['preset']=='legacy' and s['saved_allocation']):
        if prefix=='input':subheading(st,'battery','直接供給配分','Direct supply allocation')
        field('allocation','PV・CHP直接供給配分【Allocation】','selectbox',prefix=prefix,options=list(ALLOC),format_func=ALLOC.get,help='直接供給量の帰属を変更します。発電運転制御ではありません。')


def compact_battery_fields():
    st.caption('劣化・高度制御・系統充電は未モデル化 / No degradation, advanced dispatch or grid charging.')
    field('battery_enabled','蓄電池を使用する【Include battery】','checkbox')
    if not s['battery_enabled']:
        st.caption('蓄電池なしで試算 / No battery.')
        return
    left,right=st.columns(2,gap='medium')
    with left:
        subheading(st,'battery','設備条件','Capacity & PCS')
        field('capacity','システム容量【Nominal capacity】 (kWh)',min_value=0.,step=10.,help='SOC補正前の容量 / Before capacity correction.')
        field('factor','容量補正係数【Capacity factor】 (%)',min_value=.01,max_value=100.,step=1.,help='充放電効率とは別。SOC予備容量の二重控除に注意 / Separate from efficiency; avoid double deduction.')
        field('pcs','蓄電池PCS定格【Rated power】 (kW)',min_value=0.,step=10.)
        subheading(st,'battery','充放電効率','Efficiencies')
        a,b=st.columns(2)
        field('eta_c','充電【Charge】 (%)',host=a,min_value=.01,max_value=100.,step=1.)
        field('eta_d','放電【Discharge】 (%)',host=b,min_value=.01,max_value=100.,step=1.)
    with right:
        subheading(st,'battery','SOC運転範囲','SOC operating range')
        field('minimum','SOC下限【Minimum】 (%)','slider',min_value=0.,max_value=100.,step=1.)
        field('maximum','SOC上限【Maximum】 (%)','slider',min_value=0.,max_value=100.,step=1.)
        st.caption('初期SOCは50%（範囲外は境界値） / Initial SOC is 50%, clamped to limits.')
        try:
            b,policy=make_battery(s)
            a,c=st.columns(2)
            a.metric('公称容量 / Nominal',f'{s["capacity"]:,.2f} kWh')
            c.metric('実効容量 / Effective',f'{b.capacity:,.2f} kWh')
            a,c=st.columns(2)
            a.metric('DOD',f'{100*(b.maximum-b.minimum):g}%')
            c.metric('使用可能 / Usable',f'{b.capacity*(b.maximum-b.minimum):,.2f} kWh')
            st.caption(f'初期蓄電量 / Initial stored energy: {b.capacity*b.initial:,.2f} kWh ({b.initial:.1%})')
        except ValueError:
            pass
    try:
        b,policy=make_battery(s)
        st.markdown(battery_diagram(b),unsafe_allow_html=True)
        st.caption(f'{policy} ｜ 往復効率 / Round-trip efficiency {100*b.eta_charge*b.eta_discharge:.2f}% ｜ SOC定義は暫定仕様')
        if b.initial!=.5:st.warning('初期SOCを範囲内に調整 / Initial SOC adjusted to nearest limit.')
    except ValueError as exc:st.error(str(exc))


def safe_error(exc):
    return f'入力・計算エラー / Input or calculation error: {exc}。データ・条件を確認 / Check data and settings.'

ERRORS=(ValueError,KeyError,TypeError,AttributeError,OSError,BadZipFile,InvalidFileException,AssertionError,OverflowError,IndexError,StopIteration,UnicodeError)


def prepared_input():
    gps=None
    if s['preset'] not in ('combined','legacy','demo') and s['pv']=='gps':
        if not live_enabled():raise ValueError('GPS自動取得無効 / GPS acquisition disabled.')
        gps=require_profile(s,ss.gps_session.active)
    key=source_signature(s,upload())
    if ss.prepared_cache and ss.prepared_cache[0]==key:return ss.prepared_cache[1]
    p=prepare(s,upload(),ss.source_cache,gps_profile=gps)
    ss.prepared_cache=(key,p)
    return p


def do_run(navigate=True):
    try:
        with st.spinner('需給計算中 / Calculating…'):
            started=perf_counter()
            p=prepared_input()
            new_result=compute(s,upload(),p)
            if ss.result is None or (new_result.output.timestamp.iloc[0]!=ss.result.output.timestamp.iloc[0] or new_result.output.timestamp.iloc[-1]!=ss.result.output.timestamp.iloc[-1]):
                ss.view={'month_from':1,'month_to':12,'day':None,'days':10}
            ss.result=new_result
            ss.run_duration=(new_result.signature, new_result.created, perf_counter()-started)
            ss.pdf_export=None;ss.export_cache=None;ss.verification_cache=None
            from simulation import BATTERY_FIELDS
            ss.result.prepared.basis['quick_guard']=signature({k:v for k,v in s.items() if k not in BATTERY_FIELDS and k not in ('annual_pv','annual_demand','annual_chp')},upload())
            ss.error=None
        if navigate:goto('results')
    except ERRORS as exc:
        ss.error=safe_error(exc);st.error(ss.error)

def chart(fig,key):
    st.plotly_chart(fig,use_container_width=True,theme=None,key=key,config={'displaylogo':False,'scrollZoom':key.startswith('detail_')})


def preview_block(p):
    x=p.frame
    st.success(f'入力確認完了：{len(x):,} コマ ｜ {p.basis["period"]}')
    cols=st.columns(3)
    for col,k,label in zip(cols,['demand_kwh','pv_kwh','chp_kwh'],['需要','PV発電','CHP発電']):col.metric(label,f'{x[k].sum():,.1f} kWh')
    st.caption(f'最大需要 / Peak demand: {2*x.demand_kwh.max():,.2f} kW · 欠損・重複 / Missing & duplicates: 0 (validated)')
    st.caption(f'{x.timestamp.iloc[0]:%Y/%m/%d %H:%M} ～ {x.timestamp.iloc[-1]:%Y/%m/%d %H:%M}（最終コマ開始）')
    y=x.iloc[:min(48,len(x))]
    fig=go.Figure()
    for k,label in [('demand_kwh','需要'),('pv_kwh','PV'),('chp_kwh','CHP')]:fig.add_scatter(x=y.timestamp,y=y[k]*2,name=label,line=dict(color=COLORS[k]))
    chart(finish(fig,'kW','date',250),'preview_plot')
    st.caption('入力プロファイル初日（30分平均電力）。蓄電池運転前。')
    for k in ('demand','pv','chp'):
        if p.basis.get(k+'_details'):
            with st.expander(k.upper()+' 検証情報 / Source validation'):
                st.json(p.basis[k+'_details'])
    st.download_button('標準化入力CSV【Processed input】',x.to_csv(index=False).encode('utf-8-sig'),'processed_inputs.csv','text/csv',key='preview_download')
    # Export separate energy vectors for reuse. For scaled PV, offer normalized weights (requires nonzero energy).
    a,b=st.columns(2)
    a.download_button('需要30分データ / Demand CSV',x[['timestamp','demand_kwh']].to_csv(index=False).encode('utf-8-sig'),'processed_demand.csv','text/csv',key='processed_demand')
    if x.pv_kwh.sum()>0 and s['pv'] in SCALABLE['pv'] and s['preset'] not in ('combined','legacy','demo'):
        t=x.timestamp.dt; v=pd.DataFrame({'month':t.month,'day':t.day,'hour':t.hour,'minute':t.minute,'pv_weight':x.pv_kwh/x.pv_kwh.sum()})
        b.download_button('PV正規化分布 / PV weights',v.to_csv(index=False).encode('utf-8-sig'),'processed_pv_weights.csv','text/csv',key='processed_pv')
    with st.expander('標準化データ（先頭48コマ）'):
        st.dataframe(x.head(48),hide_index=True,use_container_width=True)


def input_page():
    st.title('案件・入力条件【Project & inputs】')
    st.caption('Project & inputs ｜ 入力 → 確認 → 計算実行')
    security_notice(st)
    st.caption('初期入力値はサンプルです。 / Initial values are examples, not design conditions.')
    if ss.pop('mode_reset',False):st.warning('利用できない旧設定を初期選択に戻しました。再確認してください。 / Unavailable previous choices were reset; review inputs before running.')
    with st.container(border=True):
        section(st,'project','01　案件情報','Project information')
        a,b=st.columns(2)
        field('project','案件名【Project name】','text_input',host=a,placeholder='例：〇〇工場 蓄電池導入検討')
        field('scenario','試算ケース名【Scenario】','text_input',host=b,placeholder='例：Case A')
        field('location','所在地【Location】','text_input',host=a,placeholder='都道府県・市町村')
        field('year','対象年【Year】','selectbox',host=b,options=list(range(2018,2036)),help='JST calendar: 17,520 or 17,568 intervals.')
        with st.expander('詳細情報（任意）【Optional details】'):
            a,b=st.columns(2)
            if s['preset'] in ('combined','legacy','demo'):
                field('region','地域【Region】','selectbox',host=b,options=['未指定']+list(REGION_NAMES))
                field('facility','施設種別【Facility type】','selectbox',host=a,options=list(FACILITIES),format_func=lambda v:v+' / '+FACILITIES[v])
            field('project_id','案件番号【Project ID】','text_input',host=a)
            field('engineer','試算担当者【Engineer】','text_input',host=b)
            field('facility_name','施設名【Facility name】','text_input')
            field('voltage','電圧区分【Voltage class】','selectbox',options=['未指定','低圧','高圧','特別高圧'],format_func=lambda v:v+' / '+{'未指定':'Unspecified','低圧':'Low voltage','高圧':'High voltage','特別高圧':'Extra-high voltage'}[v])
            field('pv_capacity_note','PV容量（参考・kWp）【PV capacity, reference】','text_input',help='参考情報のみ。発電量の計算には使用しません。')
            field('remarks','備考・試算目的【Remarks】','text_area')
        st.caption('案件情報は任意。結果・出力に反映されます。 / Optional dummy project details appear in outputs.')
    if developer_tools():
        with st.expander('開発者用・検証機能【Developer tools】'):
            if s['preset'] not in ('custom','combined','legacy','demo'):s['preset']='custom'
            field('preset','検証モード【Verification mode】','selectbox',options=['custom','combined','legacy','demo'],format_func=lambda k:PRESETS[k][0])
            st.caption('検証用。実案件データは承認済みローカル環境のみ / Regression only; sensitive data never on external cloud.')
    section(st,'method','02　発電・需要データ','Generation & demand')
    if s['preset'] in ('combined','legacy','demo'):import_controls()
    else:source_cards()
    with st.container(border=True):
        section(st,'battery','03　蓄電池・運転条件','Battery & operation')
        if s['preset'] in ('combined','legacy','demo'):battery_fields()
        else:compact_battery_fields()
    section(st,'review','04　入力確認・計算実行','Review & run')
    blocked=missing_methods(s) if s['preset'] not in ('combined','legacy','demo') else []
    if s['preset'] in ('combined','legacy') and not upload():blocked.append('入力ファイル未選択 / Missing file')
    if s['preset'] not in ('combined','legacy','demo'):
        for k in ('pv','demand','chp'):
            if s[k] in FILE_METHODS[k]:
                required=['nedo_weather','nedo_tilted'] if s[k]=='nedo_raw' else [k]
                if any(n not in ss.uploads for n in required):blocked.append(k+' ファイル未選択 / Missing file')
    if s['preset'] not in ('combined','legacy','demo') and s['pv']=='gps' and not gps_ready():blocked.append('GPSプロファイル未取得・無効 / Matching GPS profile required or disabled')
    if s['preset'] not in ('combined','legacy','demo'):
        if s['pv']=='regional':
            from source_profiles import regional_path
            try:regional_path(s['region'])
            except ValueError as exc:blocked.append(str(exc))
        if s['demand']=='facility' and s['facility'] not in PATTERNS:blocked.append('施設未選択 / Select facility')
    subheading(st,'review','入力確認','Input completeness')
    if blocked:st.warning('未対応・不足の入力 / Unsupported or missing input: '+' / '.join(blocked))
    else:st.caption('必要入力あり。数値・暦の検証は計算時に実施 / Required sources selected; numeric and calendar validation on run.')
    a,b=st.columns(2)
    if a.button('入力確認【Preview】',disabled=bool(blocked),use_container_width=True):
        try:
            if not (s['preset']=='legacy' and s['saved_battery']):make_battery(s)
            with st.spinner('入力データを確認中…'):ss.preview=(sig(),prepared_input())
        except ERRORS as exc:st.error(safe_error(exc))
    if ss.preview and ss.preview[0]==sig():preview_block(ss.preview[1])
    if b.button('計算実行【Run】',type='primary',disabled=bool(blocked),use_container_width=True):do_run()
    if ss.result and st.button('前回の試算結果を表示【Previous results】'):goto('results')


def period_label(r):return '年間' if r.prepared.basis['period']=='暦年全体' else '期間'


def stale(r):return r.signature!=sig()


def context(r):
    mode=PRESETS[r.settings['preset']][0] if r.settings['preset'] in ('combined','legacy','demo') else '個別データ入力 / Independent inputs'
    st.caption(f'V{VERSION} ｜ {r.settings["project"] or "案件名未設定"} / {r.settings["scenario"] or "ケース名未設定"} ｜ {mode}')
    st.caption(f'{r.output.timestamp.iloc[0]:%Y/%m/%d %H:%M} ～ {r.output.timestamp.iloc[-1]:%Y/%m/%d %H:%M}（最終コマ開始）｜ {len(r.output):,} コマ ｜ 計算日時 {r.created}')
    st.caption('入力根拠 / Input basis：需要 '+r.prepared.basis['demand']+' ｜ PV '+r.prepared.basis['pv']+' ｜ CHP '+r.prepared.basis['chp'])
    if stale(r):st.warning('条件が変更されています。表示・出力は前回計算時の条件です。再計算してください。 / Settings changed; displayed results are from the last run.')
    else:st.success('計算完了 / Results up to date')
    duration=ss.get('run_duration')
    if duration and duration[:2]==(r.signature,r.created):st.caption(f'計算・入力準備 / Calculation & input preparation: {duration[2]:.2f} s')
    st.caption('数値整合性 / Numerical checks: '+('PASS' if all(abs(v)<=1e-6 for v in r.checks.values()) else 'FAIL')+' · 工学承認とは異なります / Not engineering approval.')
    if r.settings['preset']=='legacy':st.info('既存Excel比較用2018年暦。元の観測日・料金日付ではありません。')
    elif r.settings['preset']!='combined':st.info('社内レビュー：入力根拠・暫定モデルを確認。設計確定用ではありません。 / Internal review; check source basis and assumptions.')
    else:st.caption('入力ファイルのデータ品質に依存します。設計利用前に確認してください。')


def quick(r):
    st.markdown('### 条件調整 / Quick adjustment')
    # Only allow quick edits of scalable totals and dispatch settings. Source selection changes must be reviewed.
    # compare actual uploaded-file signature using baseline settings; ignore quick fields
    def guard(settings):
        from simulation import BATTERY_FIELDS
        return signature({k:v for k,v in settings.items() if k not in BATTERY_FIELDS and k not in ('annual_pv','annual_demand','annual_chp')},upload())
    if guard(s)!=r.prepared.basis.get('quick_guard',guard(r.settings)):
        st.warning('入力方式・データが変更済み。入力ページから再実行 / Source changed; run from Inputs.')
        if st.button('入力ページへ / Inputs',key='quick_back'):goto('input')
        return
    auto=st.toggle('自動再計算 / Auto calculate',key='auto_calc')
    if s['preset'] not in ('combined','legacy','demo'):
        for k,label in [('demand','年間需要【Demand】'),('pv','年間PV【PV】'),('chp','年間CHP【CHP】')]:
            if s[k] in SCALABLE[k]:annual_field(k,label+' (kWh/年)','quick')
    battery_fields('quick',r.prepared.legacy_battery)
    clicked=st.button('再計算【Recalculate】',type='primary',use_container_width=True,key='quick_run')
    if clicked or (auto and stale(r) and ss.get('attempted_sig')!=sig()):
        ss.attempted_sig=sig();do_run(navigate=False)
    if ss.error:st.caption('前回有効結果を保持 / Last valid results retained.')
    elif stale(ss.result):st.caption('条件変更済 / Recalculate to apply.')
    else:st.caption('計算完了 / Up to date')

def kpi(host,title,accent,value,unit,rows):
    mini=''.join(f'<div class="ss-mini"><span>{k}</span><strong>{v}</strong></div>' for k,v in rows)
    host.markdown(f'<div class="ss-kpi" style="border-top:4px solid {accent}"><div class="ss-kpi-title" style="color:{accent}">{title}</div><div class="ss-kpi-big">{value}</div><div class="ss-unit">{unit}</div>{mini}</div>',unsafe_allow_html=True)


def dashboard(r):
    x=r.report; sums=x[ENERGY].sum(); b=r.battery; period=period_label(r); unit='kWh/年' if period=='年間' else 'kWh/期間'
    a,c,d=st.columns(3)
    kpi(a,'需要【Demand】','#304675',f'{sums.demand_kwh:,.1f}',unit,[('平均電力',f'{2*x.demand_kwh.mean():,.2f} kW'),('最大需要',f'{2*x.demand_kwh.max():,.2f} kW')])
    gen_parts=[('PV発電 / PV',sums.pv_kwh,COLORS['pv_kwh']),('CHP発電 / CHP',sums.chp_kwh,COLORS['chp_kwh'])]
    gen_bars=''.join(f'<span style="width:{100*v/sums.generation_kwh:.6f}%;background:{color}"></span>' for _,v,color in gen_parts if sums.generation_kwh>0 and v>0)
    gen_labels=''.join(f'<div style="flex:1;min-width:110px;color:{color};font-weight:650"><div>{label}</div><div style="font-size:1.13rem">{v:,.1f} <small>kWh</small></div></div>' for label,v,color in gen_parts)
    c.markdown(f'<div class="ss-kpi" style="border-top:4px solid {COLORS["pv_kwh"]}"><div class="ss-kpi-title" style="color:#304675">発電【Generation】</div><div class="ss-kpi-big">{sums.generation_kwh:,.1f}</div><div class="ss-unit">{unit}</div><div style="display:flex;background:#E8EDF3;height:10px;border-radius:7px;overflow:hidden;margin:9px 0">{gen_bars}</div><div style="display:flex;gap:10px;flex-wrap:wrap">{gen_labels}</div></div>',unsafe_allow_html=True)
    d.markdown(f'''<div class="ss-kpi" style="border-top:4px solid #305B9A"><div class="ss-kpi-title" style="color:#305B9A">系統連系【Grid】</div><div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px"><div style="flex:1;min-width:95px;background:#EDF2FA;border-radius:7px;padding:8px"><div class="ss-unit">買電 · Import</div><strong style="font-size:clamp(1rem,1.5vw,1.45rem);color:#305B9A">{sums.buy_kwh:,.1f}</strong><div class="ss-unit">{unit}</div></div><div style="flex:1;min-width:95px;background:#FDF2EF;border-radius:7px;padding:8px"><div class="ss-unit">売電 · Export</div><strong style="font-size:clamp(1rem,1.5vw,1.45rem);color:#B54536">{sums.sell_kwh:,.1f}</strong><div class="ss-unit">{unit}</div></div></div><div class="ss-mini"><span>最大買電</span><strong>{2*x.buy_kwh.max():,.2f} kW</strong></div></div>''',unsafe_allow_html=True)
    a,c=st.columns([1,1])
    kpi(a,'蓄電池【Battery】','#26815B',f'{b.capacity*(b.maximum-b.minimum):,.2f}','使用可能容量 (kWh)',[('実効容量 / PCS',f'{b.capacity:,.1f} kWh / {b.pcs:,.1f} kW'),('充電 / 放電',f'{sums.charge_kwh:,.1f} / {sums.discharge_kwh:,.1f} kWh'),('蓄電池損失',f'{sums.loss_kwh:,.2f} kWh'),('初期 / 終了蓄電量',f'{b.capacity*b.initial:,.2f} / {x.soc_kwh.iloc[-1]:,.2f} kWh')])
    share=f'{100*sums.self_kwh/sums.demand_kwh:.1f}%' if sums.demand_kwh>0 else '—'
    kpi(c,'エネルギー指標【Performance】','#304675',share,'非系統供給率 · Non-grid supply',[(f'<span style="color:{COLORS["pv_direct_kwh"]};font-weight:650">PV直接供給</span>',f'{sums.pv_direct_kwh:,.1f} kWh'),(f'<span style="color:{COLORS["chp_direct_kwh"]};font-weight:650">CHP直接供給</span>',f'{sums.chp_direct_kwh:,.1f} kWh'),('非系統供給量',f'{sums.self_kwh:,.1f} kWh'),('終了SOC / 収支誤差',f'{x.soc_pct.iloc[-1]:.1f}% / {x.balance_error_kwh.abs().max():.1e} kWh')])
    with st.container(border=True):
        st.markdown('### 需要の供給源構成【Demand supply mix】')
        if sums.demand_kwh>0:
            parts=[('PV直接 / PV',sums.pv_direct_kwh,COLORS['pv_direct_kwh']),('CHP直接 / CHP',sums.chp_direct_kwh,COLORS['chp_direct_kwh']),('放電 / Battery',sums.discharge_kwh,COLORS['discharge_kwh']),('買電 / Grid',sums.buy_kwh,COLORS['buy_kwh'])]
            a,c=st.columns([1,1.25])
            with a:chart(supply_donut(float(sums.self_kwh),float(sums.buy_kwh)),'supply_donut')
            with c:
                st.markdown(f'<div style="color:#26815B;font-weight:700;font-size:1.12rem">● 非系統供給【Non-grid】</div><div class="ss-kpi-big">{sums.self_kwh:,.1f} kWh</div><div style="color:#305B9A;font-weight:700;font-size:1.12rem">● 系統供給【Grid】</div><div class="ss-kpi-big">{sums.buy_kwh:,.1f} kWh</div>',unsafe_allow_html=True)
            bars=''.join(f'<span style="width:{100*v/sums.demand_kwh:.6f}%;background:{color}"></span>' for _,v,color in parts if v>0)
            labels=''.join(f'<span style="color:{color if label!="買電 / Grid" else "#305B9A"};font-weight:650">● {label} {100*v/sums.demand_kwh:.1f}%</span>' for label,v,color in parts)
            st.markdown(f'<div style="display:flex;height:15px;border-radius:7px;overflow:hidden;margin:8px 0">{bars}</div><div style="display:flex;gap:16px;flex-wrap:wrap;font-size:.92rem">{labels}</div>',unsafe_allow_html=True)
        else:st.caption('需要0 kWhのため供給構成比は算出しません。 / No demand; ratio not applicable.')
        st.caption('非系統供給＝需要−買電。初期蓄電量・CHPを含むため再エネ率とは異なります。')
    st.subheader('蓄電池導入効果【Battery installation effect】')
    if r.comparison:
        rows=[(name,float(r.comparison[key]),float(value),u) for name,key,value,u in [('買電量 / Grid import','buy_kwh',sums.buy_kwh,'kWh'),('売電量 / Grid export','sell_kwh',sums.sell_kwh,'kWh'),('最大買電電力 / Peak import','peak_buy_kw',2*x.buy_kwh.max(),'kW')]]
        a,b,c=st.columns(3)
        for col,(name,base,current,unit) in zip((a,b,c),rows):
            col.metric(name,f'{base-current:,.1f} {unit}',f'{100*(base-current)/base:.1f}% reduction' if base>0 else 'N/A',delta_color='off')
        st.caption('電力量・電力の比較。金銭的効果ではありません / Energy and power only; not financial savings.')
        with st.expander('比較グラフ・数値【Comparison chart & data】'):
            st.markdown(comparison_html(rows),unsafe_allow_html=True)
            st.dataframe(pd.DataFrame([(n,round(a,3),round(b,3),round(a-b,3),u) for n,a,b,u in rows],columns=['指標','蓄電池なし','蓄電池あり','減少量','単位']),hide_index=True,use_container_width=True)
        st.caption('同じ入力プロファイルで比較。初期蓄電量の影響を含みます。売電減少は必ずしも経済的メリットではありません。')
    else:st.info('蓄電池の有効容量とPCS出力が正の場合に比較を表示します。条件調整で蓄電池を設定してください。')


def charts(r):
    x=r.report
    st.subheader('時刻別平均【Average daily profile】')
    months=sorted(x.timestamp.dt.month.unique().tolist())
    a,b=st.columns(2)
    if ss.view['month_from'] not in months:ss.view['month_from']=months[0]
    lo=a.selectbox('開始月【From month】',months,index=months.index(ss.view['month_from']),format_func=lambda m:f'{m}月',key='average_lo')
    ends=[m for m in months if m>=lo]
    if ss.view['month_to'] not in ends:ss.view['month_to']=ends[-1]
    # For dependent end-month options, use a distinct widget key to avoid stale invalid values.
    hi=b.selectbox('終了月【To month】',ends,index=ends.index(ss.view['month_to']),format_func=lambda m:f'{m}月',key=f'average_hi_{lo}')
    ss.view.update(month_from=lo,month_to=hi)
    avg=average_profile(x[x.timestamp.dt.month.between(lo,hi)])
    a,b=st.columns(2)
    with a:
        st.markdown('**① 時刻別平均・需給／蓄電池運転【Average operation】**');chart(operation_chart(avg,avg.index.tolist()),'avg_op')
    with b:
        st.markdown('**② 時刻別平均・需要の供給源構成【Average supply mix】**');chart(supply_chart(avg,avg.index.tolist()),'avg_mix')
    st.caption('指定月の各30分時刻の平均電力（kW）。蓄電量はkWh。複数年は同じ月を集計。')
    st.subheader('③ 月別需給結果【Monthly results】')
    chart(supply_chart(r.monthly,r.monthly.index.strftime('%Y-%m').tolist(),monthly=True),'monthly_mix')
    st.caption('積上げ＝PV直接供給＋CHP直接供給＋放電＋買電。発電・売電の線は別表示。単位：kWh。')
    st.subheader('詳細需給【Detailed operation】')
    first,last=x.timestamp.iloc[0].date(),x.timestamp.iloc[-1].date()
    a,b=st.columns(2)
    if ss.view['day'] is None or not first<=ss.view['day']<=last:ss.view['day']=first
    day=a.date_input('対象日【Start date】',ss.view['day'],min_value=first,max_value=last,key=f'detail_day_{first}_{last}')
    options=[1,3,7,10,14,30,60,100,'all']
    days=b.selectbox('表示日数【Days】',options,index=options.index(ss.view['days']),key='detail_days',format_func=lambda v:'全期間 / All' if v=='all' else str(v))
    ss.view.update(day=day,days=days)

##Modified
    start = first if days == 'all' else day
    end = last + pd.Timedelta(days=1) if days == 'all' else min(
        pd.Timestamp(day) + pd.Timedelta(days=days),
        pd.Timestamp(last) + pd.Timedelta(days=1)
    )

    # Display only the selected period to improve rendering speed.
    mask = (
        (x.timestamp >= pd.Timestamp(start)) &
        (x.timestamp < pd.Timestamp(end))
    )
    p = power_frame(x.loc[mask])

    st.caption('選択期間を表示 / Selected period display.')

    # p=power_frame(x)
    # start=first if days=='all' else day
    # end=last+pd.Timedelta(days=1) if days=='all' else min(pd.Timestamp(day)+pd.Timedelta(days=days),pd.Timestamp(last)+pd.Timedelta(days=1))
    # st.caption('全データ保持・ズーム/ドラッグ可能 / Full data, drag or zoom to inspect.')
    st.markdown('**④ 発電・蓄電池・系統連系状況【Detailed operation】**');chart(time_navigation(operation_chart(p,p.timestamp,kind='date'),start,end),'detail_op')
    st.markdown('**⑤ 需要の供給源構成【Detailed supply mix】**');chart(time_navigation(supply_chart(p,p.timestamp,kind='date'),start,end),'detail_mix')
    st.markdown('**⑥ 蓄電池SOC推移【SOC profile】**')
    fig=soc_chart(p)
    if r.battery.capacity>0:
        for y in (r.battery.minimum*100,r.battery.maximum*100):fig.add_hline(y=y,line_dash='dot',line_color='#94A3B8')
    chart(time_navigation(fig,start,end),'detail_soc')


def results_page(r):
    st.title('試算結果【Simulation results】',anchor='results-top')
    if ss.pop('scroll_results_top',False):
        # Same-origin Streamlit iframe, best-effort only; no state or network access.
        import streamlit.components.v1 as components
        components.html("""<script>
        let attempts=0;
        function topResult(){
          try {const target=window.parent.document.getElementById('results-top');
            if(target){target.scrollIntoView({block:'start',behavior:'instant'});return;}
          } catch(e){return;}
          if(++attempts<10)setTimeout(topResult,100);
        } topResult();</script>""",height=0)
    if stale(r):st.warning('条件変更済・前回結果を表示 / Settings changed; showing last result.')
    else:st.success('計算完了 / Results up to date')
    if not all(abs(v)<=1e-6 for v in r.checks.values()):st.error('数値整合性 NG / Numerical check failed. Review Validation.')
    else:st.caption('数値整合性 PASS・工学承認ではありません / Numerical checks PASS; not engineering approval.')
    if r.settings['preset']=='legacy':st.caption('既存Excel比較用2018年暦 / 2018 calendar for Excel regression only.')
    else:st.caption('社内レビュー用・設計確定用ではありません / Internal review only; not for design approval.')
    dashboard(r)
    with st.expander('計算日時・入力根拠・整合性【Run details & checks】'):
        context(r)
    with st.spinner('グラフ準備中 / Preparing charts…'):charts(r)
    with st.expander('試算根拠・適用条件【Basis & conditions】'):
        basis_table(r)
    st.markdown('[↑ 試算結果の先頭へ / Back to results summary](#results-top)')


def basis_table(r):
    b=r.battery
    table([('案件名【Project name】',r.settings['project'] or '未設定'),('施設種別【Facility type】',r.settings['facility']),('所在地【Location】',r.settings['location'] or '未設定'),('担当者',r.settings['engineer'] or '未設定'),('需要データ',r.prepared.basis['demand']),('PVデータ',r.prepared.basis['pv']),('CHPデータ',r.prepared.basis['chp']),('対象暦',r.prepared.basis['calendar']),('入力ファイル',r.prepared.basis.get('file','なし')),('システム容量', 'Excel保存値はSOC基準容量' if r.used_saved_battery else f'{r.settings["capacity"] if r.settings["battery_enabled"] else 0:g} kWh'),('容量補正係数','Excel保存値（再補正なし）' if r.used_saved_battery else f'{r.settings["factor"]:g}%'),('実効容量・PCS',f'{b.capacity:g} kWh / {b.pcs:g} kW'),('SOC範囲',f'{b.minimum:.1%}–{b.maximum:.1%}'),('初期SOC',r.initial_policy+f'（{b.initial:.1%}）'),('充電／放電効率',f'{b.eta_charge:.1%} / {b.eta_discharge:.1%}'),('配分',ALLOC[r.allocation]),('備考',r.settings['remarks'] or 'なし')])


def data_page(r):
    st.title('詳細データ・検証【Data & validation】');context(r)
    st.subheader('試算根拠・適用条件【Basis & conditions】');basis_table(r)
    for k in ('demand','pv','chp'):
        if r.prepared.basis.get(k+'_details'):
            with st.expander(k.upper()+' 入力検証 / Source validation'):
                st.json(r.prepared.basis[k+'_details'])
    active=ss.gps_session.active
    if active is not None and r.prepared.basis.get('pv_details',{}).get('profile_sha256')==active.token:
        metpv_export_block(active,r,'validation')
    st.subheader('計算検証【Validation】')
    names=['AC側収支誤差','需要供給収支誤差','蓄電量収支誤差','SOC制約超過','PCS制約超過','期間全体収支誤差']
    st.dataframe(pd.DataFrame([(n,f'{v:.3e}','OK' if abs(v)<=1e-6 else 'NG') for n,v in zip(names,r.checks.values())],columns=['検証項目','誤差 (kWh)','判定']),hide_index=True,use_container_width=True)
    st.caption('内部整合性の確認。実測・Excelとの全コマ比較やモデル妥当性を保証するものではありません。')
    st.subheader('月別集計【Monthly summary】');st.dataframe(r.monthly.round(3),use_container_width=True)
    with st.expander('標準化入力（先頭100コマ）'):st.dataframe(r.prepared.frame.head(100),hide_index=True,use_container_width=True)
    with st.expander('30分計算結果（先頭100コマ）'):st.dataframe(r.output.head(100),hide_index=True,use_container_width=True)
    if r.prepared.reference:
        with st.expander('既存Excel保存値（参考・今回計算とは別）'):
            ref=r.prepared.reference
            for title,key in [('案件情報','info'),('需給指標','energy'),('料金比較条件','tariff'),('顧客目線','customer'),('事業収支','business')]:
                st.markdown('**'+title+'**');table(ref[key])
            st.warning('料金・事業収支はExcel保存値。今回の計算には連動しません。')


def export_page(r):
    st.title('レポート・出力【Reports & export】');context(r)
    st.subheader('データダウンロード【Downloads】')
    st.caption('すべて前回の計算結果と適用条件に対応します。CSVの内部列名は既存互換の英語です。')
    key=(r.signature,r.created)
    if not ss.export_cache or ss.export_cache[0]!=key:
        with st.spinner('出力データ準備中 / Preparing report data…'):
            ss.export_cache=(key,r.output.to_csv(index=False).encode('utf-8-sig'),r.monthly.to_csv().encode('utf-8-sig'),r.prepared.frame.to_csv(index=False).encode('utf-8-sig'),json.dumps(metadata(r),ensure_ascii=False,indent=2).encode('utf-8'))
    _,results_csv,monthly_csv,inputs_csv,basis_json=ss.export_cache
    a,b=st.columns(2)
    a.download_button('30分計算結果【Results CSV】',results_csv,filename(r,'results','csv'),'text/csv',use_container_width=True)
    b.download_button('月別集計【Monthly CSV】',monthly_csv,filename(r,'monthly','csv'),'text/csv',use_container_width=True)
    a.download_button('標準化入力【Inputs CSV】',inputs_csv,filename(r,'inputs','csv'),'text/csv',use_container_width=True)
    b.download_button('試算条件・検証【Basis JSON】',basis_json,filename(r,'basis','json'),'application/json',use_container_width=True)
    st.subheader('PDF報告書【Landscape A4】')
    st.caption('前回計算のスナップショットから静的グラフを作成。手動ズームではなく共通期間設定を使用 / Static charts use shared date controls, not individual mouse zoom.')
    pdf_key=(r.signature,r.created,ss.view['month_from'],ss.view['month_to'],ss.view['day'],ss.view['days'])
    if st.button('PDF作成【Generate PDF】',key='pdf_generate'):
        try:
            from report_pdf import build_pdf
            with st.spinner('PDF作成中 / Generating PDF…'):
                ss.pdf_export=(pdf_key,build_pdf(r,*pdf_key[2:]))
        except Exception as exc:st.error('PDF作成エラー / PDF generation error: '+str(exc))
    if ss.get('pdf_export') and ss.pdf_export[0]==pdf_key:
        st.download_button('PDF報告書ダウンロード【Download PDF】',ss.pdf_export[1],filename(r,'report','pdf'),'application/pdf',key='pdf_download')
    st.info('既存Excel出力・料金・JEPXは開発予定 / Legacy workbook export and finance planned.')
    st.subheader('試算概要【Simulation report】')
    st.caption('既存Excelの試算概要に合わせた表示。数値は今回の計算スナップショットに対応します。')
    for title,rows in report_sections(r):
        with st.expander(title,expanded=title[:2] in ('01','02','03','04')):
            table(rows,('項目 / Item','今回の試算 / Current result'))
    if r.prepared.reference:
        st.subheader('既存Excel保存値【Saved reference only】')
        st.warning('以下は保存済みExcelの参考値です。今回の試算結果・料金計算ではありません。')
        for title,key in [('試算情報・概要 / Information','info'),('需給指標 / Energy','energy'),('料金比較条件 / Tariff','tariff'),('顧客目線 / Customer','customer'),('事業収支 / Business','business')]:
            with st.expander(title):table(r.prepared.reference[key],('項目 / Item','Excel保存値 / Saved value'))

def reset_session():
    for k in ('pv','demand','chp','nedo_weather','nedo_tilted','combined','legacy'):
        ss['upload_epoch_'+k]=ss.get('upload_epoch_'+k,0)+1
    ss.uploads={};ss.source_cache={};ss.gps_session=GPSSession();ss.gps_error=None;ss.prepared_cache=None;ss.preview=None;ss.result=None;ss.error=None;ss.pdf_export=None;ss.attempted_sig=None;ss.draft=user_defaults();ss.view={'month_from':1,'month_to':12,'day':None,'days':10};ss.run_duration=None;ss.template_cache={};ss.csv_template_cache={};ss.verification_cache=None;ss.export_cache=None
    ss.confirm_clear=False;goto('input')

with st.sidebar:
    st.markdown('### メニュー / Menu')
    if ss.get('nav') not in PAGES:ss.nav='home'
    page=st.radio('Navigation',list(PAGES),format_func=PAGES.get,key='nav',label_visibility='collapsed')
    if page=='results' and ss.get('last_page')!='results':ss.scroll_results_top=True
    ss.last_page=page
    if page=='results' and ss.result:
        st.divider();quick(ss.result)
    st.divider()
    if ss.result:st.caption('前回計算結果あり / Last result available' if not stale(ss.result) else '前回結果あり・条件変更済 / Results outdated')
    else:st.caption('未計算 / Not calculated')
    if st.button('入力・結果を消去 / Clear session data',key='clear_all'):ss.confirm_clear=True
    if ss.get('confirm_clear'):
        st.warning('入力・取込・取得データ・結果を消去し、ダミー例に戻します / Clear inputs, files, acquired profiles and results and restore dummy defaults?')
        a,b=st.columns(2)
        if a.button('消去 / Clear',key='clear_yes'):reset_session()
        if b.button('取消 / Cancel',key='clear_no'):ss.confirm_clear=False;st.rerun()
    st.divider();feedback(st)
    st.divider();st.caption(f'社内レビュー版 V{VERSION} · {ISSUE_DATE} / Internal review & feedback only')
    st.caption('⚠️ 外部クラウド・ダミーデータ専用 / External cloud: dummy data only. No customer or confidential data.')
    st.caption('料金計算・JEPX未実装 / Finance & JEPX planned')

if page=='home':
    manual=ROOT/'manuals/SmartSolar_User_Manual.pdf'
    welcome_page(st,goto,manual.read_bytes() if manual.is_file() else None)
    if st.button('サンプルデータで試算する【Try a sample simulation】'):
        ss.confirm_dummy = True

    if ss.get('confirm_dummy', False):
        st.warning(
            '現在の入力条件と試算結果がリセットされます。'
            ' / Existing inputs and results will be reset.'
        )

        a, b = st.columns(2)

        if a.button('読込・試算開始【Load & start】',
                    key='dummy_yes'):
            ss.confirm_dummy = False
            reset_session()

        if b.button('取消【Cancel】', key='dummy_no'):
            ss.confirm_dummy = False
            st.rerun()
elif page=='input':input_page()
elif ss.result is None:
    st.title(PAGES[page][4:]);st.info('最初に案件・入力条件ページで計算を実行してください。 / Run a simulation from Inputs first.')
    if st.button('入力ページへ【Inputs】'):goto('input')
elif page=='results':results_page(ss.result)
elif page=='data':data_page(ss.result)
else:export_page(ss.result)
