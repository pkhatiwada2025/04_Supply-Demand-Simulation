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


def welcome_page(st,goto,manual_bytes):
    st.title('需給シミュレーション【Supply–Demand Simulation】')
    st.caption(f'V{VERSION} · {ISSUE_DATE} · 社内レビュー・意見収集用 / Internal review and feedback only')
    security_notice(st)
    a,b=st.columns(2)
    with a:
        st.markdown('### 本ツールについて')
        st.write('年間の発電・需要から30分単位の需給バランスを計算し、蓄電池導入効果を検討します。概算から時系列データによる詳細試算まで、PV・需要・CHPを個別に選択できます。')
        st.markdown('**使用できるデータ**')
        st.write('年間電力量、地域別METPV、METPV-20自動取得（許可された試験環境のみ）・原本取込、日射量・正規化分布、施設別仮定需要、30分電力量、1時間PV、需要生データ。利用可能な方法は設定によって異なります。')
        st.info('JEPX・料金・事業収支は今後の開発予定です。')
    with b:
        st.markdown('### About this tool')
        st.write('Estimate annual energy balance in 30-minute intervals and evaluate battery effects. From approximate annual inputs to detailed time-series simulations, select PV, demand and CHP sources independently.')
        st.markdown('**Supported data**')
        st.write('Annual energy, regional METPV, automatic METPV-20 (authorized trial only) and original file imports, irradiation and normalized profiles, assumed facility demand, 30-minute energy, hourly PV, and raw demand. Availability depends on configuration.')
        st.info('JEPX, tariffs and financial analysis are future work.')
    a,b,c=st.columns(3)
    if a.button('試算を開始する【Start simulation】',type='primary',use_container_width=True):goto('input')
    quick=ROOT/'manuals/Quick_Start_Guide.pdf'
    if quick.is_file():b.download_button('クイックスタート【Quick Start PDF】',quick.read_bytes(),f'Quick_Start_Guide_V{VERSION}.pdf','application/pdf',use_container_width=True)
    else:b.caption('簡易ガイド未配置 / Quick Start PDF not installed.')
    if manual_bytes:c.download_button('操作マニュアル【User manual PDF】',manual_bytes,f'SmartSolar_User_Manual_V{VERSION}.pdf','application/pdf',use_container_width=True)
    else:c.caption('マニュアル未配置 / Manual not installed.')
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
