"""Reproduce the bilingual landscape review guide with ReportLab.
Run from any directory; uses the supplied non-confidential results screenshot. No network calls.
"""
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import ImageReader
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]; APP=ROOT/'01_Application'
OUT=APP/'manuals/SmartSolar_User_Manual.pdf'
V='0.3.2'; DATE='2026-12-11'
NAVY='#304675'; GOLD='#956510'; ORANGE='#B65B26'; TEAL='#087F76'; GREEN='#256B4D'; PURPLE='#62518D'; INK='#14243B'; GRAY='#52647B'
# Paired editorial sections, not screenshots. Japanese and English correspond in order.
PAGES=[
('利用目的・安全な利用','Purpose & safe use',NAVY,[
('本ツールについて','About the application','太陽光発電・CHP・電力需要・蓄電池の需給バランスを30分単位で計算します。年間電力量を使った概算から、時系列データを使う詳細試算まで対応します。年間の発電量・需要量の入力方法は個別に選択できます。','Evaluate PV, CHP, electricity demand and battery energy balance at 30-minute intervals. Use annual totals for a preliminary estimate or aligned time-series energy for a detailed scenario. Choose each input source independently.'),
('社内レビュー・意見収集専用','Review and feedback only','本版は個人GitHubと外部Streamlit Cloudでの試験運用です。正式な社内システムではなく、設計確定・投資判断・料金計算に使用しないでください。','This trial uses personal GitHub and external Streamlit Cloud. It is not a formally approved corporate production system. Do not use for final design, investment decisions or financial calculations.'),
('データセキュリティ','Data security','ダミー・合成データのみ使用してください。顧客の需要記録、実案件名・位置情報、機密資料・財務情報を入力しないでください。フィードバック時も機密情報を除いてください。','Use synthetic or dummy data only. Never upload actual customer records, confidential documents or financial information, or enter identifying project names or sensitive coordinates. Redact feedback screenshots.'),
('処理データの取扱い','Session data handling','アプリはアップロードや取得データをセッション内で処理し、意図的に永続保存しません。ただしクラウド側のログ・保持・削除を保証するものではありません。会社の承認・アクセス制限が必要です。','The app processes files and acquired profiles within its session without deliberately persisting them. This does not guarantee cloud-platform logging, retention or deletion. Company authorization and access controls are required.')]),
('アクセス・基本操作','Access & quick start',NAVY,[
('01 ホームから開始','01 Start from Home','レビュー用URLを開き、許可されたアカウントでアクセスしてください。ホームの「試算を開始する」を選択。ホームから1ページのクイックスタートPDFと詳細マニュアルPDFを取得できます。','Open the authorized review URL and sign in if required. Select Start Simulation on Home. Download the one-page Quick Start PDF or the full User Manual PDF from Home.'),
('02 案件・入力条件','02 Inputs','対象年を選択し、ダミーの案件情報を入力します。PV・需要・CHPのデータ方法をそれぞれ選び、年間電力量やファイル、蓄電池条件を設定します。CHPの初期設定はなしです。','Select the year and optional dummy project details. Choose PV, demand and CHP input methods independently, then set annual totals or upload files and enter battery conditions. CHP is off initially.'),
('03 入力確認・実行','03 Preview and run','不足・エラーがないことを確認し、入力確認（Preview）で年間合計や初日のグラフを確認します。計算実行（Run）で結果ページへ移動します。','Check required inputs and use Preview to inspect annual totals and the first-day profile. Run moves to Results after a successful calculation.'),
('04 結果から出力まで','04 Review and export','結果ページの左側で条件調整を行い、詳細データ・検証で数値整合性を確認します。レポート出力でCSV・JSONを取得し、必要な場合のみPDFを作成します。','Adjust settings in the Results sidebar; use Validation for numerical checks. Reports provides CSV and JSON, plus on-demand PDF generation.')]),
('案件情報・データの選択','Project information & choosing data',NAVY,[
('対象年と時刻','Year and time convention','対象年の日本標準時（JST）暦年を使用。通常年は17,520コマ、うるう年は17,568コマ。時系列はコマ開始時刻（00:00、00:30…）で、秒・タイムゾーン表記なし。','Use a calendar year in JST: 17,520 half-hours or 17,568 in a leap year. Time-series timestamps are local interval starts (00:00, 00:30, …), without seconds or timezone suffix.'),
('年間値のみの場合','If only annual totals are known','PVは簡易分布または利用可能なMETPV方式。需要は施設別・昼間需要型・一定需要型。CHPはなし、又は年間発電量を一定配分。','Choose basic or available METPV PV profiles; use a facility, daytime or constant demand profile. CHP can be disabled or modeled as a constant annual output.'),
('分布データ・電力量データ','Profile weights vs energy data','正規化分布は無次元の重みで、入力した年間値に配分します。30分電力量は各コマのkWhを直接使用し、年間値は合計から算出。実績やモデル出力の区別は利用者が確認します。','Normalized weights describe shape; the application scales them to a user-entered annual total. Interval energy is used directly and the annual total is derived from it. Uploaded energy may be measured or modeled.'),
('入力情報の注意','Project details','案件名や所在地等は任意・出力に反映されます。施設種別の選択で仮定需要分布が推奨されます。位置情報はMETPV自動取得の入力欄でのみ指定します。レビューではダミー情報のみ。','Project names, locations and other details are optional and appear in reports. Facility type can recommend an assumed demand shape. Coordinates appear only for automatic METPV. Use dummy information.')]),
('太陽光発電：年間値・気象分布','PV: annual energy and reference weather',GOLD,[
('年間発電量・簡易分布','Annual PV – Basic profile','年間PV電力量（kWh/年）を入力。毎日の6～18時の日照を仮定した分布です。季節・気象差をモデル化しないため概算用です。','Enter annual PV energy in kWh/year. The assumed daylight shape is fixed at 06:00–18:00 each day; it does not represent seasonal or weather variation.'),
('年間発電量・地域別METPV-20','Annual PV – Regional METPV','案件情報で地域を選択。10地域の代表地点候補分布は南向き・傾斜30°・月別温度補正（Method B）。許可された地域データが存在する場合のみ使用できます。','Select the project region. Ten candidate reference profiles use south-facing 30° tilt and monthly temperature correction (Method B). Available only when approved profile files are installed.'),
('年間発電量・METPV-20自動取得','Annual PV – Automatic METPV','許可された試験環境で、緯度・経度・傾斜角・方位角を指定し、取得ボタンを押します。年間発電量は利用者の指定値のままです。詳細は次ページ。','In an authorized trial, specify latitude, longitude, tilt and azimuth, then explicitly fetch. The annual PV energy remains the user’s input. See the next page.'),
('重要な前提','Key limitation','気象方式は年間発電量を時間分布に配分するもので、設備容量から年間発電量自体を算定するものではありません。温度補正済み分布を使用する場合は再度損失を控除しないでください。','Weather methods distribute annual energy; they do not independently estimate PV yield from installed capacity. Do not apply a second temperature or system-loss deduction to the normalized weather distribution.')]),
('METPV-20自動取得・再利用','Automatic METPV-20 acquisition & reuse',GOLD,[
('手順・方位角','Steps and orientation','許可済みの場合のみ、公開観測地点等の非機密座標を入力。傾斜0～90°、NEDO方位角0～359°の整数（南0°、西90°、北180°、東270°）。「NEDOデータ取得・処理」を押します。','Only when enabled and authorized, enter non-sensitive coordinates, such as a public observation station. Integer tilt 0–90°; NEDO azimuth 0–359°: south 0°, west 90°, north 180°, east 270°. Select Fetch & process.'),
('結果の確認','Check acquisition','観測地点名・距離・代表年・温度補正・分布重みの合計を確認。100 km上限は暫定です。最寄り地点が設置地点を代表するとは限りません。','Inspect station name, distance, representative-year basis, temperature method and normalized weight sum. The 100 km limit is provisional; nearest does not mean representative.'),
('再利用とエラー','Reuse and errors','取得データはセッション内で保持。年間PV・需要・CHP・蓄電池条件・表示期間を変更しても再取得しません。座標・傾斜・方位変更時は一致する取得が必要。通信失敗時は簡易分布・正規化分布・原本取込等へ明示的に変更します。','A successful profile is reused for annual totals, demand, CHP, battery and graph changes. Changed coordinates or orientation require a matching acquisition. If a request fails, explicitly select another input method; no silent substitution.'),
('試験運用・外部サービス','Experimental external service','開発者から初回ライブ取得成功の報告あり。広範な方位・傾斜、取得安定性、利用条件は未確認。自動取得の許可とアクセス制限が必要です。連続取得は制限されます。','Developer reported a successful initial live test. Broader orientations, download reliability and usage conditions are unverified. Authorization and restricted access are required. Repeated acquisition attempts are rate-limited.')]),
('METPV処理データ・検証出力','METPV processing and verification exports',GOLD,[
('処理の流れ','Processing sequence','気象・傾斜面日射原本 → 時刻・単位の暫定変換 → 30分配分 → 月別温度補正 → 正規化 → 年間PV値を掛けて電力量を算定。','Original weather and tilted irradiation → provisional unit/time conversion → half-hour split → monthly temperature correction → normalization → scale to annual PV kWh.'),
('原本・中間データ','Original & intermediate files','許可された自動取得では「METPV処理データ出力」を開き、出力ファイルを準備。原本2ファイル・時間別日射/気温・30分補正係数/補正後日射相当値・一括ZIPは出力許可が設定された場合のみ利用できます。','For authorized automatic acquisition, expand METPV Processing Data Export and prepare files. Original weather and tilted files, hourly irradiation/air temperature, half-hour temperature factors and adjusted proxies, and the ZIP are available only when export permission is enabled.'),
('分布・試算電力量','Reference and scenario exports','正規化重みと処理メタデータを確認。試算PV電力量は一致する計算済みスナップショットのみ。30分補正後日射相当値は計算上の代理量で、実測日射ではありません。代表年は実観測対象年とは異なります。','Inspect reference weights and processing metadata. Scaled PV energy appears only for a matching completed run. Temperature-adjusted irradiation is a calculated proxy, not measured irradiation. Reference-year weather is not weather observed in the simulated year.'),
('再取得不要・消去','No extra network request','出力のみのために再取得は行いません。取得データの解除で参照分布、関連結果・出力を消去します。元ファイル・加工データを外部へ共有する前に利用条件を確認してください。','Export does not request data again. Clear the acquired profile to remove its reference and associated results/exports. Confirm usage and redistribution terms before sharing any raw or derived weather data.')]),
('太陽光発電：ファイル入力','PV: file-based inputs',GOLD,[
('METPV-20生データ取込','Raw METPV-20 import','NEDOから取得した気象（hm…year.csv）と南向き30°傾斜面日射（rm…year_d000s30.csv）の2原本を指定。既存の暫定Method Bにより年間分布を作成。','Supply original meteorological hm…year.csv and tilted irradiation rm…year_d000s30.csv (south 30°). The existing provisional Method B produces the reference distribution.'),
('日射・正規化分布','Irradiation and normalized weights','日射データ：month, day, hour, minute, irradiation。単位kWh/m²又は30分平均W/m²を指定。正規化PV：同じ暦列とpv_weight。非負分布を年間発電量に配分します。','Irradiation: month, day, hour, minute, irradiation; select kWh/m² or mean W/m². Normalized PV uses the same calendar columns plus pv_weight. Nonnegative profiles are scaled to annual PV energy.'),
('30分・1時間発電電力量','30-min and hourly PV energy','timestamp と pv_kwh（kWh/コマ）又は pv_kw（平均kW）を用意。実績・モデル値を保持します。1時間PVは電力量を均等に2分割する近似です。','Provide timestamp and pv_kwh (kWh per interval) or pv_kw (average kW). Uploaded energy is preserved; hourly PV energy is split equally between the two half-hours.'),
('テンプレート・不足時','Templates and missing data','対応形式のCSV/Excel書式を利用。空欄・負値・欠損・重複・不正日時はエラー。PVがない場合は「太陽光発電なし」を選択。','Use the supported CSV/Excel templates. Blanks, negative values, missing/duplicate intervals and invalid times are errors. Select No PV where appropriate.')]),
('電力需要：年間値・施設パターン','Demand: annual and facility profiles',ORANGE,[
('施設別標準分布','Facility profile','年間需要量と施設種別を設定。事務所、学校、工場、商業、病院・介護、倉庫・物流、24時間稼働施設の仮定パターンを使用。平日と週末を対象年の暦に対応させます。','Select annual demand and a facility type. The seven assumed patterns cover office, school, factory, commercial, healthcare, warehouse and 24-hour operation. Weekday/weekend assignment follows the simulation calendar.'),
('平日・週末の仮定','Weekday/weekend assumptions','施設別の週末係数は事務所30%、学校20%、工場40%、商業・病院100%、倉庫50%、24時間100%。祝日、休業日、季節変動は未考慮。初期値・仮定を実績と混同しないでください。','Weekend factors: office 30%, school 20%, factory 40%, commercial/healthcare 100%, warehouse 50%, 24-hour 100%. No holiday, shutdown or seasonal correction. These are not measured data.'),
('昼間・一定需要型','Daytime or constant profile','昼間型は8～18時の需要を基準の1.5倍とし、他時間は一定。一定型は年間同一電力。入力した年間需要電力量に正規化されます。','Daytime uses 1.5× base demand from 08:00 to 18:00; the remainder is constant. Constant assumes identical power year-round. Both are scaled to annual demand.'),
('正規化需要分布','Normalized demand profile','month, day, hour, minute, demand_weight の非負分布を取込。年間需要を変更して同じ形状で比較できます。施設や運転条件が異なる場合の転用には注意が必要です。','Upload nonnegative month, day, hour, minute, demand_weight. Compare annual totals using the same shape; check suitability before reusing a profile for another facility.')]),
('電力需要：実績・生データ','Demand: interval and raw inputs',ORANGE,[
('30分需要電力量','30-minute demand data','timestamp と demand_kwh（kWh/30分）又は demand_kw（30分平均kW）を入力。1年分の時刻が必要です。平均kWは0.5を掛けて電力量へ換算します。','Use timestamp and demand_kwh (kWh/30 min) or demand_kw (mean kW). A complete calendar year is required. Mean kW is multiplied by 0.5 to obtain interval energy.'),
('需要生データ（CSV/Excel）','Raw demand CSV/Excel','日付列＋00:00～23:30の48値の行形式。単位を指定し、Excelは対象シートを選択。配布書式ではInput_Data、ヘッダーなしOFF。365日分を使用し、2月29日を含む生データは非対応。','Daily matrix: one date and 48 values (00:00–23:30). Select the unit and Excel worksheet. Generated templates use Input_Data and headerless OFF. The raw parser supports 365 days; February 29 is rejected.'),
('暦の一致・処理確認','Calendar and validation','対象年と実績データの暦を一致させます。年の対応変更を明示承認した場合も日数は変えません。曜日のずれに注意。需要合計・最大需要・欠損/重複の検証結果を入力確認で確認。','Match the selected year. Explicit calendar remapping may align month/day only; it never inserts or removes measured days and may shift weekdays. Preview totals, peak demand and validation.'),
('合成データ例','Synthetic example','2026年の365日×48コマに4 kWを入力し、生データの単位をkWに設定。計算上は2 kWh/コマ、年間35,040 kWh。標準化出力と一致することを確認します。','For a 2026 dummy matrix, enter 4 kW in every cell (365 × 48) and select kW. Expected: 2 kWh per half-hour and 35,040 kWh annually. Compare against the processed CSV.')]),
('CHP・蓄電池条件','CHP & battery conditions',GREEN,[
('CHP発電','CHP generation','初期設定はCHPなし。年間発電量・一定出力では年間値を全コマに均等配分（保守停止なし）。30分CHPは timestamp, chp_kwh 又は chp_kw を入力。','CHP is disabled initially. Annual CHP uses constant output with no maintenance outages. For interval CHP, upload timestamp and chp_kwh or chp_kw.'),
('容量・PCS・SOC','Capacity, PCS and SOC','例：430 kWh×96%＝実効412.8 kWh。SOC10～100%ならDOD90%、使用可能371.52 kWh。PCS100 kWなら30分の最大充放電量は50 kWh。','Example: 430 kWh × 96% = 412.8 kWh effective capacity. SOC 10–100% gives 90% DOD and 371.52 kWh usable energy. A 100 kW PCS limits each half-hour charge/discharge to 50 kWh.'),
('充放電効率・初期蓄電量','Efficiencies and initial energy','充電効率95%、放電効率95%なら往復効率90.25%。初期SOCは50%を許容範囲内に調整。初期・終了蓄電量の差を収支に含めます。容量補正とDODを二重控除しないでください。','95% charge and 95% discharge efficiencies give 90.25% round-trip efficiency. Initial SOC is 50% clamped to the allowed range. Include initial-to-final stored-energy change; do not double-apply capacity or DOD derating.'),
('運転モデル','Dispatch model','余剰発電を充電、不足時に放電。系統充電・劣化・高度ピーク制御・売電制限は未実装。直接供給配分はPV・CHPへの帰属の変更で、設備運転制御ではありません。','Charge from generation surplus and discharge into deficits. Grid charging, degradation, advanced peak control and export limitation are not modeled. Direct supply allocation changes attribution between PV and CHP, not equipment dispatch.')]),
('入力書式・計算実行','Templates, preview and calculation',PURPLE,[
('書式を取得','Download templates','データ方法と単位を先に選択。CSV書式は直接取得できます。「Excel書式を準備」でXLSXを生成し、表示されたダウンロードボタンから取得します。','Select source method and unit first. Download the CSV template directly, or select Prepare XLSX, then Download XLSX. Excel is generated on demand to avoid slowing ordinary input adjustments.'),
('データを入力・取込','Fill and upload','ExcelはInput_Dataシートの入力セルをすべて埋めます。Instructionsは説明用。列名・時刻・並び順を変更しないでください。生需要のみ日付＋48列形式。原本METPVは加工せず取込。','Fill all input cells in Input_Data; Instructions is guidance only. Preserve headers, timestamps and order. Raw demand uses a date + 48 values. METPV files retain their original format.'),
('入力確認と計算','Preview and run','年間値・ファイル・地域等の必須項目を設定すると、入力確認と計算実行が可能になります。入力確認で標準化データ・合計・初日パターンを確認。失敗時は表示された条件を修正。','Once required sources are present, preview and run. Preview standardized values, totals and first-day patterns. If validation fails, correct the indicated input rather than substituting assumed data.'),
('処理時間・データ保護','Processing and data handling','大きい処理では実際の処理中表示が出ます。意図的な待機はありません。アップロードは20 MBまで。ダミーデータのみ使用し、左側の「入力・結果を消去」を押し、「消去」で確定するとダミー初期値に戻ります。「取消」で中止できます。','Slow operations show a real processing indicator; no artificial delay is added. Upload limit is 20 MB per file. Use dummy data only. In the sidebar select Clear session data, then Clear to restore dummy defaults, or Cancel to keep inputs and results.')]),
('試算結果・条件調整','Results & quick adjustment',NAVY,[
('結果の読み方','Read the results','年間需要、発電、買電・売電、蓄電池損失を確認。供給源構成はPV直接・CHP直接・放電・買電の内訳。非系統供給率はCHPと初期蓄電量を含むため再エネ率ではありません。','Inspect demand, generation, import/export and battery losses. Supply composition separates PV direct, CHP direct, discharge and grid imports. Non-grid supply includes CHP and initial storage; it is not a renewable share.'),
('条件調整','Quick adjustment','左メニュー直下の条件調整で年間値（変更可能な方式のみ）と蓄電池・PCS・SOC・効率を変更。自動再計算OFFでは再計算ボタンを押すまで前回結果を保持します。','Quick adjustment sits directly under navigation. Change scalable annual totals, battery, PCS, SOC and efficiencies. With auto calculation off, the last valid result remains until Recalculate is pressed.'),
('蓄電池導入効果','Battery comparison','同一入力に対する蓄電池なし・ありの買電量、売電量、最大買電電力を比較。差分と削減率はエネルギー指標であり、金銭的効果ではありません。基準値0の比率は算出しません。','Compare grid import, export and peak import with and without the battery for the same inputs. Changes and percentages are energy indicators, not financial savings. A zero baseline has no percentage.'),
('詳細グラフ','Detailed graphs','平均時刻別・月別・詳細需給・供給源・SOCを確認。開始日と表示日数を変更し、必要な期間だけ描画。全期間表示は負荷が高くなるため必要時のみ使用します。','Inspect average daily, monthly and detailed operation, supply mix and SOC. Select a start date and duration; only the selected period is plotted. Full-year viewing may be slower and should be used only when needed.')]),
('検証・レポート出力','Validation & reports',PURPLE,[
('数値整合性','Numerical validation','AC側・需要供給・蓄電量収支、SOC・PCS制約、全期間収支を確認。すべての誤差は1e-6 kWh以下を目標としています。工学的妥当性・Excelとの独立検証とは異なります。','Inspect AC, supply, storage, SOC and PCS constraints and period energy balance. Residual tolerance is 1e-6 kWh. Internal numerical consistency does not establish independent Excel parity or engineering approval.'),
('全期間エネルギー収支','Period energy balance','PV＋CHP＋買電＝需要＋売電＋蓄電池損失＋（終了蓄電量−初期蓄電量）。SOCは各30分終了時の蓄電量。グラフの電力はkWh×2で表示されます。','PV + CHP + imports = demand + exports + battery losses + (final stored energy − initial stored energy). SOC is end-of-interval energy; chart power is interval kWh × 2.'),
('CSV・JSON','CSV and JSON exports','レポート出力ページで30分計算結果、月別集計、標準化入力、試算条件・検証JSONを取得。条件変更後も出力は前回計算済み条件と一致します。最新結果が必要なら再計算します。','Reports provides detailed and monthly CSV, standardized inputs and basis/validation JSON. Exports correspond to the last completed snapshot; recalculate to apply edited conditions.'),
('PDF報告書','PDF report','「PDF作成」を押し、作成完了後にPDFをダウンロード。A4横向きで、条件・検証・グラフを出力。共通期間設定を反映し、手動ズームは反映しません。料金・事業収支は未実装。','Select Generate PDF, then download when ready. Landscape A4 includes conditions, checks and plots. It follows shared date controls, not individual mouse zoom. Financial sections remain unimplemented.')]),
('操作例・再現性確認','Dummy examples & reproducibility',NAVY,[
('例1：年間値で試算','Example 1: annual totals','2026年、需要500,000 kWh（昼間型）、PV200,000 kWh（簡易分布）、CHPなし、蓄電池なし。計算例：買電300,243.17、売電243.17 kWh。需要・PV合計、充放電ゼロを確認。','2026, 500,000 kWh daytime demand, 200,000 kWh basic PV, no CHP or battery. Calculated example: imports 300,243.17 and exports 243.17 kWh. Check annual totals and zero charge/discharge.'),
('例2：蓄電池導入','Example 2: battery comparison','例1に430 kWh、96%、100 kW、SOC10～100%、効率95%/95%を設定。買電299,866.85 kWh、売電0。初期206.4→終了41.28 kWhの変化を含むため、削減量を単純な繰返し年の効果とみなさない。','Add 430 kWh, 96%, 100 kW, SOC 10–100%, 95%/95% efficiency. Import 299,866.85 kWh; export zero. Initial storage 206.4 falls to 41.28 kWh, so do not interpret the change as a cyclic annual benefit.'),
('例3：METPV方式','Example 3: weather-based PV','年間PV200,000 kWhはそのまま、地域別METPV（許可済みデータ）又は公開観測地点の自動取得（許可済み）を選択。地点・方位・検証を確認し、正規化合計1と年間PV値を確認。','Keep 200,000 kWh and choose regional METPV if approved, or automatic METPV for a public station if authorized. Check the station, orientation, validation, weight sum of one and annual PV total.'),
('例4：混合データ','Example 4: mixed sources','需要生データの合成例（35,040 kWh）、PV年間値100,000 kWh、CHP30分データ1 kWh/コマを組合せると、2026年のCHPは17,520 kWh。各入力年間値とエネルギー収支を確認。','Mix the dummy raw demand example (35,040 kWh), annual PV 100,000 kWh and 1 kWh of CHP each half-hour. In 2026 the CHP total is 17,520 kWh. Verify each annual input total and the energy balance.')]),
('開発状況・制約・今後','Development status & roadmap',PURPLE,[
('現在の実装','Current implementation','年間概算、独立入力、需要前処理、蓄電池需給、条件調整、詳細グラフ、CSV/JSON/PDF、METPV候補分布・実験的自動取得。V0.3.2では入力簡素化、書式、操作マニュアルと検証出力を追加。','Implemented: annual estimates, independent input methods, demand preprocessing, battery energy balance, adjustments, charts, CSV/JSON/PDF, candidate METPV profiles and experimental acquisition. V0.3.2 adds simplified inputs, templates, manual and verification exports.'),
('検証の状況','Verification status','旧版回帰、合成データと原本のオフライン検証を実施。開発者の初回ライブ取得成功報告あり。開発者によるGUI・クラウド動作報告あり。更新後の受入確認、別方位の実データ、独立工学検証は引き続き必要。','Regression and offline synthetic/original-file checks are documented separately. Initial live success was reported by the developer. The developer reports that the UI and cloud app run. Acceptance of this documentation/UI patch, real alternate-orientation data and independent engineering validation remain pending.'),
('制約','Limitations','設備容量からの年間PV算定、祝日・季節の需要推定、蓄電池劣化・系統充電・高度制御、CHP保守計画、料金・JEPX・事業収支は未実装。気象前処理の単位・時刻・代表年の妥当性は要確認。','No capacity-based annual PV yield, seasonal/holiday demand calibration, battery degradation/grid charging/advanced control, CHP maintenance schedule, tariffs, JEPX or profitability. Weather unit, timestamp and representative-year assumptions require review.'),
('今後の計画','Planned work','まず工学検証・ユーザー意見・安定化。その後、高度運転、年間PV算定・過去需要パターン、JEPX・料金計算、シナリオ比較・最適化、会社承認環境での正式運用を検討。','Prioritize engineering validation, feedback and stability. Later: advanced operation, annual PV yield and historical demand patterns, JEPX and tariffs, scenario comparison and optimization, and approved company deployment.')]),
('トラブル対応・フィードバック','Troubleshooting & feedback',NAVY,[
('取得できない・入力エラー','Acquisition or input failure','自動取得が失敗した場合は通信・許可設定・座標・傾斜・方位を確認。別のPV入力方式を明示選択。ファイルの列名・単位・日付・不足コマ・ワークシートを確認。','For failed acquisition, check connection, permission settings, coordinates and orientation. Explicitly choose another PV method if needed. For upload errors, check columns, units, calendar, missing slots and worksheet.'),
('表示が遅い・結果が古い','Slow view or stale result','詳細表示を10日などの短期間に戻し、必要に応じて自動再計算をOFF。条件変更通知がある場合は再計算。初回クラウド起動、通信、PDF作成には時間がかかる場合があります。','Use a short window such as 10 days, and disable automatic calculation for grouped edits. Recalculate if results are stale. Cloud cold starts, network calls and PDF generation can take time.'),
('意見・不具合報告','Feedback to developer','EPC部 プラモド：pkhatiwada@smartsolar.co.jp。コメント・改善提案を文章で、対象画面・期待した動作・実際の動作・操作手順を記載。必要に応じて機密情報を除いた画面キャプチャを添付。','EPC developer: pkhatiwada@smartsolar.co.jp. Write comments/suggestions in your own words, including the page, expected and observed behavior, and steps. Attach a redacted screenshot when helpful.'),
('公式参考資料','Official references','NEDO 日射量データベース、METPV-20閲覧システム、JEPX公式サイト（将来連携予定）。各データの利用条件を確認。外部機関による本ツールの承認を示すものではありません。','NEDO Solar Radiation Database, METPV-20 browser and JEPX (future integration). Confirm data usage terms. These references do not imply endorsement or an official API connection.')])]


