"""SMART SOLAR V0.3a — guided input, explicit runs, snapshot-based results."""
from copy import deepcopy
import json
import hashlib
from zipfile import BadZipFile
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from openpyxl.utils.exceptions import InvalidFileException
from engine import Battery
from input_methods import PRESETS, REGISTRY, missing_methods
from profiles import template_csv
from simulation import DEFAULTS, VERSION, prepare, compute, make_battery, signature, metadata
from reporting import average_profile, power_frame, ENERGY
from labels import L, ALLOC, CHP
from ui import brand, operation_chart, supply_chart, soc_chart, finish, COLORS

st.set_page_config(page_title='需給シミュレーション | SMART SOLAR', layout='wide', initial_sidebar_state='expanded')
brand(st)
ss=st.session_state
if 'draft' not in ss:
    ss.draft=deepcopy(DEFAULTS)
    ss.uploads={}
    ss.result=None
    ss.preview=None
    ss.error=None
s=ss.draft
PAGES={'input':'01  案件・入力条件','results':'02  試算結果','data':'03  詳細データ・検証','export':'04  レポート出力'}
if 'go_to' in ss:
    ss.nav=ss.pop('go_to')


def goto(page):
    ss.go_to=page
    st.rerun()


def upload():
    return ss.uploads.get(s['preset']) if s['preset'] in ('combined','legacy') else None


def sig():
    return signature(s,upload())


def change_field(name,key):
    s[name]=ss[key]
    if name=='preset':
        s.update(PRESETS[s[name]][1])


def field(name, label, typ='number_input', prefix='input', host=st, **kwargs):
    """Persist values independently of page-specific widget lifetime."""
    key=f'w_{prefix}_{name}'
    ss[key]=s[name]
    return getattr(host,typ)(label,key=key,on_change=change_field,args=(name,key),**kwargs)


def method_choice(name, group, label, choices, default_map, prefix='input'):
    """Switch available-data category without duplicating the method registry."""
    key=f'w_{prefix}_{name}_{group}'
    current=next((g for g,ids in choices.items() if s[name] in ids),next(iter(choices)))
    ss[key]=current
    def changed():
        s[name]=default_map[ss[key]]
    return st.selectbox(label,list(choices),key=key,on_change=changed)


def fmt_method(name,k):
    m=REGISTRY[name][k]
    return m.label if m.available else m.label+f'（開発予定 V{m.release}）'


def annual_field(k,label,prefix='input',host=st):
    return field('annual_'+k,label,prefix=prefix,host=host,min_value=0.,step=1000.,format='%.1f')


def table(rows, labels=('項目','内容')):
    st.dataframe(pd.DataFrame(rows,columns=list(labels)),hide_index=True,use_container_width=True)


def template(kind, caption='入力形式サンプル（CSV）'):
    st.download_button(caption,template_csv(kind),file_name=f'{kind}_template.csv',mime='text/csv',key='tpl_'+kind)
    st.caption('1日分の記入例。年間試算には全期間のデータを準備してください。開始時刻（JST）、各コマの電力量 kWh。')


def method_status(k):
    m=REGISTRY[k][s[k]]
    if m.available:
        if m.guidance:st.caption(m.guidance)
    else:
        st.warning(f'開発予定 V{m.release}：{m.guidance or m.label}。現在は年間入力（簡易分布）を選択してください。')
        if m.template:template(m.template,'標準形式の記入例をダウンロード')


