import streamlit as st
import pandas as pd
from engine import Battery,simulate,check_timestamps,flat_chp
import math
from legacy import read_legacy_result
st.set_page_config(page_title='需給シミュレーション',layout='wide')
st.title('需給シミュレーション | Prototype 0.1')
st.caption('PV・CHP・蓄電池 — physical energy simulation only / 料金計算未実装')
with st.sidebar:
    st.header('蓄電池条件 / Battery')
    cap=st.number_input('SOC basis capacity (kWh)',0.0,value=120.0)
    pcs=st.number_input('PCS (kW)',0.0,value=60.0)
    low=st.number_input('Minimum SOC (%)',0.0,100.0,30.0)/100
    high=st.number_input('Maximum SOC (%)',0.0,100.0,100.0)/100
    start=st.number_input('Initial SOC (%)',0.0,100.0,50.0)/100
    ec=st.number_input('Charge efficiency (%)',0.01,100.0,95.0)/100
    ed=st.number_input('Discharge efficiency (%)',0.01,100.0,95.0)/100
    alloc=st.selectbox('Direct PV/CHP allocation',['proportional','pv_first','chp_first'])
    st.caption('Capacity is the SOC reference; do not deduct reserve twice.')
mode=st.radio('Input',['Synthetic demonstration','Upload normalized CSV / XLSX','Import existing Excel result'])
try:
    selected_battery=Battery(cap,pcs,low,high,start,ec,ed)
    if mode=='Synthetic demonstration':
        idx=pd.date_range('2026-01-01',periods=17520,freq='30min'); h=idx.hour+idx.minute/60
        df=pd.DataFrame({'timestamp':idx,'demand_kwh':[20+10*(8<=x<18) for x in h],'pv_kwh':[35*max(0,math.sin(math.pi*(x-6)/12)) for x in h]})
        st.info('Synthetic example only; not a customer case.')
    elif mode=='Import existing Excel result':
        f=st.file_uploader('Saved Excel result (.xlsx)',type=['xlsx'])
        if f is None:st.stop()
        records,legacy_battery=read_legacy_result(f);df=pd.DataFrame(records)
        st.warning('Legacy Jan–Dec row order mapped to a canonical 2018 calendar for comparison, not actual observation dates. No tariff date matching.')
        if st.checkbox('Use battery conditions saved in workbook',value=True):selected_battery=legacy_battery
        st.write(vars(selected_battery))
    else:
        st.caption('Columns: timestamp, demand_kwh, pv_kwh, optional chp_kwh. JST interval start; kWh per 30 min.')
        f=st.file_uploader('Input',type=['csv','xlsx'])
        if f is None:st.stop()
        df=pd.read_csv(f) if f.name.lower().endswith('.csv') else pd.read_excel(f,engine='openpyxl')
    df['timestamp']=check_timestamps(df.timestamp)
    if len(df) not in (17520,17568):st.warning('Nonannual profile: results are for the supplied period only.')
    chp_mode=st.selectbox('CHP mode',['Use input column if present','No CHP','Annual average (approximation)'])
    chp=df.get('chp_kwh',pd.Series(0.0,index=df.index))
    if chp_mode=='No CHP':chp=[0]*len(df)
    if chp_mode.startswith('Annual'):
        if len(df) not in (17520,17568):raise ValueError('Annual average requires full-year interval count')
        rated=st.number_input('Rated CHP kW',0.0,value=40.0); hours=st.number_input('Annual equivalent hours',0.0,value=7200.0);chp=flat_chp(rated,hours,len(df))
        st.warning('Flat output, not actual operating/maintenance schedule.')
    out=pd.DataFrame(simulate(df.demand_kwh,df.pv_kwh,chp,selected_battery,alloc));out.insert(0,'timestamp',df.timestamp)
    a,b,c,d=st.columns(4)
    for col,label,k in [(a,'使用量 kWh','demand_kwh'),(b,'総発電量 kWh','generation_kwh'),(c,'買電量 kWh','buy_kwh'),(d,'売電量 kWh','sell_kwh')]:col.metric(label,f'{out[k].sum():,.1f}')
    st.write(f'Peak purchase: {2*out.buy_kwh.max():,.2f} kW | Battery loss: {out.loss_kwh.sum():,.2f} kWh | End SOC: {out.soc_kwh.iloc[-1]:,.2f} kWh')
    st.write(f'Max interval AC balance residual: {out.balance_error_kwh.abs().max():.2e} kWh')
    monthly=out.set_index('timestamp')[['demand_kwh','pv_kwh','chp_kwh','buy_kwh','sell_kwh','charge_kwh','discharge_kwh']].resample('MS').sum()
    st.subheader('月別結果');st.bar_chart(monthly[['demand_kwh','pv_kwh','chp_kwh','buy_kwh','sell_kwh']]);st.dataframe(monthly)
    st.subheader('30分詳細');day=st.date_input('Start date',out.timestamp.min().date(),min_value=out.timestamp.min().date(),max_value=out.timestamp.max().date()); subset=out[(out.timestamp>=pd.Timestamp(day))&(out.timestamp<pd.Timestamp(day)+pd.Timedelta(days=7))].set_index('timestamp')
    st.line_chart(subset[['demand_kwh','generation_kwh','buy_kwh','sell_kwh','charge_kwh','discharge_kwh']]);st.line_chart(subset[['soc_pct']]);st.download_button('30分結果 CSV',out.to_csv(index=False).encode('utf-8-sig'),'simulation.csv','text/csv')
except (ValueError,KeyError,TypeError) as exc:st.error(str(exc))
