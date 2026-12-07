"""V0.2 interface. The V0.1 engine and legacy profile reader are unchanged."""
import math
import pandas as pd
import streamlit as st
from engine import Battery, simulate, check_timestamps, flat_chp
from legacy import read_legacy_result
from labels import L, MODES, ALLOC, CHP
from reporting import report_frame, monthly_report, average_profile, power_frame, legacy_reference, ENERGY
from ui import brand, operation_chart, supply_chart, soc_chart
from zipfile import BadZipFile
from openpyxl.utils.exceptions import InvalidFileException

st.set_page_config(page_title='需給シミュレーション | SMART SOLAR',layout='wide',initial_sidebar_state='expanded')
brand(st)
st.title('需給シミュレーション【Supply–Demand Simulation】')
st.caption('SMART SOLAR / EPC · 開発版 V0.2【Development version】 · PV・CHP・蓄電池【Battery】')
st.info('需給計算の開発版です。料金計算は未実装、計算精度は検証中です。【Energy prototype; tariff calculations not implemented; engineering validation pending.】')
with st.sidebar:
    st.header('表示切替【Navigation】')
    page=st.radio('表示ページ【Page】',['ダッシュボード【Dashboard】','試算条件【Conditions】','詳細グラフ【Detailed charts】','料金・事業収支【Economics】','データ出力【Export】'],label_visibility='collapsed')
    st.divider()
    st.header('蓄電池条件【Battery settings】')
    cap=st.number_input('SOC基準容量【SOC basis capacity】 (kWh)',0.0,value=120.0)
    pcs=st.number_input('PCS定格出力【PCS rated power】 (kW)',0.0,value=60.0)
    low=st.number_input('SOC下限値【Minimum SOC】 (%)',0.0,100.0,30.0)/100
    high=st.number_input('SOC上限値【Maximum SOC】 (%)',0.0,100.0,100.0)/100
    start=st.number_input('初期SOC【Initial SOC】 (%)',0.0,100.0,50.0)/100
    ec=st.number_input('充電効率【Charge efficiency】 (%)',0.01,100.0,95.0)/100
    ed=st.number_input('放電効率【Discharge efficiency】 (%)',0.01,100.0,95.0)/100
    alloc=st.selectbox('PV・CHP直接供給配分【Direct allocation】',list(ALLOC),format_func=ALLOC.get)
    st.caption('容量はSOCの基準値です。予備容量を二重に控除しないでください。【Capacity is the SOC reference; do not deduct reserve twice.】')
    st.caption('社内開発版【Internal development version】')

# Inputs stay mounted on every page; navigating never resets input widgets.
with st.expander('入力データ・CHP条件【Input data / CHP settings】',expanded=True):
    mode=st.radio('入力方式【Input mode】',list(MODES),format_func=MODES.get,horizontal=True)
    try:
        selected_battery=Battery(cap,pcs,low,high,start,ec,ed)
        reference=None
        if mode=='demo':
            idx=pd.date_range('2026-01-01',periods=17520,freq='30min'); h=idx.hour+idx.minute/60
            df=pd.DataFrame({'timestamp':idx,'demand_kwh':[20+10*(8<=x<18) for x in h],'pv_kwh':[35*max(0,math.sin(math.pi*(x-6)/12)) for x in h]})
            st.caption('サンプルデータです。実案件ではありません。【Synthetic example only; not a customer case.】')
        elif mode=='legacy':
            f=st.file_uploader('保存済みExcel結果【Saved Excel result】 (.xlsx)',type=['xlsx'],key='legacy_file')
            if f is None:st.stop()
            # Read the upload directly; no shared application cache.
            f.seek(0); records,legacy_battery=read_legacy_result(f);df=pd.DataFrame(records)
            reference=legacy_reference(f)
            st.warning('既存Excelの1〜12月の行順を比較用2018年暦に対応させます。実際の観測日・料金日付ではありません。【Legacy Jan–Dec order mapped to canonical 2018; not observation dates or tariff dates.】')
            if st.checkbox('Excel保存時の蓄電池条件を使用【Use saved battery conditions】',value=True):selected_battery=legacy_battery
            if reference['allocation']:
                st.caption(f'Excel保存時の配分方式【Saved allocation】: {reference["allocation"]}。左側の設定が今回の計算に適用されます。【Sidebar selection applies to the current run.】')
                saved_map={'比例按分':'proportional','PV優先':'pv_first','CHP優先':'chp_first'}
                saved_alloc=saved_map.get(str(reference['allocation']).strip())
                if saved_alloc and st.checkbox('Excel保存時の配分方式を使用【Use saved allocation】',value=False):alloc=saved_alloc
        else:
            st.caption('必須列【Required columns】: timestamp, demand_kwh, pv_kwh。任意列【Optional】: chp_kwh。日本時間・30分開始時刻、30分電力量(kWh)。【JST interval start; kWh per 30 min.】')
            f=st.file_uploader('標準形式データ【Normalized input】',type=['csv','xlsx'],key='normalized_file')
            if f is None:st.stop()
            df=pd.read_csv(f) if f.name.lower().endswith('.csv') else pd.read_excel(f,engine='openpyxl')
        df['timestamp']=check_timestamps(df.timestamp)
        if len(df) not in (17520,17568):st.warning('年間以外のデータです。結果は入力期間のみです。【Nonannual profile; results cover supplied period only.】')
        chp_mode=st.selectbox('CHP運転モード【CHP mode】',list(CHP),format_func=CHP.get)
        chp=df.get('chp_kwh',pd.Series(0.0,index=df.index))
        if chp_mode=='none':chp=[0]*len(df)
        if chp_mode=='flat':
            if len(df) not in (17520,17568):raise ValueError('年間平均には1年分のデータが必要です。【Annual average requires full-year interval count.】')
            ca,cb=st.columns(2)
            rated=ca.number_input('CHP定格出力【Rated CHP power】 (kW)',0.0,value=40.0)
            hours=cb.number_input('年間相当運転時間【Annual equivalent hours】 (h)',0.0,value=7200.0)
            chp=flat_chp(rated,hours,len(df))
            st.warning('一定出力の近似です。実運転・保守停止スケジュールではありません。【Flat output, not actual operating or maintenance schedule.】')
        out=pd.DataFrame(simulate(df.demand_kwh,df.pv_kwh,chp,selected_battery,alloc));out.insert(0,'timestamp',df.timestamp)
    except (ValueError,KeyError,TypeError,AttributeError,OSError,BadZipFile,InvalidFileException,AssertionError) as exc:
        st.error(f'入力・計算エラー【Input / calculation error】: {exc}');st.stop()