def source_cards():
    with st.container(border=True):
        st.markdown('#### 太陽光発電【PV】')
        groups={'年間発電量':['math','regional','site'],'1時間発電データ':['hourly'],'30分発電データ':['normalized'],'設備容量から推定':['capacity'],'PVなし':['none']}
        g=method_choice('pv','source','保有データ',groups,{k:v[0] for k,v in groups.items()})
        if g=='年間発電量':
            annual_field('pv','年間PV発電量 (kWh/年)')
            field('pv','発電分布方法','selectbox',prefix='pv_dist',options=groups[g],format_func=lambda v:fmt_method('pv',v))
        method_status('pv')
    with st.container(border=True):
        st.markdown('#### 需要電力量【Demand】')
        groups={'年間需要量':['daytime','constant','reference'],'月別需要量':['monthly'],'需要生データ':['raw'],'30分正規化済データ':['normalized'],'1時間需要データ':['hourly']}
        g=method_choice('demand','source','保有データ',groups,{k:v[0] for k,v in groups.items()})
        if g=='年間需要量':
            annual_field('demand','年間需要電力量 (kWh/年)')
            field('demand','需要パターン','selectbox',prefix='demand_dist',options=groups[g],format_func=lambda v:fmt_method('demand',v))
        method_status('demand')
    with st.container(border=True):
        st.markdown('#### CHP発電【CHP】')
        field('chp','保有データ','selectbox',options=list(REGISTRY['chp']),format_func=lambda v:fmt_method('chp',v))
        if s['chp']=='annual':
            annual_field('chp','年間CHP発電量 (kWh/年)')
            hours=(pd.Timestamp(year=s['year']+1,month=1,day=1)-pd.Timestamp(year=s['year'],month=1,day=1)).days*24
            st.caption(f'年間平均出力：{s["annual_chp"]/hours:,.2f} kW')
        method_status('chp')


def import_controls():
    mode=s['preset']
    if mode=='demo':
        st.info('V0.2のサンプルデータ（2026年）を再現します。実案件ではありません。')
        if st.button('V0.2の蓄電池条件を設定',key='demo_defaults'):
            s.update(battery_enabled=True,capacity=120.,factor=100.,pcs=60.,minimum=30.,maximum=100.,eta_c=95.,eta_d=95.,allocation='proportional',import_chp='input')
            st.rerun()
    else:
        f=st.file_uploader('保存済みExcel結果 (.xlsx)' if mode=='legacy' else '標準形式データ (CSV / XLSX)',type=['xlsx'] if mode=='legacy' else ['csv','xlsx'],key=f'upload_{mode}_{ss.get("upload_epoch_"+mode,0)}')
        if f is not None:
            ss.uploads[mode]=(f.name,f.getvalue())
        if upload():
            st.caption('選択中：'+upload()[0])
            if st.button('ファイル選択を解除',key='clear_'+mode):
                ss.uploads.pop(mode,None)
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
    field('import_chp','CHP運転モード','selectbox',options=list(CHP),format_func=CHP.get)
    if s['import_chp']=='flat':
        a,b=st.columns(2)
        field('chp_rated','CHP定格出力 (kW)',host=a,min_value=0.,step=1.)
        field('chp_hours','年間相当運転時間 (h)',host=b,min_value=0.,step=100.)
        st.caption('一定出力の近似。暦年全体のデータが必要です。')


def battery_fields(prefix='input',legacy_battery=None):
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
        field('battery_enabled','蓄電池を使用する','checkbox',prefix=prefix)
        if s['battery_enabled']:
            a,b,c=st.columns(3)
            field('capacity','システム容量 (kWh)',prefix=prefix,host=a,min_value=0.,step=10.,help='SOC補正前の容量。既に補正済みの基準容量なら係数100%を設定。')
            field('factor','容量補正係数 (%)',prefix=prefix,host=b,min_value=.01,max_value=100.,step=1.,help='充放電効率とは別の容量補正。SOC予備容量を二重控除しないこと。')
            field('pcs','蓄電池PCS定格 (kW)',prefix=prefix,host=c,min_value=0.,step=10.)
            a,b,c,d=st.columns(4)
            field('minimum','SOC下限 (%)',prefix=prefix,host=a,min_value=0.,max_value=100.,step=1.)
            field('maximum','SOC上限 (%)',prefix=prefix,host=b,min_value=0.,max_value=100.,step=1.)
            field('eta_c','充電効率 (%)',prefix=prefix,host=c,min_value=.01,max_value=100.,step=1.)
            field('eta_d','放電効率 (%)',prefix=prefix,host=d,min_value=.01,max_value=100.,step=1.)
            try:
                b,policy=make_battery(s)
                a,c,d=st.columns(3)
                a.metric('実効容量',f'{b.capacity:,.2f} kWh');c.metric('使用DOD',f'{100*(b.maximum-b.minimum):g}%');d.metric('使用可能容量',f'{b.capacity*(b.maximum-b.minimum):,.2f} kWh')
                st.caption(f'{policy} ｜ 往復効率 {100*b.eta_charge*b.eta_discharge:.2f}% ｜ SOC定義は暫定仕様')
                if b.initial!=.5:st.warning('50%がSOC範囲外のため、近い境界値を初期SOCとします。')
            except ValueError as exc:st.error(str(exc))
        else:st.caption('蓄電池なしで試算します。')
    if s['preset']=='legacy' and prefix!='input':field('saved_allocation','Excel保存時の配分方式を使用','checkbox',prefix=prefix)
    if not (s['preset']=='legacy' and s['saved_allocation']):
        field('allocation','PV・CHP直接供給配分','selectbox',prefix=prefix,options=list(ALLOC),format_func=ALLOC.get,help='直接供給量の帰属を変更します。発電運転制御ではありません。')


