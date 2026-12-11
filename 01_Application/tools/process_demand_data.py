"""Demand preprocessing v0.1. Python 3.10+, openpyxl for XLSX only."""
import csv, io, math, re, unicodedata, argparse
from datetime import date, datetime, time, timedelta
from pathlib import Path

def parse_date(v):
    if isinstance(v, datetime): return v.date()
    if isinstance(v, date): return v
    for fmt in ('%Y%m%d','%Y/%m/%d','%Y-%m-%d'):
        try: return datetime.strptime(str(v).strip(),fmt).date()
        except ValueError: pass
    return None

def slot(v):
    if isinstance(v,time): return v.hour*60+v.minute
    m=re.match(r'^(\d{1,2}):(\d{2})(?:$|[-~〜～])',unicodedata.normalize('NFKC',str(v)).strip())
    return int(m[1])*60+int(m[2]) if m else None

def process_rows(rows, *, unit, headerless=False, leap_policy='reject'):
    """Return (records, report); calendar-month/day mapping, no scaling."""
    if unit not in ('kWh','kW'): raise ValueError('Explicit unit must be kWh or kW')
    if leap_policy not in ('reject','drop'): raise ValueError('Invalid leap policy')
    rows=list(rows); matches=[]
    for i,r in enumerate(rows[:30]):
        for c in range(max(0,len(r)-48)):
            if [slot(v) for v in r[c+1:c+49]]==list(range(0,1440,30)): matches.append((i,c))
    if headerless: start,c=0,0
    elif len(matches)==1: start,c=matches[0]; start+=1
    else: raise ValueError('Expected one date + 48 ordered time columns; select correct sheet or template')
    daily={}
    for i,r in enumerate(rows[start:],start+1):
        if not any(v is not None and str(v).strip() for v in r): continue
        d=parse_date(r[c]) if len(r)>c else None
        if d is None:
            if headerless and i==1 and str(r[0]).strip().lower()=='total': continue
            raise ValueError(f'Row {i}: invalid date or unexpected footer')
        if d in daily: raise ValueError(f'Duplicate date {d}')
        vals=[]
        for j in range(48):
            try:
                v=r[c+1+j]
                if isinstance(v,bool): raise ValueError()
                x=float(v)
                if not math.isfinite(x) or x<0: raise ValueError()
            except (ValueError,TypeError,IndexError): raise ValueError(f'Row {i}, interval {j+1}: missing or invalid demand') from None
            vals.append(x*(0.5 if unit=='kW' else 1))
        daily[d]=vals
    dates=sorted(daily)
    if not dates or any(b-a!=timedelta(days=1) for a,b in zip(dates,dates[1:])): raise ValueError('Source dates must cover consecutive days')
    source_total=math.fsum(x for v in daily.values() for x in v)
    removed=0.0; mapped={}
    for d,v in daily.items():
        if (d.month,d.day)==(2,29):
            if leap_policy=='reject': raise ValueError('February 29 present; explicitly select drop policy')
            removed=math.fsum(v); continue
        k=(d.month,d.day)
        if k in mapped: raise ValueError(f'Duplicate calendar day {k}')
        mapped[k]=v
    expected={(d.month,d.day) for d in (date(2001,1,1)+timedelta(days=i) for i in range(365))}
    if set(mapped)!=expected: raise ValueError('Expected complete 365-day calendar coverage')
    records=[dict(month=m,day=d,hour=j//2,minute=j%2*30,demand_kwh=x) for (m,d),v in sorted(mapped.items()) for j,x in enumerate(v)]
    total=math.fsum(r['demand_kwh'] for r in records)
    if not math.isclose(total,source_total-removed,abs_tol=1e-7,rel_tol=1e-12): raise ValueError('Energy conservation failed')
    return records,dict(source_start=str(dates[0]),source_end=str(dates[-1]),source_days=len(dates),intervals=len(records),source_kwh=source_total,removed_kwh=removed,output_kwh=total,unit=unit,calendar_remapped=dates[0].month!=1 or dates[0].day!=1)

def process_file(source, *, filename=None, sheet=None, unit, headerless=False, leap_policy='reject'):
    """Accept path or uploaded bytes; no persistent storage."""
    name=filename or str(source); data=source if isinstance(source,bytes) else Path(source).read_bytes()
    if name.lower().endswith('.csv'):
        try: text=data.decode('utf-8-sig')
        except UnicodeDecodeError: text=data.decode('cp932')
        rows=list(csv.reader(io.StringIO(text)))
    elif name.lower().endswith('.xlsx'):
        from openpyxl import load_workbook
        w=load_workbook(io.BytesIO(data),read_only=True,data_only=True)
        try:
            if sheet is None and len(w.sheetnames)!=1: raise ValueError('Multiple sheets: explicitly select a sheet')
            rows=list(w[sheet or w.sheetnames[0]].values)
        finally: w.close()
    else: raise ValueError('Use CSV or XLSX')
    return process_rows(rows,unit=unit,headerless=headerless,leap_policy=leap_policy)

def write_profile(records,path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['month','day','hour','minute','demand_kwh']);w.writeheader();w.writerows(records)

if __name__=='__main__':
    import json
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('--unit',required=True,choices=['kWh','kW']);p.add_argument('--sheet');p.add_argument('--headerless',action='store_true');p.add_argument('--leap-policy',choices=['reject','drop'],default='reject');a=p.parse_args()
    records,report=process_file(a.input,unit=a.unit,sheet=a.sheet,headerless=a.headerless,leap_policy=a.leap_policy);write_profile(records,a.output);print(json.dumps(report,indent=2))
