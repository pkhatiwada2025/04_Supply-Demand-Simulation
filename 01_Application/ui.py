"""Smart Solar theme and Plotly presentation; no dispatch calculations."""
from pathlib import Path
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from labels import L
from reporting import SUPPLY
NAVY='#304675'; RED='#ED503C'
SHORT={'demand_kwh':'需要 Demand','pv_kwh':'PV発電 PV','chp_kwh':'CHP発電 CHP','generation_kwh':'総発電 Generation','pv_direct_kwh':'PV直接 PV direct','chp_direct_kwh':'CHP直接 CHP direct','charge_kwh':'充電 Charge','discharge_kwh':'放電 Discharge','buy_kwh':'買電 Import','sell_kwh':'売電 Export'}
COLORS={'demand_kwh':'#ED503C','pv_kwh':'#956510','chp_kwh':'#087F76','generation_kwh':'#304675','pv_direct_kwh':'#956510','chp_direct_kwh':'#087F76','discharge_kwh':'#305B9A','charge_kwh':'#70AD47','buy_kwh':'#91AAD2','sell_kwh':'#8B93A1','soc_kwh':'#8064A2','soc_pct':'#8064A2'}
CSS='''<style>
.stApp {background:#F1F5FA; color:#14243B;}
[data-testid="stSidebar"] {background:#101E33;}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] small {color:#EDF3FB;}
[data-testid="stSidebar"] [data-testid="stNumberInput"] input {color:#14243B;}
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"], [data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] p {color:#14243B;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {color:#EDF3FB;}
[data-testid="stMetric"] {background:white;border:1px solid #DCE5F0;border-radius:12px;padding:15px 17px;box-shadow:0 2px 6px #14243b09;}
[data-testid="stMetricValue"] {color:#304675; font-size:clamp(1.1rem,2vw,1.85rem);}
[data-testid="stMetricLabel"] {color:#14243B;}
[data-testid="stHeader"] {background:#F1F5FA;}
.block-container {padding-top:2rem; padding-bottom:3rem;max-width:1550px;}
[data-testid="stPlotlyChart"] {background:white;border:1px solid #DCE5F0;border-radius:10px;padding:5px;}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#EDF3FB;}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {gap:.4rem;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding:.35rem .5rem;border-radius:6px;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {background:#304675;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:12px;}
.ss-kpi {background:white;border:1px solid #DCE5F0;border-radius:12px;padding:16px;min-height:170px;box-shadow:0 2px 8px #14243b0a;height:100%;}
.ss-kpi-title {font-size:1.05rem;font-weight:700;letter-spacing:.01em;}
.ss-kpi-big {font-size:clamp(1.25rem,2.1vw,2rem);font-weight:750;color:#14243B;line-height:1.25;margin:10px 0 4px;overflow-wrap:anywhere;font-variant-numeric:tabular-nums;}
.ss-unit {font-size:.76rem;color:#64748B;}
.ss-mini {display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;border-top:1px solid #E5EBF3;margin-top:9px;padding-top:8px;font-size:.83rem;color:#43566E;}
.ss-mini strong {color:#14243B;font-variant-numeric:tabular-nums;}
.ss-step {font-size:.78rem;font-weight:700;color:#304675;letter-spacing:.04em;margin-bottom:2px;}

/* Japanese-first, high contrast navigation and compact bilingual labels. */
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding:.8rem .65rem; border:1px solid #30425C; margin-bottom:.18rem; align-items:center;}
[data-testid="stSidebar"] [data-testid="stRadio"] label p {font-size:1.08rem!important;font-weight:650;line-height:1.65;white-space:normal;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {background:#2D4A89;border-color:#8AA8E1;box-shadow:inset 4px 0 #ED503C;}
[data-testid="stSidebar"] h3 {font-size:1.35rem;line-height:1.4;}
[data-testid="stWidgetLabel"] p {font-size:1rem;font-weight:550;}
[data-testid="stNumberInput"] input,[data-testid="stTextInput"] input {font-size:1.05rem;}
.ss-section {border-radius:8px;padding:12px 15px;margin-bottom:12px;border-left:6px solid var(--accent);background:var(--tint);color:var(--accent);font-weight:700;font-size:1.13rem;}
.ss-section small {font-weight:500;font-size:.86rem;margin-left:10px;}
.ss-section-note {color:#43566E;font-size:.86rem;font-weight:400;margin-top:4px;}
.ss-kpi-title {font-size:1.18rem;}.ss-mini {font-size:.93rem;}.ss-unit {font-size:.87rem;}
.ss-compare {background:white;border:1px solid #DCE5F0;border-radius:12px;padding:16px;margin-bottom:10px;}
.ss-bar-row {display:grid;grid-template-columns:6.5rem minmax(30px,1fr) minmax(92px,auto);gap:10px;align-items:center;margin:6px 0;font-size:.91rem;color:#43566E;}
.ss-bar-track {height:14px;background:#EDF1F6;border-radius:8px;overflow:hidden;}.ss-bar-fill {height:100%;border-radius:8px;}

/* Keep light sidebar widgets readable against the navy sidebar.
   The earlier broad paragraph rule also colored labels inside light buttons/alerts. */
[data-testid="stSidebar"] [data-testid="stButton"] button,
[data-testid="stSidebar"] [data-testid="stDownloadButton"] button {
    background:#E7EFF8 !important; color:#14243B !important; border:1px solid #A9BDD5 !important;
}
[data-testid="stSidebar"] [data-testid="stButton"] button p,
[data-testid="stSidebar"] [data-testid="stDownloadButton"] button p,
[data-testid="stSidebar"] [data-testid="stButton"] button span,
[data-testid="stSidebar"] [data-testid="stDownloadButton"] button span {color:#14243B !important;}
[data-testid="stSidebar"] button[data-testid*="primary"],
[data-testid="stSidebar"] button[kind="primary"] {background:#304675 !important;color:#FFFFFF !important;border-color:#8AA8E1 !important;}
[data-testid="stSidebar"] button[data-testid*="primary"] p,
[data-testid="stSidebar"] button[data-testid*="primary"] span,
[data-testid="stSidebar"] button[kind="primary"] p,
[data-testid="stSidebar"] button[kind="primary"] span {color:#FFFFFF !important;}
[data-testid="stSidebar"] [data-testid="stButton"] button:hover,
[data-testid="stSidebar"] [data-testid="stDownloadButton"] button:hover {outline:2px solid #8AA8E1;outline-offset:1px;}
[data-testid="stSidebar"] [data-testid="stAlert"] p,
[data-testid="stSidebar"] [data-testid="stAlert"] span,
[data-testid="stSidebar"] [data-testid="stAlert"] div {color:#14243B !important;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {color:#C4D1E3;}
[data-testid="stSidebar"] a {color:#A9C7F1 !important;}
</style>''' 

