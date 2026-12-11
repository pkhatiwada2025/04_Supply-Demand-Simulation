"""Read-only presentation aggregations and workbook reference metadata."""
import pandas as pd
from openpyxl import load_workbook
from datetime import datetime, date
from labels import L

ENERGY=['demand_kwh','pv_kwh','chp_kwh','generation_kwh','direct_kwh','pv_direct_kwh','chp_direct_kwh','charge_kwh','discharge_kwh','buy_kwh','sell_kwh','loss_kwh','self_kwh']
POWER=[k for k in ENERGY if k!='loss_kwh']
SUPPLY=['pv_direct_kwh','chp_direct_kwh','discharge_kwh','buy_kwh']

def report_frame(out):
    x=out.copy()
    x['self_kwh']=x['demand_kwh']-x['buy_kwh']
    return x

def monthly_report(x):
    g=x.set_index('timestamp').resample('MS')
    m=g[ENERGY].sum()
    m['soc_kwh']=g['soc_kwh'].last()
    m['peak_demand_kw']=2*g['demand_kwh'].max()
    m['peak_buy_kw']=2*g['buy_kwh'].max()
    return m

def power_frame(x):
    p=x.copy(); p[POWER]=p[POWER]*2
    return p

def average_profile(x):
    p=power_frame(x)
    p['slot']=p.timestamp.dt.strftime('%H:%M')
    return p.groupby('slot',sort=True)[POWER+['soc_kwh','soc_pct']].mean()

def display_value(v):
    if v is None or v=='': return '未設定【Not set】'
    if isinstance(v,(datetime,date)):return v.strftime('%Y-%m-%d')
    if isinstance(v,str) and v.startswith(('#N/A','#REF!','#VALUE!','#DIV/0!','#NUM!','#NAME?','#NULL!')):return v+'（Excel保存時エラー【Saved Excel error】）'
    if isinstance(v,float): return f'{v:,.4f}'.rstrip('0').rstrip('.')
    if isinstance(v,int): return f'{v:,}'
    return str(v)

INFO={2:'試算テンプレート【Template】',3:'試算備考【Simulation note】',4:'需要データ【Demand data】',5:'対象期間開始【Source period start】',6:'発電データ【Generation data】',7:'JEPXデータ【JEPX data】',8:'燃調費データ【Fuel adjustment data】',11:'エリア【Area】',12:'電圧区分【Voltage class】',13:'施設名【Facility】',14:'備考【Remarks】',16:'PV容量（参考）【PV capacity, reference】 (kW)'}
TARIFF=[('契約電力【Contract power】 (kW)',33),('力率【Power factor】 (%)',34),('比較対象料金メニュー【Comparison tariff】',35),('SD基本料金【SD base rate】 (円/kW/月・税込)',37),('SD電力量料金【SD energy rate】 (円/kWh・税込)',38),('売電単価【Export rate】 (円/kWh・税込)',39),('再エネ賦課金【Renewable surcharge】 (円/kWh・税込)',41),('燃料単価上書【Fuel adjustment override】 (円/kWh・税込)',42)]
CUSTOMER=[('電気料金（比較メニュー）【Comparison bill】 (円・税込)',45),('電気料金（SD）【SD bill】 (円・税込)',46),('売電収入【Export revenue】 (円・税込)',47)]
BUSINESS=[('調達単価（JEPX加重平均）【Weighted procurement rate】 (円/kWh・税抜)',50),('売却単価（JEPX加重平均）【Weighted sale rate】 (円/kWh・税抜)',51),('売上（比較メニュー）【Comparison revenue】 (円/年・税抜)',53),('売上（SD）【SD revenue】 (円/年・税抜)',54),('電力調達【Power procurement】 (円/年・税抜)',55),('託送（基本）【Wheeling base】 (円/年・税抜)',56),('託送（電力量）【Wheeling energy】 (円/年・税抜)',57),('託送料金【Wheeling total】 (円/年・税抜)',58),('原価【Cost】 (円/年・税抜)',59),('粗利【Gross profit】 (円/年・税抜)',60)]

def legacy_reference(file):
    """Saved cache only. Explicit mappings for the two uploaded report layouts."""
    if hasattr(file,'seek'):file.seek(0)
    wb=load_workbook(file,read_only=True,data_only=True)
    try:
        ws=wb['試算概要']; main=wb['試算メイン']; chp='CHP' in str(main['I4'].value)
        offset=4 if chp else 0
        def extract(mapping,shift=0):
            return [(label,display_value(ws[f'B{row+shift}'].value)) for label,row in mapping]
        info=extract([(label,row) for row,label in INFO.items()]); allocation=ws['N4'].value if chp else None
        if chp:
            energy_rows=[('demand_kwh',22),('pv_kwh',23),('chp_kwh',24),('generation_kwh',25),('buy_kwh',26),('pv_direct_kwh',27),('chp_direct_kwh',28),('self_kwh',29),('sell_kwh',30)]
        else:
            energy_rows=[('demand_kwh',22),('pv_kwh',23),('buy_kwh',24),('self_kwh',25),('sell_kwh',26)]
        energy=extract([(L[k]+' (kWh)',r) for k,r in energy_rows]+[('最大買電電力【Peak import】 (kW)',28+offset),('最大需要電力【Peak demand】 (kW)',29+offset)])
        tariff=extract(TARIFF,offset); customer=extract(CUSTOMER,offset); business=extract(BUSINESS,offset)
        business += [('託送損失率【Wheeling loss rate】 (%)',display_value(ws[f'F{55+offset}'].value*100) if isinstance(ws[f'F{55+offset}'].value,(int,float)) else display_value(ws[f'F{55+offset}'].value)),('託送基本単価【Wheeling base rate】 (税込)',display_value(ws[f'F{56+offset}'].value)),('託送電力量単価【Wheeling energy rate】 (税込)',display_value(ws[f'F{57+offset}'].value))]
        return dict(info=info,allocation=allocation,energy=energy,tariff=tariff,customer=customer,business=business,chp=chp)
    finally:wb.close()