# Keep optional report metadata widgets mounted across navigation.
manual_info=[]
if not reference:
    with st.expander('案件情報（任意）【Optional project information】',expanded=False):
        fields=[('試算テンプレート【Template】','template'),('試算備考【Simulation note】','notes'),('施設名【Facility】','facility'),('エリア【Area】','area'),('電圧区分【Voltage class】','voltage'),('備考【Remarks】','remarks'),('需要データ名【Demand source】','ds'),('発電データ名【Generation source】','gs'),('需要データ対象期間【Source period】','source_period'),('JEPXデータ【JEPX data】','jepx'),('燃調費データ【Fuel adjustment data】','fuel'),('PV容量（参考・kW）【PV capacity, reference】','pv_ref')]
        cols=st.columns(2)
        for i,(label,key) in enumerate(fields):
            v=cols[i%2].text_input(label,key='meta_'+key)
            manual_info.append((label,v or '未設定【Not set】'))

x=report_frame(out);monthly=monthly_report(x)
st.caption(f'計算対象期間【Simulation period】: {out.timestamp.min():%Y-%m-%d %H:%M} ～ {out.timestamp.max():%Y-%m-%d %H:%M}（最終コマ開始【Last interval start】） | {len(out):,} コマ【Intervals】')
st.caption('条件変更時に自動再計算します。【Recalculates automatically when settings change.】')
b=selected_battery
st.caption(f'今回の適用条件【Effective conditions】: {b.capacity:g} kWh / {b.pcs:g} kW | SOC {b.minimum:.0%}–{b.maximum:.0%}（初期【Initial】{b.initial:.0%}） | 充電／放電効率【Efficiencies】{b.eta_charge:.1%} / {b.eta_discharge:.1%} | {ALLOC[alloc]}')

def chart(fig):st.plotly_chart(fig,use_container_width=True,theme=None,config={'displaylogo':False,'scrollZoom':False})
def table_rows(rows):st.dataframe(pd.DataFrame(rows,columns=['項目【Item】','値【Value】']),hide_index=True,use_container_width=True)
def ratio(a,b):return f'{100*a/b:,.1f}%' if b else '—'
def metric_rows(items):
    for j in range(0,len(items),4):
        group=items[j:j+4]
        for col,(label,value) in zip(st.columns(4),group):col.metric(label,value)
def monthly_plot():
    st.subheader('需要の供給源構成（月別）【Monthly demand supply mix】')
    chart(supply_chart(monthly,monthly.index.strftime('%Y-%m').tolist(),monthly=True))
    st.caption('積上げはPV直接供給・CHP直接供給・放電・買電のみ。売電と発電量は別の線で表示。【Only demand-serving sources are stacked; export and generation are separate lines.】')