def make():
    OUT.parent.mkdir(exist_ok=True);pdfmetrics.registerFont(UnicodeCIDFont('HeiseiKakuGo-W5'))
    W,H=landscape(A4); c=canvas.Canvas(str(OUT),pagesize=(W,H));c.setTitle('Supply–Demand Simulation | User Manual V'+V);c.setAuthor('EPC | Review edition')
    ja='HeiseiKakuGo-W5'; en='Helvetica'; margin=34; gutter=25; col=(W-2*margin-gutter)/2
    source=Image.open(APP/'assets/sms_logo2.webp').convert('RGBA')
    backing=Image.new('RGBA',source.size,'white');backing.alpha_composite(source);logo=ImageReader(backing.convert('RGB'))
    def para(text, font, size, width, color, leading, x,y):
        st=ParagraphStyle('x',fontName=font,fontSize=size,leading=leading,textColor=HexColor(color),wordWrap='CJK' if font==ja else None,spaceAfter=0)
        p=Paragraph(escape(text),st);_,h=p.wrap(width,500);p.drawOn(c,x,y-h);return y-h
    def header(i,j,e,accent):
        c.setFillColor(HexColor(NAVY));c.rect(0,H-9,W,9,fill=1,stroke=0)
        c.drawImage(logo,margin,H-55,width=132,height=44,mask='auto')
        c.setFont('Helvetica',9);c.setFillColor(HexColor(GRAY));c.drawRightString(W-margin,H-35,f'USER MANUAL  /  V{V} · DOC REV 1  /  {DATE}')
        c.setFillColor(HexColor(accent));c.roundRect(margin,H-97,W-2*margin,36,7,fill=1,stroke=0)
        c.setFillColor(white);c.setFont(ja,14);c.drawString(margin+12,H-82,f'{i:02d}  {j}');c.setFont('Helvetica-Bold',12);c.drawRightString(W-margin-12,H-82,e)
    def footer(i,total):
        c.setStrokeColor(HexColor('#DCE5F0'));c.line(margin,29,W-margin,29);c.setFillColor(HexColor(GRAY));c.setFont(ja,8);c.drawString(margin,16,'レビュー・意見収集専用  /  Dummy data only');c.setFont('Helvetica',8);c.drawRightString(W-margin,16,f'{i:02d} / {total:02d}')
    # Cover, original instructions, and a real results screenshot appendix.
    total=len(PAGES)+2
    c.setFillColor(HexColor(NAVY));c.rect(0,0,W,H,fill=1,stroke=0);c.setFillColor(white);c.roundRect(margin,H-120,220,80,6,fill=1,stroke=0);c.drawImage(logo,margin+10,H-113,width=200,height=66.667,mask='auto')
    c.setFillColor(white);c.setFont(ja,32);c.drawString(margin,H-158,'需給シミュレーション');c.setFont('Helvetica-Bold',27);c.drawString(margin,H-199,'Supply–Demand Simulation');c.setFont(ja,21);c.drawString(margin,H-246,'操作マニュアル  /  User Manual')
    c.setFillColor(HexColor('#E9B949'));c.rect(margin,H-274,90,4,fill=1,stroke=0)
    c.setFont('Helvetica',13);c.setFillColor(white);c.drawString(margin,H-310,f'V{V} · DOCUMENT REVISION 1  |  INTERNAL REVIEW  |  {DATE}')
    y=H-349
    para('年間電力量からの概算から時系列データによる詳細試算まで。30分単位の需給・蓄電池運転を検討します。',ja,13,col,'#E8EFFA',20,margin,y)
    para('From annual-energy estimates to detailed time-series analysis. Evaluate 30-minute energy balance and battery operation.',en,13,col,'#E8EFFA',20,margin+col+gutter,y)
    c.setFillColor(HexColor('#FFF5DA'));c.roundRect(margin,64,W-2*margin,65,7,fill=1,stroke=0)
    para('注意：外部クラウド・レビュー専用。ダミーデータのみ使用し、顧客・機密情報は入力しないでください。',ja,11,col-18,NAVY,16,margin+10,114)
    para('CAUTION: External cloud review only. Use dummy data; do not enter customer or confidential information.',en,11,col-18,NAVY,16,margin+col+gutter,114)
    c.setFillColor(white);c.setFont('Helvetica',9);c.drawString(margin,32,'EPC Department  /  Feedback: pkhatiwada@smartsolar.co.jp');c.drawRightString(W-margin,32,f'01 / {total:02d}');c.showPage()
    for i,(j,e,accent,pairs) in enumerate(PAGES,2):
        header(i,j,e,accent)
        c.setFillColor(HexColor('#E8EFFA'));c.roundRect(margin,H-126,col,18,4,fill=1,stroke=0);c.roundRect(margin+col+gutter,H-126,col,18,4,fill=1,stroke=0)
        c.setFillColor(HexColor(NAVY));c.setFont(ja,10);c.drawString(margin+8,H-120,'日本語');c.setFont('Helvetica-Bold',10);c.drawString(margin+col+gutter+8,H-120,'English')
        c.setStrokeColor(HexColor('#DCE5F0'));c.line(margin+col+gutter/2,H-132,margin+col+gutter/2,42)
        y=H-142
        for no,(jt,et,jp,ep) in enumerate(pairs,1):
            x2=margin+col+gutter
            yj=para(jt,ja,12,col,accent,16,margin,y);ye=para(et,'Helvetica-Bold',12,col,accent,16,x2,y)
            yj=para(jp,ja,11,col,INK,16,margin,yj-4);ye=para(ep,en,11,col,INK,15,x2,ye-4)
            y=min(yj,ye)-12
            if no<len(pairs):
                c.setStrokeColor(HexColor('#E5EBF3'));c.line(margin,y+5,W-margin,y+5);y-=4
        if i in (3,7,11) and y>112:
            y0=46; ht=43
            c.setFillColor(HexColor('#F1F5FA'));c.roundRect(margin,y0,W-2*margin,ht,5,fill=1,stroke=0)
            if i==11:
                c.setFillColor(HexColor('#DCE5F0'));c.roundRect(margin+22,y0+8,380,21,4,fill=1,stroke=0);c.setFillColor(HexColor(GREEN));c.roundRect(margin+60,y0+8,342,21,4,fill=1,stroke=0)
                c.setFillColor(white);c.setFont('Helvetica-Bold',10);c.drawCentredString(margin+231,y0+15,'90% DOD / 371.52 kWh usable')
                c.setFillColor(HexColor(INK));c.setFont('Helvetica',10);c.drawString(margin+420,y0+14,'430 kWh × 96% = 412.8 kWh effective')
            else:
                stages=([('入力','Inputs'),('確認','Preview'),('計算','Run'),('結果','Results'),('出力','Export')] if i==3 else [('原本','Raw pair'),('30分化','Half-hour'),('温度補正','Correction'),('正規化','Normalize'),('年間値','Scale')])
                bw=(W-2*margin-24)/len(stages)
                for n,(sj,se) in enumerate(stages):
                    x=margin+12+n*bw;c.setFillColor(HexColor(accent));c.roundRect(x,y0+6,bw-12,31,4,fill=1,stroke=0);c.setFillColor(white);c.setFont(ja,10);c.drawCentredString(x+(bw-12)/2,y0+23,sj);c.setFont('Helvetica',9);c.drawCentredString(x+(bw-12)/2,y0+12,se)
        if i==total-1:
            for label,url in [('NEDO Solar Radiation Database','https://www.nedo.go.jp/seika_hyoka/ZZFF_100041.html'),('METPV-20','https://domessolar.infop.nedo.go.jp/appww/metpv.html'),('JEPX','https://www.jepx.jp/')]:
                c.setFont('Helvetica',9);c.setFillColor(HexColor(NAVY));c.drawString(margin,y,label+'  |  '+url);c.linkURL(url,(margin,y-2,W-margin,y+10));y-=13
        if y<39:raise RuntimeError(f'Page {i} overflow: {y}')
        footer(i,total);c.showPage()
    header(total,'試算結果の画面例','Actual results screen',NAVY)
    screenshot=ROOT/'02_Development/manual_assets/results_dashboard.png'
    c.setFillColor(HexColor(GRAY));c.setFont(ja,9);c.drawString(margin,H-112,'実際の画面キャプチャ（抜粋） / Actual user-supplied screenshot (cropped)')
    sw=W-2*margin; sh=sw*567/1440
    c.drawImage(str(screenshot),margin,H-122-sh,width=sw,height=sh)
    top=H-134-sh
    para('需要・発電・買電・売電の年間値を確認。使用可能容量371.52 kWh、非系統供給率39.3%はこの画面例の値です。条件を変更すると結果も変化します。左側の条件調整で再計算し、検証・出力へ進みます。',ja,11,col,INK,15,margin,top)
    para('Check annual demand, generation, grid imports and exports. Usable capacity of 371.52 kWh and 39.3% non-grid supply are specific to this screenshot. Adjust conditions in the sidebar, recalculate, then review validation and export results.',en,10.5,col,INK,14.5,margin+col+gutter,top)
    footer(total,total);c.showPage()
    c.save();print(OUT)