def safe_error(exc):
    return f'入力・計算エラー：{exc}' if str(exc) else '入力・計算エラー：データ・蓄電池条件を確認してください。'

ERRORS=(ValueError,KeyError,TypeError,AttributeError,OSError,BadZipFile,InvalidFileException,AssertionError,OverflowError)


def do_run():
    try:
        with st.spinner('30分データを生成・検証し、需給計算を実行中…'):
            p=ss.preview[1] if ss.preview and ss.preview[0]==sig() else None
            r=compute(s,upload(),p)
            ss.result=r
            ss.error=None
        goto('results')
    except ERRORS as exc:
        ss.error=safe_error(exc)
        st.error(ss.error)


def chart(fig,key):
    st.plotly_chart(fig,use_container_width=True,theme=None,key=key,config={'displaylogo':False,'scrollZoom':False})


def preview_block(p):
    x=p.frame
    st.success(f'入力確認完了：{len(x):,} コマ ｜ {p.basis["period"]}')
    cols=st.columns(3)
    for col,k,label in zip(cols,['demand_kwh','pv_kwh','chp_kwh'],['需要','PV発電','CHP発電']):col.metric(label,f'{x[k].sum():,.1f} kWh')
    st.caption(f'{x.timestamp.iloc[0]:%Y/%m/%d %H:%M} ～ {x.timestamp.iloc[-1]:%Y/%m/%d %H:%M}（最終コマ開始）')
    y=x.iloc[:min(48,len(x))]
    fig=go.Figure()
    for k,label in [('demand_kwh','需要'),('pv_kwh','PV'),('chp_kwh','CHP')]:fig.add_scatter(x=y.timestamp,y=y[k]*2,name=label,line=dict(color=COLORS[k]))
    chart(finish(fig,'kW','date',250),'preview_plot')
    st.caption('入力プロファイル初日（30分平均電力）。蓄電池運転前。')
    with st.expander('標準化データ（先頭48コマ）'):
        st.dataframe(x.head(48),hide_index=True,use_container_width=True)


def input_page():
    st.title('案件・入力条件')
    st.caption('Project & inputs ｜ 入力 → 確認 → 計算実行')
    st.info('社内レビュー版 V0.3a：概算試算は推定プロファイルを使用します。設計確定・料金計算用ではありません。')
    st.subheader('01　案件情報')
    with st.container(border=True):
        a,b=st.columns(2)
        field('project','案件名','text_input',host=a,placeholder='例：〇〇工場 蓄電池導入検討')
        field('scenario','試算ケース名','text_input',host=b,placeholder='例：Case A')
        field('location','所在地','text_input',host=a,placeholder='都道府県・市町村')
        field('facility','施設種別','selectbox',host=b,options=['未指定','工場','事務所','商業施設','病院・介護施設','その他'])
        with st.expander('詳細情報（任意）'):
            a,b=st.columns(2)
            field('project_id','案件番号','text_input',host=a)
            field('engineer','試算担当者','text_input',host=b)
            field('region','地域','selectbox',options=['未指定','北海道','東北','関東','中部','北陸','関西','中国','四国','九州','沖縄'])
            field('remarks','備考・試算目的','text_area')
        st.caption('案件情報は任意。結果・出力に反映されます。')
    st.subheader('02　試算方式')
    field('preset','試算方式【Simulation method】','selectbox',options=list(PRESETS),format_func=lambda k:PRESETS[k][0])
    if s['preset'] not in ('combined','legacy','demo'):
        field('year','対象年','selectbox',options=list(range(2018,2036)),help='暦年・JST。うるう年は17,568コマ。')
        st.caption('試算方式は初期値です。各データを個別に変更できます。')
    st.subheader('03　入力データ')
    if s['preset'] in ('combined','legacy','demo'):import_controls()
    else:source_cards()
    st.subheader('04　設備・運転条件')
    with st.container(border=True):battery_fields()
    st.subheader('05　入力確認・計算実行')
    blocked=missing_methods(s) if s['preset'] not in ('combined','legacy','demo') else []
    if s['preset'] in ('combined','legacy') and not upload():blocked.append('入力ファイル未選択')
    if blocked:st.warning('未対応・不足の入力：'+' / '.join(blocked))
    a,b=st.columns(2)
    if a.button('入力確認【Preview】',disabled=bool(blocked),use_container_width=True):
        try:
            if not (s['preset']=='legacy' and s['saved_battery']):make_battery(s)
            with st.spinner('入力データを確認中…'):ss.preview=(sig(),prepare(s,upload()))
        except ERRORS as exc:st.error(safe_error(exc))
    if ss.preview and ss.preview[0]==sig():preview_block(ss.preview[1])
    if b.button('計算実行【Run】',type='primary',disabled=bool(blocked),use_container_width=True):do_run()
    if ss.result and st.button('前回の試算結果を表示'):goto('results')