def time_profile():
    st.subheader('時刻別・対象期間平均【Average daily profile】')
    months=sorted(x.timestamp.dt.month.unique().tolist())
    c1,c2=st.columns(2)
    if st.session_state.get('month_start',months[0]) not in months:st.session_state.pop('month_start',None)
    lo_m=c1.selectbox('開始月【Start month】',months,index=0,key='month_start')
    ends=[m for m in months if m>=lo_m]
    if st.session_state.get('month_end',ends[-1]) not in ends:st.session_state.pop('month_end',None)
    hi_m=c2.selectbox('終了月【End month】',ends,index=len(ends)-1,key='month_end')
    sub=x[x.timestamp.dt.month.between(lo_m,hi_m)]
    avg=average_profile(sub)
    c1,c2=st.columns(2)
    with c1:
        st.markdown('**発電・蓄電池・系統連系状況【Generation, battery & grid】**')
        chart(operation_chart(avg,avg.index.tolist()))
    with c2:
        st.markdown('**需要の供給源構成【Demand supply mix】**')
        chart(supply_chart(avg,avg.index.tolist()))
    st.caption('指定月（複数年の場合は同じ月を全年度から抽出）の各30分時刻の平均。CHP停止も含みます。【Mean at each half-hour clock slot across selected months, including CHP downtime.】')
def detail():
    st.subheader('詳細需給グラフ【Detailed energy profiles】')
    d1,d2=st.columns(2)
    first,last=out.timestamp.min().date(),out.timestamp.max().date()
    if not first<=st.session_state.get('detail_day',first)<=last:st.session_state.pop('detail_day',None)
    day=d1.date_input('対象日（1日目）【Start date】',first,min_value=first,max_value=last,key='detail_day')
    n=d2.selectbox('表示日数【Display days】',[1,3,7,10,14,30],index=3,key='detail_n')
    p=power_frame(x[(x.timestamp>=pd.Timestamp(day))&(x.timestamp<pd.Timestamp(day)+pd.Timedelta(days=n))])
    st.caption(f'表示コマ数【Displayed intervals】: {len(p):,} / {48*n:,}（データ終了時は短縮【Truncated at data end】）')
    st.markdown('**発電・蓄電池・系統連系状況【Generation, battery & grid】**');chart(operation_chart(p,p.timestamp,kind='date'))
    st.markdown('**需要の供給源構成【Demand supply mix】**');chart(supply_chart(p,p.timestamp,kind='date'))
    st.markdown('**蓄電池SOC【Battery state of charge】**');chart(soc_chart(p))

def conditions():
    st.header('試算情報・概要【Simulation information】')
    if reference:table_rows(reference['info'])
    else:
        st.caption('任意の案件情報（今回のセッション内）【Optional project information for this session】')
        table_rows(manual_info)
    st.subheader('今回の需給条件【Effective simulation conditions】')
    b=selected_battery
    table_rows([('SOC基準容量【SOC basis capacity】',f'{b.capacity:g} kWh'),('PCS定格出力【PCS rated power】',f'{b.pcs:g} kW'),('SOC下限値【Minimum SOC】',f'{b.minimum:.1%}'),('SOC上限値【Maximum SOC】',f'{b.maximum:.1%}'),('初期SOC【Initial SOC】',f'{b.initial:.1%}'),('充電効率【Charge efficiency】',f'{b.eta_charge:.1%}'),('放電効率【Discharge efficiency】',f'{b.eta_discharge:.1%}'),('直接供給配分【Direct allocation】',ALLOC[alloc]),('CHP運転モード【CHP mode】',CHP[chp_mode])])
    if reference:
        with st.expander('Excel保存時の需給指標（比較用）【Saved Excel energy results — reference】'):
            table_rows(reference['energy'])

