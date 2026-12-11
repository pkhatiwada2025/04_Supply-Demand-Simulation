"""Landscape A4 internal-review report; static charts from the completed Result.
Uses ReportLab CID Japanese font and Matplotlib's English chart labels. No new energy calculation.
"""
from io import BytesIO
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, Image, KeepTogether
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
import matplotlib.dates as mdates
from reporting import average_profile, power_frame, SUPPLY
from report_view import report_sections
from ui import COLORS
from simulation import VERSION

NAVY='#304675'; FONT='HeiseiKakuGo-W5'
LABELS={'demand_kwh':'Demand','pv_kwh':'PV','chp_kwh':'CHP','generation_kwh':'Generation','buy_kwh':'Grid import','sell_kwh':'Grid export','charge_kwh':'Charge','discharge_kwh':'Discharge','pv_direct_kwh':'PV direct','chp_direct_kwh':'CHP direct','soc_kwh':'Stored energy','soc_pct':'SOC'}

def chart_image(x, axis, kind, monthly=False, dates=False, limits=None):
    fig=Figure(figsize=(10.2,2.65),dpi=125); FigureCanvasAgg(fig)
    ax=fig.subplots(); ax.set_axisbelow(True); ax.grid(axis='y',color='#E5EBF3'); ax.set_ylabel('kWh' if monthly else ('%' if kind=='soc' else 'kW'))
    if kind=='supply':
        vals=[x[k].to_numpy() for k in SUPPLY]
        if monthly:
            bottom=0
            for k,v in zip(SUPPLY,vals):ax.bar(axis,v,bottom=bottom,label=LABELS[k],color=COLORS[k]);bottom=bottom+v
        else:ax.stackplot(axis,*vals,labels=[LABELS[k] for k in SUPPLY],colors=[COLORS[k] for k in SUPPLY],alpha=.85)
        for k in (['demand_kwh','pv_kwh','chp_kwh','generation_kwh','sell_kwh'] if monthly else ['demand_kwh','generation_kwh','sell_kwh']):ax.plot(axis,x[k],label=LABELS[k],color=COLORS[k],lw=1.15)
    elif kind=='soc':
        ax.plot(axis,x.soc_pct,label='SOC',color=COLORS['soc_pct']);ax.set_ylim(0,100)
        if limits:
            for y in limits:ax.axhline(y,color='#94A3B8',ls='--',lw=.8)
    else:
        for k in ['demand_kwh','pv_kwh','chp_kwh','buy_kwh','sell_kwh','charge_kwh','discharge_kwh']:
            ax.plot(axis,x[k],label=LABELS[k],color=COLORS[k],lw=1.1)
        twin=ax.twinx();twin.plot(axis,x.soc_kwh,label='Stored energy',color=COLORS['soc_kwh'],ls='--',lw=1);twin.set_ylabel('kWh');twin.set_ylim(bottom=0)
        h,l=ax.get_legend_handles_labels();hh,ll=twin.get_legend_handles_labels();ax.legend(h+hh,l+ll,loc='upper center',bbox_to_anchor=(.5,-.23),ncol=4,fontsize=7,frameon=False)
    if kind!='operation':ax.legend(loc='upper center',bbox_to_anchor=(.5,-.23),ncol=4,fontsize=7,frameon=False)
    if dates:
        locator=mdates.AutoDateLocator(minticks=3,maxticks=8);ax.xaxis.set_major_locator(locator);ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    elif not monthly:ax.set_xticks(axis[::8]);ax.tick_params(axis='x',labelsize=8)
    ax.set_ylim(bottom=0); fig.subplots_adjust(left=.075,right=.925,bottom=.30,top=.95)
    buf=BytesIO();fig.savefig(buf,format='png',dpi=125);buf.seek(0)
    return Image(buf,width=730,height=190)