def brand(st):
    st.markdown(CSS,unsafe_allow_html=True)
    with st.sidebar:
        logo=Path(__file__).resolve().parent/'assets'/'sms_logo2.webp'
        if logo.exists():
            # White backing preserves contrast for the application logo.
            import base64
            data=base64.b64encode(logo.read_bytes()).decode('ascii')
            st.markdown(f'<div style="background:white;padding:12px;border-radius:8px"><img alt="Supply–Demand Simulation" src="data:image/webp;base64,{data}" style="width:100%;display:block"></div>',unsafe_allow_html=True)
        else: st.markdown('**SMART SOLAR**')
        st.markdown('### 需給シミュレーション')
        st.caption('Supply–Demand Simulation')

def finish(fig,y,axis_type=None,height=370):
    fig.update_layout(template='plotly_white',height=height,margin=dict(l=30,r=30,t=20,b=70),legend=dict(orientation='h',y=-.20,x=0,font=dict(size=11)),hovermode='x unified',paper_bgcolor='white',plot_bgcolor='white',font=dict(color='#14243B'),barmode='stack')
    fig.update_layout(yaxis=dict(title=y,rangemode='tozero',gridcolor='#E5EBF3'))
    if axis_type:fig.update_xaxes(type=axis_type)
    if axis_type=='category' and len(fig.data) and len(fig.data[0].x)>24:
        fig.update_xaxes(tickmode='array',tickvals=list(fig.data[0].x)[::4])
    return fig

def operation_chart(x,axis,kind='category'):
    fig=make_subplots(specs=[[{'secondary_y':True}]])
    for k in ['charge_kwh','discharge_kwh']:
        fig.add_bar(x=axis,y=x[k],name=SHORT.get(k,L[k]),marker_color=COLORS[k],secondary_y=False,opacity=.65)
    for k in ['demand_kwh','pv_kwh','chp_kwh','buy_kwh','sell_kwh']:
        fig.add_scatter(x=axis,y=x[k],name=SHORT.get(k,L[k]),mode='lines',line=dict(color=COLORS[k],width=2,dash='dot' if k in ['buy_kwh','sell_kwh'] else 'solid'),secondary_y=False)
    fig.add_scatter(x=axis,y=x.soc_kwh,name='蓄電量 Stored energy',mode='lines',line=dict(color=COLORS['soc_kwh'],dash='dash'),secondary_y=True)
    finish(fig,'kW',kind,430);fig.update_layout(barmode='group');fig.update_yaxes(title_text='kWh',rangemode='tozero',secondary_y=True,showgrid=False)
    return fig