def period_label(r):return '年間' if r.prepared.basis['period']=='暦年全体' else '期間'


def stale(r):return r.signature!=sig()


def context(r):
    st.caption(f'V{VERSION} ｜ {r.settings["project"] or "案件名未設定"} / {r.settings["scenario"] or "ケース名未設定"} ｜ {PRESETS[r.settings["preset"]][0]}')
    st.caption(f'{r.output.timestamp.iloc[0]:%Y/%m/%d %H:%M} ～ {r.output.timestamp.iloc[-1]:%Y/%m/%d %H:%M}（最終コマ開始）｜ {len(r.output):,} コマ ｜ 計算日時 {r.created}')
    st.caption('入力根拠：需要 '+r.prepared.basis['demand']+' ｜ PV '+r.prepared.basis['pv']+' ｜ CHP '+r.prepared.basis['chp'])
    if stale(r):st.warning('条件が変更されています。表示・出力は前回計算時の条件です。再計算してください。')
    if r.settings['preset']=='legacy':st.info('既存Excel比較用2018年暦。元の観測日・料金日付ではありません。')
    elif r.settings['preset']!='combined':st.info('概算試算：推定プロファイルを使用しています。設計確定用ではありません。')
    else:st.caption('入力ファイルのデータ品質に依存します。設計利用前に確認してください。')


def quick(r):
    with st.expander('条件調整・再計算【Quick adjustment】',expanded=False):
        file_changed = s['preset'] in ('combined','legacy') and (not upload() or hashlib.sha256(upload()[1]).hexdigest()!=r.prepared.basis.get('upload_sha256') or upload()[0]!=r.prepared.basis.get('file'))
        if file_changed or s['preset']!=r.settings['preset'] or (s['preset'] not in ('combined','legacy','demo') and any(s[k]!=r.settings[k] for k in ('pv','demand','chp','year'))):
            st.warning('入力ファイル・入力方式または対象年が変更されています。入力ページで確認してから実行してください。')
            if st.button('入力ページへ',key='quick_back'):goto('input')
            return
        if s['preset'] not in ('combined','legacy','demo'):
            a,b,c=st.columns(3)
            for col,k,label in zip((a,b,c),('demand','pv','chp'),('年間需要 (kWh/年)','年間PV (kWh/年)','年間CHP (kWh/年)')):
                if REGISTRY[k][s[k]].available and s[k]!='none':annual_field(k,label,'quick',col)
        battery_fields('quick',r.prepared.legacy_battery)
        st.caption('条件を変更しても再計算するまでは結果を更新しません。')
        a,b=st.columns(2)
        if a.button('入力ページへ',key='quick_input',use_container_width=True):goto('input')
        if b.button('再計算【Recalculate】',type='primary',use_container_width=True):do_run()


def kpi(host,title,accent,value,unit,rows):
    mini=''.join(f'<div class="ss-mini"><span>{k}</span><strong>{v}</strong></div>' for k,v in rows)
    host.markdown(f'<div class="ss-kpi" style="border-top:4px solid {accent}"><div class="ss-kpi-title" style="color:{accent}">{title}</div><div class="ss-kpi-big">{value}</div><div class="ss-unit">{unit}</div>{mini}</div>',unsafe_allow_html=True)


