"""Explicit operator opt-ins; never infer authorization from an app warning.
Streamlit root-level string secrets are exposed as environment variables.
"""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ISSUE_DATE='2026-12-11'
CONTACT='pkhatiwada@smartsolar.co.jp'
NEDO_URL='https://www.nedo.go.jp/seika_hyoka/ZZFF_100041.html'
METPV_URL='https://domessolar.infop.nedo.go.jp/appww/metpv.html'
JEPX_URL='https://www.jepx.jp/'
SECURITY_JA='⚠️ 社内レビュー・意見収集専用。個人GitHub・外部クラウドでの試験運用です。ダミーデータのみ使用し、顧客データ・機密資料・実案件の位置情報を入力しないでください。'
SECURITY_EN='Review and feedback only. Trial on personal GitHub and external cloud. Use dummy data only; no customer records, confidential documents or sensitive project locations.'

def enabled(name):return os.getenv(name,'')=='1'
def offline_review():return (ROOT/'REVIEW_BUILD.json').is_file()
def developer_tools():return enabled('SMARTSOLAR_DEVELOPER') and not offline_review()
def regional_allowed():return developer_tools() or enabled('SMARTSOLAR_REGIONAL_APPROVED') or offline_review()
def export_allowed():return enabled('SMARTSOLAR_METPV_EXPORT_APPROVED') and not offline_review()

def visible_methods(k):
    from input_methods import REGISTRY
    from tools.download_nedo_data import live_enabled
    order={'pv':['math','regional','gps','nedo_raw','irradiation','weights','actual','hourly','none'], 'demand':['facility','daytime','constant','normalized','actual','raw'], 'chp':['none','annual','profile']}[k]
    if k=='pv':
        if not (regional_allowed() and any((ROOT/'data/pv_profiles').glob('*.csv'))):order.remove('regional')
        if not (live_enabled() or developer_tools()):order.remove('gps')
    return [m for m in order if REGISTRY[k][m].available]

def user_defaults():
    # Preserve historical DEFAULTS and preset fixtures for engineering regression.
    from copy import deepcopy
    from simulation import DEFAULTS
    s=deepcopy(DEFAULTS);s.update(preset='custom',chp='none')
    return s

def enforce_visible(s):
    """Called on session start/rerun. Reject now-forbidden modes without running old conditions."""
    changed=False
    if not developer_tools() and s['preset']!='custom':s['preset']='custom';changed=True
    if s['preset'] not in ('combined','legacy','demo'):
        for k, fallback in [('pv','math'),('demand','daytime'),('chp','none')]:
            if s[k] not in visible_methods(k):s[k]=fallback;changed=True
    return changed
