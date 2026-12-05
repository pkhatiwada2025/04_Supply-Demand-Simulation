"""Read saved legacy result values without executing formulas or macros."""
from openpyxl import load_workbook
from datetime import datetime,timedelta
from engine import Battery

def read_legacy_result(file):
    wb=load_workbook(file,read_only=True,data_only=True)
    try:
        ws=wb['試算メイン']; summary=wb['試算概要']
        is_chp='CHP' in str(ws['I4'].value)
        cap=float(summary['B17'].value or 0); pcs=float(summary['B18'].value or 0); loss=float(summary['B19'].value or 0)
        bounds=[ws[x].value for x in ('P2','Q2','R2')] if is_chp else [summary[x].value for x in ('D18','E18','F18')]
        if any(x is None for x in bounds):raise ValueError('Legacy workbook lacks explicit SOC settings; normalize manually.')
        battery=Battery(cap,pcs,*map(float,bounds),1-loss,1-loss);battery.validate()
        base=datetime(2018,1,1); result=[]
        for i,row in enumerate(ws.iter_rows(min_row=6,max_row=17525,min_col=7,max_col=9,values_only=True)):
            if any(x is None for x in row[:3 if is_chp else 2]):raise ValueError(f'Missing saved profile at row {i+6}')
            result.append({'timestamp':base+timedelta(minutes=30*i),'demand_kwh':float(row[0]),'pv_kwh':float(row[1]),'chp_kwh':float(row[2]) if is_chp else 0.0})
        if len(result)!=17520:raise ValueError('Legacy workbook must contain 17,520 intervals')
        return result,battery
    finally:wb.close()