def dashboard(r):
    x=r.report; sums=x[ENERGY].sum(); b=r.battery; period=period_label(r); unit='kWh/年' if period=='年間' else 'kWh/期間'
    a,c,d=st.columns(3)
    kpi(a,'需要【Demand】','#304675',f'{sums.demand_kwh:,.1f}',unit,[('平均電力',f'{2*x.demand_kwh.mean():,.2f} kW'),('最大需要',f'{2*x.demand_kwh.max():,.2f} kW')])
    kpi(c,'発電【Generation】','#9A6B10',f'{sums.generation_kwh:,.1f}',unit,[('PV発電',f'{sums.pv_kwh:,.1f} kWh'),('CHP発電',f'{sums.chp_kwh:,.1f} kWh')])
    d.markdown(f'''<div class="ss-kpi" style="border-top:4px solid #305B9A"><div class="ss-kpi-title" style="color:#305B9A">系統連系【Grid】</div><div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px"><div style="flex:1;min-width:95px;background:#EDF2FA;border-radius:7px;padding:8px"><div class="ss-unit">買電 · Import</div><strong style="font-size:clamp(1rem,1.5vw,1.45rem);color:#305B9A">{sums.buy_kwh:,.1f}</strong><div class="ss-unit">{unit}</div></div><div style="flex:1;min-width:95px;background:#FDF2EF;border-radius:7px;padding:8px"><div class="ss-unit">売電 · Export</div><strong style="font-size:clamp(1rem,1.5vw,1.45rem);color:#B54536">{sums.sell_kwh:,.1f}</strong><div class="ss-unit">{unit}</div></div></div><div class="ss-mini"><span>最大買電</span><strong>{2*x.buy_kwh.max():,.2f} kW</strong></div></div>''',unsafe_allow_html=True)
    a,c=st.columns([1,1])
    kpi(a,'蓄電池【Battery】','#26815B',f'{b.capacity*(b.maximum-b.minimum):,.2f}','使用可能容量 (kWh)',[('実効容量 / PCS',f'{b.capacity:,.1f} kWh / {b.pcs:,.1f} kW'),('充電 / 放電',f'{sums.charge_kwh:,.1f} / {sums.discharge_kwh:,.1f} kWh'),('蓄電池損失',f'{sums.loss_kwh:,.2f} kWh'),('初期 / 終了蓄電量',f'{b.capacity*b.initial:,.2f} / {x.soc_kwh.iloc[-1]:,.2f} kWh')])
    share=f'{100*sums.self_kwh/sums.demand_kwh:.1f}%' if sums.demand_kwh>0 else '—'
    kpi(c,'エネルギー指標【Performance】','#304675',share,'非系統供給率 · Non-grid supply',[('PV直接供給',f'{sums.pv_direct_kwh:,.1f} kWh'),('CHP直接供給',f'{sums.chp_direct_kwh:,.1f} kWh'),('非系統供給量',f'{sums.self_kwh:,.1f} kWh'),('終了SOC / 収支誤差',f'{x.soc_pct.iloc[-1]:.1f}% / {x.balance_error_kwh.abs().max():.1e} kWh')])
    if sums.demand_kwh>0:
        parts=[(sums.pv_direct_kwh,'#E9B949'),(sums.chp_direct_kwh,'#16998D'),(sums.discharge_kwh,'#305B9A'),(sums.buy_kwh,'#91AAD2')]
        bars=''.join(f'<span style="width:{100*v/sums.demand_kwh:.6f}%;background:{color}"></span>' for v,color in parts if v>0)
        st.markdown(f'''<div style="background:white;border:1px solid #DCE5F0;border-radius:10px;padding:12px"><strong style="color:#304675">需要の供給源構成</strong><div style="display:flex;height:14px;border-radius:6px;overflow:hidden;margin:8px 0">{bars}</div><div style="font-size:.8rem;color:#43566E">PV直接 {100*parts[0][0]/sums.demand_kwh:.1f}% ｜ CHP直接 {100*parts[1][0]/sums.demand_kwh:.1f}% ｜ 放電 {100*parts[2][0]/sums.demand_kwh:.1f}% ｜ 買電 {100*parts[3][0]/sums.demand_kwh:.1f}%</div></div>''',unsafe_allow_html=True)
    st.caption('非系統供給＝需要−買電。初期蓄電量・CHPを含むため再エネ率とは異なります。')
    if r.comparison:
        with st.expander('蓄電池導入効果（蓄電池なしとの比較）'):
            rows=[]
            for name,key,with_b,unit in [('買電量','buy_kwh',sums.buy_kwh,'kWh'),('売電量','sell_kwh',sums.sell_kwh,'kWh'),('最大買電電力','peak_buy_kw',2*x.buy_kwh.max(),'kW')]:
                base=r.comparison[key]; rows.append((name,round(base,3),round(float(with_b),3),round(base-with_b,3),unit))
            st.dataframe(pd.DataFrame(rows,columns=['指標','蓄電池なし','蓄電池あり','減少量','単位']),hide_index=True,use_container_width=True)
            st.caption('同じ入力プロファイルで比較。初期蓄電量の影響を含みます。')