def supply_chart(x,axis,monthly=False,kind='category'):
    fig=go.Figure()
    for k in SUPPLY:
        if monthly:fig.add_bar(x=axis,y=x[k],name=SHORT.get(k,L[k]),marker_color=COLORS[k])
        else:fig.add_scatter(x=axis,y=x[k],name=SHORT.get(k,L[k]),mode='lines',stackgroup='supply',line=dict(color=COLORS[k],width=.8))
    for k in (['demand_kwh','pv_kwh','chp_kwh','generation_kwh','sell_kwh'] if monthly else ['demand_kwh','generation_kwh','sell_kwh']):
        fig.add_scatter(x=axis,y=x[k],name=SHORT.get(k,L[k]),mode='lines+markers' if monthly else 'lines',line=dict(color=COLORS[k],width=2,dash='dot' if k=='sell_kwh' else 'solid'))
    return finish(fig,'kWh' if monthly else 'kW',kind,430)

def soc_chart(x):
    fig=go.Figure(go.Scatter(x=x.timestamp,y=x.soc_pct,name='SOC',line=dict(color=COLORS['soc_pct'],width=2)))
    finish(fig,'%', 'date',300);fig.update_yaxes(range=[0,100]);return fig


SECTION_COLORS={
    'project':('#304675','#E8EFFA'), 'method':('#62518D','#F0ECF8'),
    'pv':(COLORS['pv_kwh'],'#FFF5DA'), 'demand':('#AC4035','#FCECE9'),
    'chp':(COLORS['chp_kwh'],'#E2F4F1'), 'battery':('#256B4D','#E8F4EB'),
    'review':('#304675','#E8EFFA'),
}

def section(host,kind,japanese,english,note=''):
    from html import escape
    accent,tint=SECTION_COLORS[kind]
    message=f'<div class="ss-section-note">{escape(note)}</div>' if note else ''
    host.markdown(f'<div class="ss-section" style="--accent:{accent};--tint:{tint}">{escape(japanese)}<small>【{escape(english)}】</small>{message}</div>',unsafe_allow_html=True)


def battery_diagram(b):
    """SVG from validated battery settings; no change to the engine."""
    lo,hi,start=(100*v for v in (b.minimum,b.maximum,b.initial))
    x=40; width=620
    pos=lambda n:x+width*n/100
    ticks=''.join(f'<text x="{pos(v)}" y="119" text-anchor="middle" font-size="15" fill="#43566E">{v}%</text>' for v in (0,25,50,75,100))
    center=(pos(lo)+pos(hi))/2
    dod=hi-lo
    inner=f'<text x="{center}" y="79" text-anchor="middle" font-size="20" font-weight="700" fill="white">DOD {dod:g}%</text>' if dod>=24 else ''
    return f'''<div style="max-width:850px;margin:6px auto;background:white;border-radius:10px;padding:8px"><svg role="img" aria-label="SOC {lo:g} to {hi:g} percent, initial {start:g} percent" viewBox="0 0 710 138" style="width:100%;display:block">
    <rect x="40" y="49" width="620" height="44" rx="9" fill="#E4EAF1" stroke="#94A3B8" stroke-width="2"/>
    <rect x="660" y="60" width="15" height="22" rx="3" fill="#94A3B8"/>
    <rect x="{pos(lo)}" y="50" width="{width*dod/100}" height="42" rx="6" fill="#304675"/>{inner}
    <text x="{max(85,min(620,pos(start)))}" y="20" text-anchor="middle" font-size="16" font-weight="600" fill="#B54536">初期SOC {start:g}%</text>
    <path d="M{pos(start)-8} 29 H{pos(start)+8} L{pos(start)} 45 Z" fill="#ED503C"/>{ticks}
    </svg></div>'''