def quick_start():
    """One-page flowchart, same logo and terminology as the full manual."""
    pdfmetrics.registerFont(UnicodeCIDFont('HeiseiKakuGo-W5'))
    ja='HeiseiKakuGo-W5'; W,H=landscape(A4); m=34; gap=27
    out=APP/'manuals/Quick_Start_Guide.pdf'
    c=canvas.Canvas(str(out),pagesize=(W,H));c.setTitle('Supply–Demand Simulation | Quick Start V'+V)
    im=Image.open(APP/'assets/sms_logo2.webp').convert('RGB')
    c.setFillColor(HexColor(NAVY));c.rect(0,H-9,W,9,fill=1,stroke=0)
    c.drawImage(ImageReader(im),m,H-82,width=162,height=54)
    c.setFillColor(HexColor(NAVY));c.setFont(ja,22);c.drawString(m+182,H-44,'需給シミュレーション クイックスタート')
    c.setFont('Helvetica-Bold',17);c.drawString(m+182,H-67,'Supply–Demand Simulation | Quick Start')
    c.setFont('Helvetica',9);c.drawRightString(W-m,H-84,f'V{V} · DOC REV 1 · {DATE}')
    def para(t,f,size,leading,x,y,w,color=INK):
        p=Paragraph(escape(t),ParagraphStyle('q',fontName=f,fontSize=size,leading=leading,textColor=HexColor(color),wordWrap='CJK' if f==ja else None));_,h=p.wrap(w,500);p.drawOn(c,x,y-h);return y-h
    def card(x,y,w,h,n,j,e,jt,et,accent):
        c.setFillColor(HexColor('#F4F7FB'));c.setStrokeColor(HexColor('#DCE5F0'));c.roundRect(x,y,w,h,8,fill=1,stroke=1)
        c.setFillColor(HexColor(accent));c.roundRect(x+10,y+h-33,26,23,5,fill=1,stroke=0);c.setFillColor(white);c.setFont('Helvetica-Bold',12);c.drawCentredString(x+23,y+h-25,str(n))
        c.setFillColor(HexColor(accent));c.setFont(ja,13);c.drawString(x+43,y+h-25,j)
        c.setFont('Helvetica-Bold',10.7);c.drawString(x+12,y+h-46,e)
        y1=para(jt,ja,10.5,13.5,x+12,y+h-56,w-24)
        y2=para(et,'Helvetica',10.0,12.5,x+12,y1-5,w-24)
        if y2<y+7:raise RuntimeError(f'Quick start overflow {n}: {y2}')
    def arrow(x,y,dx,dy):
        c.setStrokeColor(HexColor(NAVY));c.setFillColor(HexColor(NAVY));c.setLineWidth(1.7);c.line(x,y,x+dx,y+dy)
        ex,ey=x+dx,y+dy; import math
        angle=math.atan2(dy,dx); p=c.beginPath();p.moveTo(ex,ey);p.lineTo(ex-7*math.cos(angle-.45),ey-7*math.sin(angle-.45));p.lineTo(ex-7*math.cos(angle+.45),ey-7*math.sin(angle+.45));p.close();c.drawPath(p,fill=1,stroke=0)
    # Snake-shaped path: 1 → 2 → 3 ↓ 4 → 5 → 6 (right to left).
    bw=(W-2*m-2*gap)/3; bh=142; topy=H-253; boty=topy-bh-28
    xs=[m+i*(bw+gap) for i in range(3)]
    cards=[(1,'ホーム・案件情報','Home & project','試算開始。対象年、ダミー案件名、施設を入力。','Start simulation. Set the year, dummy project name and facility.',NAVY),(2,'発電・需要データ','PV / demand / CHP','年間値・分布・時系列データを個別に選択。CHP不要なら「なし」。','Choose annual, profile or interval data independently. Disable CHP if unused.',GOLD),(3,'蓄電池条件','Battery settings','容量、PCS、SOC範囲、容量補正、効率を設定。','Set capacity, PCS, SOC range, correction and efficiencies.',GREEN),(4,'入力確認・計算','Preview & run','入力値と年間合計を確認し、計算実行。','Review input values and annual totals, then run the simulation.',PURPLE),(5,'結果・条件調整','Results & adjustment','買電・売電・蓄電池効果を確認。左側で条件変更・再計算。','Review imports, exports and battery effects. Adjust and recalculate in the sidebar.',NAVY),(6,'検証・出力','Validate & export','数値整合性を確認。CSV・JSON・PDFを出力。','Check numerical consistency. Export CSV, JSON and PDF.',TEAL)]
    for idx,entry in enumerate(cards):
        x=xs[idx] if idx<3 else xs[5-idx]; y=topy if idx<3 else boty;card(x,y,bw,bh,*entry)
    for idx in (0,1):arrow(xs[idx]+bw+4,topy+bh/2,gap-8,0)
    arrow(xs[2]+bw/2,topy-4,0,-20)
    for idx in (2,1):arrow(xs[idx]-4,boty+bh/2,-gap+8,0)
    c.setFillColor(HexColor('#FFF5DA'));c.roundRect(m,50,W-2*m,89,7,fill=1,stroke=0)
    half=(W-2*m-30)/2
    para('注意：レビュー専用・ダミーデータのみ',ja,11.5,15,m+10,130,half,NAVY)
    para('個人GitHub・外部クラウド試験運用。顧客・機密データは入力しないでください。JEPX・料金計算は未実装です。',ja,10.5,14,m+10,110,half)
    para('CAUTION: Review only — dummy data only','Helvetica-Bold',11,14,m+20+half,130,half,NAVY)
    para('Personal GitHub / external cloud trial. Never enter customer or confidential data. JEPX and tariffs are not implemented.','Helvetica',10.5,13.5,m+20+half,110,half)
    c.setFillColor(HexColor(GRAY));c.setFont('Helvetica',9);c.drawString(m,32,'Feedback: pkhatiwada@smartsolar.co.jp  |  Include written comments and redacted screenshots.')
    c.drawRightString(W-m,17,'1 / 1');c.save();print(out)

if __name__=='__main__':
    make()
    quick_start()