def charts(r):
    x=r.report
    st.subheader('時刻別平均【Average daily profile】')
    months=sorted(x.timestamp.dt.month.unique().tolist())
    a,b=st.columns(2)
    if ss.get('average_lo') not in months:ss.average_lo=months[0]
    lo=a.selectbox('開始月',months,format_func=lambda m:f'{m}月',key='average_lo')
    ends=[m for m in months if m>=lo]
    if ss.get('average_hi') not in ends:ss.average_hi=ends[-1]
    hi=b.selectbox('終了月',ends,format_func=lambda m:f'{m}月',key='average_hi')
    avg=average_profile(x[x.timestamp.dt.month.between(lo,hi)])
    a,b=st.columns(2)
    with a:
        st.markdown('**① 時刻別平均・需給／蓄電池運転**');chart(operation_chart(avg,avg.index.tolist()),'avg_op')
    with b:
        st.markdown('**② 時刻別平均・需要の供給源構成**');chart(supply_chart(avg,avg.index.tolist()),'avg_mix')
    st.caption('指定月の各30分時刻の平均電力（kW）。蓄電量はkWh。複数年は同じ月を集計。')
    st.subheader('③ 月別需給結果【Monthly results】')
    chart(supply_chart(r.monthly,r.monthly.index.strftime('%Y-%m').tolist(),monthly=True),'monthly_mix')
    st.caption('積上げ＝PV直接供給＋CHP直接供給＋放電＋買電。発電・売電の線は別表示。単位：kWh。')
    st.subheader('詳細需給【Detailed operation】')
    first,last=x.timestamp.iloc[0].date(),x.timestamp.iloc[-1].date()
    a,b=st.columns(2)
    if not first<=ss.get('detail_day',first)<=last:ss.detail_day=first
    day=a.date_input('対象日（1日目）',first,min_value=first,max_value=last,key='detail_day')
    days=b.selectbox('表示日数',[1,3,7,10,14,30],index=3,key='detail_days')
    p=power_frame(x[(x.timestamp>=pd.Timestamp(day))&(x.timestamp<pd.Timestamp(day)+pd.Timedelta(days=days))])
    st.caption(f'{len(p):,} / {48*days:,} コマ（入力期間の末尾では短縮）')
    st.markdown('**④ 発電・蓄電池・系統連系状況**');chart(operation_chart(p,p.timestamp,kind='date'),'detail_op')
    st.markdown('**⑤ 需要の供給源構成**');chart(supply_chart(p,p.timestamp,kind='date'),'detail_mix')
    st.markdown('**⑥ 蓄電池SOC推移**')
    fig=soc_chart(p)
    if r.battery.capacity>0:
        for y in (r.battery.minimum*100,r.battery.maximum*100):fig.add_hline(y=y,line_dash='dot',line_color='#94A3B8')
    chart(fig,'detail_soc')


def results_page(r):
    st.title('試算結果【Simulation results】');context(r);quick(r);dashboard(r);charts(r)
    with st.expander('試算根拠・適用条件'):
        basis_table(r)