def dashboard():
    st.header('需給ダッシュボード【Energy dashboard】')
    sums=x[ENERGY].sum()
    metric_rows([(L[k],f'{sums[k]:,.1f} kWh') for k in ['demand_kwh','generation_kwh','buy_kwh','sell_kwh']])
    metric_rows([(L[k],f'{sums[k]:,.1f} kWh') for k in ['pv_kwh','chp_kwh','pv_direct_kwh','chp_direct_kwh']])
    metric_rows([(L['self_kwh'],f'{sums.self_kwh:,.1f} kWh'),('需要の非系統供給率【Non-grid supply share】',ratio(sums.self_kwh,sums.demand_kwh)),('最大買電電力【Peak grid import】',f'{2*x.buy_kwh.max():,.2f} kW'),('最大需要電力【Peak demand】',f'{2*x.demand_kwh.max():,.2f} kW')])
    metric_rows([(L['charge_kwh'],f'{sums.charge_kwh:,.1f} kWh'),(L['discharge_kwh'],f'{sums.discharge_kwh:,.1f} kWh'),(L['loss_kwh'],f'{sums.loss_kwh:,.2f} kWh'),('終了時蓄電量【Final stored energy】',f'{x.soc_kwh.iloc[-1]:,.2f} kWh')])
    st.caption('自家消費相当量＝需要－買電（初期蓄電量からの放電も含む）。PV・CHP直接供給は蓄電池放電の由来を配分しません。CHPを含むため再エネ率とは区別します。【Non-grid demand supply = demand minus grid import, including initial stored energy. Battery origin is not attributed to PV/CHP; this is not a renewable energy share.】')
    a,b,c=st.columns(3);a.metric('終了時SOC【Final SOC】',f'{x.soc_pct.iloc[-1]:.2f}%');b.metric('最大AC収支誤差【Max AC residual】',f'{x.balance_error_kwh.abs().max():.2e} kWh');c.metric('自家消費相当量／発電量【Non-grid supply / generation】',ratio(sums.self_kwh,sums.generation_kwh))
    st.caption('発電量比は初期蓄電量・損失の影響を含み、厳密な発電由来自家消費率ではありません。【Generation ratio includes initial storage effects; not a source-traced self-consumption rate.】')
    with st.expander('供給構成・発電比率【Supply and generation ratios】'):
        table_rows([('PV直接供給／需要【PV direct supply / demand】',ratio(sums.pv_direct_kwh,sums.demand_kwh)),('CHP直接供給／需要【CHP direct supply / demand】',ratio(sums.chp_direct_kwh,sums.demand_kwh)),('放電／需要【Battery discharge / demand】',ratio(sums.discharge_kwh,sums.demand_kwh)),('買電／需要【Grid import / demand】',ratio(sums.buy_kwh,sums.demand_kwh)),('売電／発電【Export / generation】',ratio(sums.sell_kwh,sums.generation_kwh))])
    monthly_plot();time_profile()
    with st.expander('月別データ【Monthly data】'):
        show_monthly()

def show_monthly():
    m=monthly.copy();m.index=m.index.strftime('%Y-%m');m.index.name='年月【Month】'
    st.dataframe(m.rename(columns={**{k:L[k]+' (kWh)' for k in ENERGY},'soc_kwh':'月末蓄電量【Month-end stored energy】 (kWh)','peak_demand_kw':'最大需要電力【Peak demand】 (kW)','peak_buy_kw':'最大買電電力【Peak import】 (kW)'}).round(3),use_container_width=True)

def economics():
    st.header('料金・事業収支【Economics】')
    st.warning('料金計算は未実装です。以下はExcel保存時の値で、今回の需給計算結果に連動しません。未設定・Excelエラーを0に置換しません。【No tariff engine. Values below are saved Excel references, not recalculated for current conditions. Missing values and Excel errors are not replaced with zero.】')
    from reporting import TARIFF,CUSTOMER,BUSINESS
    for title,group,mapping in [('試算条件（料金比較）【Tariff conditions】','tariff',TARIFF),('試算結果（顧客目線）【Customer economics】','customer',CUSTOMER),('試算結果（事業収支）【Business profitability】','business',BUSINESS)]:
        st.subheader(title)
        rows=reference[group] if reference else [(label,'未実装【Not implemented】') for label,_ in mapping]
        if not reference and group=='business':rows += [(label,'未実装【Not implemented】') for label in ['託送損失率【Wheeling loss rate】','託送基本単価【Wheeling base rate】','託送電力量単価【Wheeling energy rate】']]
        table_rows(rows)

def export():
    st.header('データ出力【Export】')
    st.caption('CSV列名は既存V0.1との互換性のため英語の内部キーを維持します。【CSV retains V0.1 English calculation keys for compatibility.】')
    st.download_button('30分計算結果CSV【30-minute results CSV】',out.to_csv(index=False).encode('utf-8-sig'),'simulation.csv','text/csv')
    st.download_button('月別集計CSV【Monthly summary CSV】',monthly.to_csv().encode('utf-8-sig'),'monthly_summary.csv','text/csv')
    show_monthly()
    with st.expander('30分データ（先頭100行）【First 100 intervals】'):
        st.dataframe(out.head(100).rename(columns=L),hide_index=True,use_container_width=True)

if page.startswith('ダッシュボード'):dashboard()
elif page.startswith('試算条件'):conditions()
elif page.startswith('詳細'):detail()
elif page.startswith('料金'):economics()
else:export()