def supply_donut(non_grid,grid):
    total=non_grid+grid
    if total<=0:return None
    share=100*non_grid/total
    fig=go.Figure(go.Pie(labels=['非系統供給 / Non-grid','系統供給 / Grid'],values=[non_grid,grid],hole=.69,sort=False,direction='clockwise',marker=dict(colors=['#26815B','#91AAD2'],line=dict(color='white',width=1)),textinfo='none',hovertemplate='%{label}<br>%{value:,.1f} kWh (%{percent})<extra></extra>'))
    fig.update_layout(template='plotly_white',height=265,margin=dict(l=12,r=12,t=10,b=10),showlegend=False,paper_bgcolor='white',annotations=[dict(text=f'<b>{share:.1f}%</b><br><span style="font-size:12px">非系統供給率</span>',x=.5,y=.5,xref='paper',yref='paper',showarrow=False,font=dict(size=24,color='#14243B'))])
    return fig


def comparison_html(rows):
    from html import escape
    blocks=[]
    for name,base,current,unit in rows:
        scale=max(base,current,0)
        change=base-current
        percent=f'（{100*abs(change)/base:.1f}%）' if base>0 else '（基準値0のため比率なし）'
        word='減少' if change>=0 else '増加'
        bars=''
        for label,v,c in [('なし / Without',base,'#94A3B8'),('あり / With',current,'#304675')]:
            width=100*v/scale if scale>0 else 0
            bars+=f'<div class="ss-bar-row"><span>{label}</span><div class="ss-bar-track"><div class="ss-bar-fill" style="width:{width:.6f}%;background:{c}"></div></div><strong style="text-align:right;color:#14243B">{v:,.1f}</strong></div>'
        blocks.append(f'<div style="margin-bottom:16px"><strong>{escape(name)} ({escape(unit)})</strong>{bars}<div class="ss-unit">{word}：{abs(change):,.1f} {escape(unit)} {percent}</div></div>')
    return '<div class="ss-compare">'+''.join(blocks)+'<div class="ss-unit">各指標ごとに同じ尺度で比較 / Same scale within each metric</div></div>'

# V0.3 color hierarchy and continuous view controls.
SECTION_COLORS['demand']=('#B65B26','#FFF0DF')
SECTION_COLORS['review']=('#62518D','#F0ECF8')
SECTION_COLORS['method']=('#304675','#E8EFFA')
CSS=CSS.replace('</style>','''
.ss-section {background:var(--accent);color:white;border-left:0;}
.ss-section small,.ss-section-note {color:white!important;}
.ss-subheading {border-radius:5px;padding:6px 10px;font-size:.91rem;font-weight:650;margin:6px 0;background:var(--tint);color:var(--accent);}
[data-testid="stSidebar"] {min-width:280px;}
[data-testid="stSidebar"] [data-testid="stNumberInput"] input {font-size:1rem;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding:.42rem .6rem;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {overflow-y:auto;}
</style>''')

def subheading(host,kind,japanese,english):
    from html import escape
    accent,tint=SECTION_COLORS[kind]
    host.markdown(f'<div class="ss-subheading" style="--accent:{accent};--tint:{tint}">{escape(japanese)} / {escape(english)}</div>',unsafe_allow_html=True)


def time_navigation(fig,start,end):
    """Keep all points; range selector sets initial view and supports drag/zoom."""
    fig.update_xaxes(range=[str(start),str(end)],rangeslider=dict(visible=True,thickness=.10),type='date')
    fig.update_layout(dragmode='pan',uirevision=f'{start}-{end}',margin=dict(l=40,r=40,t=24,b=105),height=max(390,fig.layout.height or 430))
    return fig

# Compact review layout: preserve legibility and sidebar contrast.
CSS=CSS.replace('</style>',"""
.block-container {padding-top:1.5rem;padding-bottom:2rem;}
[data-testid="stMain"] [data-testid="stVerticalBlock"] {gap:.65rem;}
.ss-section {padding:9px 12px;margin-bottom:5px;font-size:1.06rem;}
.ss-subheading {padding:5px 9px;margin:3px 0;}
.ss-kpi {padding:12px;min-height:135px;}
.ss-kpi-big {margin:6px 0 3px;}
.ss-mini {margin-top:5px;padding-top:5px;}
[data-testid="stMetric"] {padding:9px 11px;}
[data-testid="stMain"] button[kind="primary"],
[data-testid="stMain"] button[data-testid="stBaseButton-primary"] {min-height:3rem;font-weight:700;}
.st-key-home_start button {min-height:3.6rem !important;font-size:1.15rem;font-weight:750;}
</style>""")
