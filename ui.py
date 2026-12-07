"""Smart Solar theme and Plotly presentation; no dispatch calculations."""
from pathlib import Path
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from labels import L
from reporting import SUPPLY
NAVY='#304675'; RED='#ED503C'
COLORS={'demand_kwh':'#C53C32','pv_kwh':'#E4A229','chp_kwh':'#15978C','generation_kwh':'#304675','pv_direct_kwh':'#E9B949','chp_direct_kwh':'#49A99A','discharge_kwh':'#7189C0','charge_kwh':'#39A56D','buy_kwh':'#A6B9D8','sell_kwh':'#8D799B','soc_kwh':'#303B50','soc_pct':'#304675'}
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
</style>'''

def brand(st):
    st.markdown(CSS,unsafe_allow_html=True)
    with st.sidebar:
        logo=Path(__file__).resolve().parent/'assets'/'sms_logo2.webp'
        if logo.exists():
            # White logo backing keeps the corporate navy lettering readable.
            import base64
            data=base64.b64encode(logo.read_bytes()).decode('ascii')
            st.markdown(f'<div style="background:white;padding:12px;border-radius:8px"><img alt="SMART SOLAR" src="data:image/webp;base64,{data}" style="width:100%;display:block"></div>',unsafe_allow_html=True)
        else: st.markdown('**SMART SOLAR**')
        st.markdown('### 需給シミュレーション')
        st.caption('Supply–Demand Simulation · V0.2')

def finish(fig,y,axis_type=None,height=370):
    fig.update_layout(template='plotly_white',height=height,margin=dict(l=15,r=15,t=18,b=15),legend=dict(orientation='h',y=-.23,x=0,font=dict(size=11)),hovermode='x unified',paper_bgcolor='white',plot_bgcolor='white',font=dict(color='#14243B'),barmode='stack')
    fig.update_layout(yaxis=dict(title=y,rangemode='tozero',gridcolor='#E5EBF3'))
    if axis_type:fig.update_xaxes(type=axis_type)
    if axis_type=='category' and len(fig.data) and len(fig.data[0].x)>24:
        fig.update_xaxes(tickmode='array',tickvals=list(fig.data[0].x)[::4])
    return fig

def operation_chart(x,axis,kind='category'):
    fig=make_subplots(specs=[[{'secondary_y':True}]])
    for k in ['charge_kwh','discharge_kwh']:
        fig.add_bar(x=axis,y=x[k],name=L[k],marker_color=COLORS[k],secondary_y=False,opacity=.65)
    for k in ['demand_kwh','pv_kwh','chp_kwh','generation_kwh','buy_kwh','sell_kwh']:
        fig.add_scatter(x=axis,y=x[k],name=L[k],mode='lines',line=dict(color=COLORS[k],width=2,dash='dot' if k in ['buy_kwh','sell_kwh'] else 'solid'),secondary_y=False)
    fig.add_scatter(x=axis,y=x.soc_kwh,name=L['soc_kwh'],mode='lines',line=dict(color=COLORS['soc_kwh'],dash='dash'),secondary_y=True)
    finish(fig,'kW',kind,430);fig.update_layout(barmode='group');fig.update_yaxes(title_text='kWh',rangemode='tozero',secondary_y=True,showgrid=False)
    return fig

def supply_chart(x,axis,monthly=False,kind='category'):
    fig=go.Figure()
    for k in SUPPLY:
        if monthly:fig.add_bar(x=axis,y=x[k],name=L[k],marker_color=COLORS[k])
        else:fig.add_scatter(x=axis,y=x[k],name=L[k],mode='lines',stackgroup='supply',line=dict(color=COLORS[k],width=.8))
    for k in (['demand_kwh','pv_kwh','chp_kwh','generation_kwh','sell_kwh'] if monthly else ['demand_kwh','generation_kwh','sell_kwh']):
        fig.add_scatter(x=axis,y=x[k],name=L[k],mode='lines+markers' if monthly else 'lines',line=dict(color=COLORS[k],width=2,dash='dot' if k=='sell_kwh' else 'solid'))
    return finish(fig,'kWh' if monthly else 'kW',kind,430)

def soc_chart(x):
    fig=go.Figure(go.Scatter(x=x.timestamp,y=x.soc_pct,name=L['soc_pct'],line=dict(color=NAVY,width=2)))
    finish(fig,'%', 'date',300);fig.update_yaxes(range=[0,100]);return fig
