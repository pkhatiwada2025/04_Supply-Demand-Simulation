"""Generate blank input formats on demand, using existing runtime dependencies."""
from io import BytesIO
import calendar
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from source_profiles import input_template

def template_frame(k,method,year,unit='kWh'):
    if k=='demand' and method=='raw':
        if calendar.isleap(year):raise ValueError('生需要うるう年未対応 / Raw demand matrix does not support leap years; use standardized 30-min data.')
        dates=pd.date_range(f'{year}-01-01',f'{year}-12-31',freq='D').strftime('%Y-%m-%d')
        return pd.DataFrame({'date':dates,**{f'{h:02d}:{m:02d}':['']*len(dates) for h in range(24) for m in (0,30)}})
    return pd.read_csv(BytesIO(input_template(k,method,year,unit)),keep_default_na=False)

def csv_template(k,method,year,unit='kWh'):
    return template_frame(k,method,year,unit).to_csv(index=False).encode('utf-8-sig')

def excel_template(k,method,year,unit='kWh'):
    x=template_frame(k,method,year,unit)
    wb=Workbook(); data=wb.active;data.title='Input_Data';notes=wb.create_sheet('Instructions')
    data.append(list(x.columns))
    for row in x.itertuples(index=False,name=None):data.append([None if v=='' else v for v in row])
    for cell in data[1]:
        cell.fill=PatternFill('solid',fgColor='304675');cell.font=Font(color='FFFFFF',bold=True);cell.alignment=Alignment(horizontal='center')
    data.freeze_panes='B2';data.auto_filter.ref=data.dimensions
    for i,col in enumerate(x.columns,1):data.column_dimensions[get_column_letter(i)].width=max(14,min(28,len(col)+5)) if col!='timestamp' else 25
    desc='無次元 / dimensionless' if method=='weights' or (k=='demand' and method=='normalized') else unit
    for row in [('入力書式 / Input template',f'{k} / {method} / {year}'),('単位 / Unit',desc),('入力 / Entry','Input_Data の空欄をすべて入力 / Fill every blank value cell.'),('日時 / Time','JST・コマ開始時刻 / JST interval start; do not alter calendar or headers.'),('電力量 / Energy','kWh per interval; kW is average power for that interval.'),('注意 / Caution','ダミーデータのみ / Dummy data only; no confidential data.'),('取込 / Upload','Input_Data worksheet. For raw demand select Input_Data; headerless OFF.')]:notes.append(row)
    notes.column_dimensions['A'].width=29;notes.column_dimensions['B'].width=100
    for c in notes[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='304675')
    buf=BytesIO();wb.save(buf);wb.close();return buf.getvalue()