def basis_table(r):
    b=r.battery
    table([('案件名',r.settings['project'] or '未設定'),('施設種別',r.settings['facility']),('所在地',r.settings['location'] or '未設定'),('担当者',r.settings['engineer'] or '未設定'),('需要データ',r.prepared.basis['demand']),('PVデータ',r.prepared.basis['pv']),('CHPデータ',r.prepared.basis['chp']),('対象暦',r.prepared.basis['calendar']),('入力ファイル',r.prepared.basis.get('file','なし')),('システム容量', 'Excel保存値はSOC基準容量' if r.used_saved_battery else f'{r.settings["capacity"] if r.settings["battery_enabled"] else 0:g} kWh'),('容量補正係数','Excel保存値（再補正なし）' if r.used_saved_battery else f'{r.settings["factor"]:g}%'),('実効容量・PCS',f'{b.capacity:g} kWh / {b.pcs:g} kW'),('SOC範囲',f'{b.minimum:.1%}–{b.maximum:.1%}'),('初期SOC',r.initial_policy+f'（{b.initial:.1%}）'),('充電／放電効率',f'{b.eta_charge:.1%} / {b.eta_discharge:.1%}'),('配分',ALLOC[r.allocation]),('備考',r.settings['remarks'] or 'なし')])


def data_page(r):
    st.title('詳細データ・検証');context(r)
    st.subheader('試算根拠・適用条件');basis_table(r)
    st.subheader('計算検証【Validation】')
    names=['AC側収支誤差','需要供給収支誤差','蓄電量収支誤差','SOC制約超過','PCS制約超過','期間全体収支誤差']
    st.dataframe(pd.DataFrame([(n,f'{v:.3e}','OK' if abs(v)<=1e-6 else 'NG') for n,v in zip(names,r.checks.values())],columns=['検証項目','誤差 (kWh)','判定']),hide_index=True,use_container_width=True)
    st.caption('内部整合性の確認。実測・Excelとの全コマ比較やモデル妥当性を保証するものではありません。')
    st.subheader('月別集計');st.dataframe(r.monthly.round(3),use_container_width=True)
    with st.expander('標準化入力（先頭100コマ）'):st.dataframe(r.prepared.frame.head(100),hide_index=True,use_container_width=True)
    with st.expander('30分計算結果（先頭100コマ）'):st.dataframe(r.output.head(100),hide_index=True,use_container_width=True)
    if r.prepared.reference:
        with st.expander('既存Excel保存値（参考・今回計算とは別）'):
            ref=r.prepared.reference
            for title,key in [('案件情報','info'),('需給指標','energy'),('料金比較条件','tariff'),('顧客目線','customer'),('事業収支','business')]:
                st.markdown('**'+title+'**');table(ref[key])
            st.warning('料金・事業収支はExcel保存値。今回の計算には連動しません。')


def export_page(r):
    st.title('レポート出力【Export】');context(r)
    st.caption('すべて前回の計算結果と適用条件に対応します。CSVの内部列名は既存互換の英語です。')
    a,b=st.columns(2)
    a.download_button('30分計算結果 CSV',r.output.to_csv(index=False).encode('utf-8-sig'),'simulation.csv','text/csv',use_container_width=True)
    b.download_button('月別集計 CSV',r.monthly.to_csv().encode('utf-8-sig'),'monthly_summary.csv','text/csv',use_container_width=True)
    a.download_button('標準化入力 CSV',r.prepared.frame.to_csv(index=False).encode('utf-8-sig'),'normalized_inputs.csv','text/csv',use_container_width=True)
    b.download_button('試算条件・検証 JSON',json.dumps(metadata(r),ensure_ascii=False,indent=2).encode('utf-8'),'simulation_basis.json','application/json',use_container_width=True)
    st.info('PDF・既存Excelレポート：V0.7予定。料金・JEPX：V0.8予定。')

with st.sidebar:
    st.markdown('#### メニュー')
    page=st.radio('Navigation',list(PAGES),format_func=PAGES.get,key='nav',label_visibility='collapsed')
    st.divider()
    st.caption('社内レビュー版 V0.3a')
    st.caption('PV・CHP・蓄電池 ｜ 料金計算未実装')
    if ss.result:st.caption('前回計算結果あり' if not stale(ss.result) else '前回結果あり・条件変更済')
    else:st.caption('未計算')

if page=='input':input_page()
elif ss.result is None:
    st.title(PAGES[page][4:]);st.info('最初に案件・入力条件ページで計算を実行してください。')
    if st.button('入力ページへ'):goto('input')
elif page=='results':results_page(ss.result)
elif page=='data':data_page(ss.result)
else:export_page(ss.result)
