"""Bilingual review UX; no calculation logic or network calls."""
from urllib.parse import quote
from pathlib import Path
import re
from review_config import ROOT, ISSUE_DATE, CONTACT, SECURITY_JA, SECURITY_EN, NEDO_URL, METPV_URL, JEPX_URL
from simulation import VERSION


def security_notice(st):st.warning(SECURITY_JA+'\n\n'+SECURITY_EN)


def feedback_url():
    subject=f'Supply-Demand Simulation V{VERSION} Feedback'
    body='ご意見・改善提案 / Comments & suggestions:\n\n対象画面 / Page:\n\n期待した動作 / Expected:\n\n実際の動作・操作手順 / Observed behavior and steps:\n\n必要に応じて機密情報を除いた画面キャプチャを添付してください。 / Attach a redacted screenshot if useful. Dummy data only.'
    return f'mailto:{CONTACT}?subject={quote(subject)}&body={quote(body)}'


def feedback(st):
    st.markdown('**ご意見・不具合報告【Feedback】**')
    st.caption('コメント・改善提案を文章でお知らせください。不具合は操作手順と機密情報を除いた画面キャプチャを添付してください。 / Describe suggestions or issues in writing; include steps and a redacted screenshot if useful.')
    st.markdown(f'[メールを送る / Send feedback]({feedback_url()})')
    st.caption('EPC部 プラモド / '+CONTACT)


def confirm_document(st,host,key,label,data,name):
    state='home_doc_confirmation'
    if not data:
        host.caption(label+' — 未配置 / Not installed.')
        return
    if host.button(label,key='request_'+key,use_container_width=True):
        st.session_state[state]=key
    if st.session_state.get(state)==key:
        host.caption('PDFをダウンロードしますか？ / Download this PDF?')
        host.download_button('ダウンロード / Download',data,name,'application/pdf',key='download_'+key,use_container_width=True)
        if host.button('取消 / Cancel',key='cancel_'+key,use_container_width=True):
            st.session_state.pop(state,None);st.rerun()


def welcome_page(st,goto,manual_bytes):
    st.title('需給シミュレーション【Supply–Demand Simulation】')
    st.caption(f'V{VERSION} · {ISSUE_DATE} · 社内レビュー・意見収集用 / Internal review and feedback only')
    security_notice(st)
    a,b=st.columns(2)
    with a:
        st.markdown('### 本ツールについて')
        st.write('PV・CHP・電力需要・蓄電池の30分単位の需給バランスを計算し、買電・売電量や時間帯別の電力推移をグラフで確認できます。蓄電池導入効果の検討や買売電計画の参考に活用でき、試算レポート・CSVを出力できます。')
    with b:
        st.markdown('### About this tool')
        st.write('Simulate PV, CHP, demand and battery operation at 30-minute intervals. Review grid import/export volumes and time profiles in graphs to support battery sizing studies and electricity purchase/sale planning. Download simulation reports and CSV data.')
    with st.expander('対応データ・入力方法【Supported data & inputs】'):
        st.markdown('**太陽光発電 / PV:** 年間発電量＋簡易・地域代表地点・最寄り観測地点の分布、METPV原本・日射量・正規化分布、30分・1時間発電電力量 / Annual energy with basic, regional or nearest-station profile; raw METPV, irradiation, normalized weights, 30-min or hourly energy.')
        st.markdown('**需要 / Demand:** 年間需要量＋施設別・昼間・一定分布、正規化分布、30分電力量、日付＋48コマのCSV/Excel / Annual demand with facility, daytime or constant profile; normalized weights, 30-min energy, daily 48-slot CSV/Excel.')
        st.markdown('**CHP:** なし・年間発電量（一定出力）・30分発電電力量 / None, constant annual output or 30-min energy.')
        st.markdown('**蓄電池 / Battery:** 容量・PCS・SOC範囲・充放電効率 / Capacity, PCS, SOC limits and efficiencies.')
        st.caption('METPVの利用可否は設定・許可に依存。年間PV発電量は入力値であり、発電量自体の推定は行いません / METPV availability depends on settings and permissions; annual PV energy is user-supplied, not estimated.')
    st.caption('JEPX・料金・事業収支・売買電最適化は未実装 / JEPX, tariffs, financial analysis and optimized trading are not implemented.')
    a,b=st.columns(2)
    quick=ROOT/'manuals/Quick_Start_Guide.pdf'
    confirm_document(st,a,'quick','クイックスタート【Quick Start PDF】',quick.read_bytes() if quick.is_file() else None,f'Quick_Start_Guide_V{VERSION}.pdf')
    confirm_document(st,b,'manual','操作マニュアル【User manual PDF】',manual_bytes,f'SmartSolar_User_Manual_V{VERSION}.pdf')
    if st.button('試算を開始する【Start simulation】',key='home_start',type='primary',use_container_width=True):
        st.session_state.pop('home_doc_confirmation',None);goto('input')
    with st.expander('はじめての方へ【Quick Start】'):
        a,b=st.columns(2)
        a.markdown('1. 案件情報・対象年を設定。\n2. PV・需要・CHPのデータを選択。\n3. 蓄電池条件を入力。\n4. 入力確認・計算実行。\n5. 結果・条件調整を確認。\n6. CSV・PDFを出力。')
        b.markdown('1. Set project details and year.\n2. Select PV, demand and CHP data.\n3. Enter battery settings.\n4. Preview and run.\n5. Inspect results and adjust settings.\n6. Export CSV or PDF.')
        st.caption('初期値はダミー例。実案件データは入力しないでください / Initial values are dummy examples; do not enter real project data.')
    with st.expander('更新情報・参考資料【What’s new & references】'):
        st.write('V0.3.2: bilingual welcome and manual, independent inputs, Excel templates, METPV verification exports (permission-dependent), faster selected-period charts, review safeguards.')
        st.markdown(f'[NEDO 日射量データベース]({NEDO_URL}) · [METPV-20 閲覧システム]({METPV_URL}) · [JEPX（future integration）]({JEPX_URL})')
        st.caption('第三者の公式資料。公式API連携・推奨を示すものではありません / External references; no official API or endorsement implied.')


def filename(result,suffix,extension):
    # Only safe ASCII for cross-platform filenames, no directories or user-provided HTML.
    name=re.sub(r'[^A-Za-z0-9_-]+','_',str(result.settings.get('project',''))).strip('_-')[:48] or 'simulation'
    return f'{name}_V{VERSION}_{result.created[:10]}_{suffix}.{extension}'