def build_pdf(r, month_from=1, month_to=12, detail_start=None, detail_days=10):
    pdfmetrics.registerFont(UnicodeCIDFont(FONT))
    style=ParagraphStyle('body',fontName=FONT,fontSize=9,leading=11,wordWrap='CJK',textColor=colors.HexColor('#14243B'))
    heading=ParagraphStyle('heading',parent=style,fontSize=13,leading=18,textColor=colors.HexColor(NAVY),spaceAfter=6)
    title=ParagraphStyle('title',parent=heading,fontSize=19,leading=23,spaceAfter=8)
    small=ParagraphStyle('small',parent=style,fontSize=8,leading=11)
    def para(v,st=style):return Paragraph(escape(str(v)).replace('\n','<br/>'),st)
    def tbl(rows,widths):
        data=[[para(k),para(v)] for k,v in rows]
        t=Table(data,colWidths=widths,hAlign='LEFT',splitByRow=1)
        t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(0,-1),colors.HexColor('#E8EFFA')),('ROWBACKGROUNDS',(1,0),(-1,-1),[colors.white,colors.HexColor('#F5F7FA')]),('LINEBELOW',(0,0),(-1,-1),.25,colors.HexColor('#DCE5F0')),('TOPPADDING',(0,0),(-1,-1),2.5),('BOTTOMPADDING',(0,0),(-1,-1),2.5)]));return t
    def footer(c,doc):
        w,h=landscape(A4);c.setFillColor(colors.HexColor(NAVY));c.rect(32,h-25,w-64,4,fill=1,stroke=0)
        c.setFont(FONT,8);c.drawString(32,18,f'SMART SOLAR | V{VERSION} 社内レビュー版 / Internal review only');c.drawRightString(w-32,18,str(doc.page))
    buf=BytesIO();doc=SimpleDocTemplate(buf,pagesize=landscape(A4),leftMargin=32,rightMargin=32,topMargin=35,bottomMargin=32,title=f'Supply-Demand Simulation V{VERSION}')
    story=[para('需給シミュレーション報告書 / Supply–Demand Simulation',title),para('概算・社内レビュー用。設計確定・料金計算には使用しないでください。 / Preliminary internal review, not design approval.',small),Spacer(1,8)]
    groups=report_sections(r)
    # Seven report sections, including explicit not-implemented financial information.
    for i,(name,rows) in enumerate(groups):
        if i in (2,3,4):story.append(PageBreak())
        story.extend([para(name,heading),tbl(rows,[280,490]),Spacer(1,10)])
    if r.prepared.reference:
        story.extend([PageBreak(),para('既存Excel保存値 / Legacy reference only',heading),para('今回計算に連動しない参考値 / Not recalculated.',small)])
        for k in ('tariff','customer','business'):
            story.extend([para(k,heading),tbl(r.prepared.reference[k],[280,490]),Spacer(1,8)])
    story.extend([PageBreak(),para('計算検証・蓄電池導入効果 / Validation & battery comparison',heading),tbl([(k,f'{v:.3e} kWh') for k,v in r.checks.items()],[280,490]),Spacer(1,10)])
    if r.comparison:
        vals=r.output
        rows=[]
        for name,key,v,u in [('買電 / Import','buy_kwh',vals.buy_kwh.sum(),'kWh'),('売電 / Export','sell_kwh',vals.sell_kwh.sum(),'kWh'),('最大買電 / Peak import','peak_buy_kw',2*vals.buy_kwh.max(),'kW')]:
            a=r.comparison[key];rows.append((name,f'なし / Without {a:,.2f} → あり / With {v:,.2f} {u}; 差 / Difference {a-v:,.2f} {u}'))
        story.append(tbl(rows,[280,490]))
        fig=Figure(figsize=(10.2,2.35),dpi=125);FigureCanvasAgg(fig); axes=fig.subplots(1,3)
        for ax,(label,key,value,unit) in zip(axes,[('Grid import','buy_kwh',vals.buy_kwh.sum(),'kWh'),('Grid export','sell_kwh',vals.sell_kwh.sum(),'kWh'),('Peak import','peak_buy_kw',2*vals.buy_kwh.max(),'kW')]):
            ax.barh(['Without','With'],[r.comparison[key],value],color=['#94A3B8',NAVY]);ax.invert_yaxis();ax.set_title(label,fontsize=10);ax.set_xlabel(unit,fontsize=8);ax.tick_params(labelsize=8);ax.grid(axis='x',alpha=.15)
        fig.tight_layout(pad=1.1);img=BytesIO();fig.savefig(img,format='png');img.seek(0);story.append(Image(img,width=730,height=165))
    story.extend([Spacer(1,10),para('初期蓄電量の影響を含む。供給率は再エネ率ではない。入力根拠・暫定モデル・実測暦対応を確認。 / Initial energy affects results; non-grid share is not renewable share.',small)])
    x=r.report; avg=average_profile(x[x.timestamp.dt.month.between(month_from,month_to)])
    if avg.empty:avg=average_profile(x)
    story.extend([PageBreak(),para(f'時刻別平均 / Average daily profiles ({month_from}–{month_to}月)',heading),para('① 需給・蓄電池運転 / Operation',small),chart_image(avg,avg.index.tolist(),'operation'),para('② 需要供給構成 / Supply composition',small),chart_image(avg,avg.index.tolist(),'supply')])
    story.extend([PageBreak(),para('③ 月別需給 / Monthly results',heading),chart_image(r.monthly,r.monthly.index.strftime('%Y-%m').tolist(),'supply',monthly=True)])
    start=pd.Timestamp(detail_start or x.timestamp.iloc[0].date());end=start+pd.Timedelta(days=int(detail_days)) if detail_days!='all' else x.timestamp.iloc[-1]+pd.Timedelta(minutes=30)
    if detail_days=='all':start=x.timestamp.iloc[0]
    p=power_frame(x[(x.timestamp>=start)&(x.timestamp<end)])
    if p.empty:p=power_frame(x.iloc[:480])
    desc=f'{p.timestamp.iloc[0]:%Y-%m-%d %H:%M} – {p.timestamp.iloc[-1]:%Y-%m-%d %H:%M}'
    story.extend([PageBreak(),para('詳細需給 / Detailed operation '+desc,heading),para('④ 発電・蓄電池・系統連系 / Operation',small),chart_image(p,p.timestamp,'operation',dates=True),para('⑤ 需要供給構成 / Supply composition',small),chart_image(p,p.timestamp,'supply',dates=True),PageBreak(),para('⑥ SOC推移 / Battery SOC '+desc,heading),chart_image(p,p.timestamp,'soc',dates=True,limits=(r.battery.minimum*100,r.battery.maximum*100))])
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()
