"""Central method registry. Extend adapters, not the dispatch engine."""
from dataclasses import dataclass
from profiles import demand_profile, pv_profile, chp_profile

@dataclass(frozen=True)
class Method:
    label: str
    release: str
    adapter: object = None
    template: str = ''
    guidance: str = ''
    @property
    def available(self):
        return self.adapter is not None


def zero(index, total=0, **kwargs):
    return chp_profile(index,0)

PV = {
    'math':Method('年間発電量・簡易分布【Basic profile】','0.3a',pv_profile,guidance='固定の日照時間（6～18時）の推定分布。季節・気象変動なし。'),
    'regional':Method('年間発電量・地域の気象で配分【Regional weather】','0.3b',guidance='地域別の気象参照データで年間発電量を配分する予定です。'),
    'hourly':Method('1時間発電データ（PVsyst等）','0.4',template='pv_hourly'),
    'normalized':Method('30分発電データ','0.4',template='pv_30min'),
    'site':Method('年間発電量・地点別NEDO','0.6'),
    'capacity':Method('設備容量から発電量を推定','0.6'),
    'none':Method('PVなし','0.3a',zero),
}
DEMAND = {
    'daytime':Method('年間需要量・昼間需要型【Daytime】','0.3a',lambda idx,total: demand_profile(idx,total,'daytime'),guidance='8～18時は基準需要の1.5倍、その他は一定。毎日同じ仮定です。'),
    'constant':Method('年間需要量・一定需要型【Constant】','0.3a',lambda idx,total: demand_profile(idx,total,'constant'),guidance='年間を通して一定の需要電力を仮定します。'),
    'reference':Method('年間需要量・既存案件参考','0.3b'),
    'normalized':Method('30分正規化済データ','0.4',template='demand_30min'),
    'raw':Method('需要生データ','0.5'),
    'hourly':Method('1時間需要データ','0.5'),
    'monthly':Method('月別需要量','0.5以降'),
}
CHP = {
    'annual':Method('年間発電量・一定出力【Annual average】','0.3a',chp_profile,guidance='年間発電量を全コマに均等配分。停止・保守期間なしの近似です。'),
    'none':Method('CHPなし','0.3a',zero),
    'profile':Method('30分発電データ','0.4',template='chp_30min'),
    'schedule':Method('定格出力・運転保守計画','0.5'),
}
REGISTRY={'pv':PV,'demand':DEMAND,'chp':CHP}
PRESETS={
    'basic':('簡易概算試算【Basic estimate】', {'pv':'math','demand':'daytime','chp':'annual'}),
    'regional':('地域の気象を使う概算【Regional weather estimate】（開発中）', {'pv':'regional','demand':'reference','chp':'annual'}),
    'detailed':('実データ試算【Profile-based】（開発中）', {'pv':'hourly','demand':'normalized','chp':'profile'}),
    'weather':('地点・設備条件から発電推定【Site-specific estimate】（開発中）', {'pv':'capacity','demand':'normalized','chp':'annual'}),
    'custom':('カスタム試算【Custom】', {}),
    'combined':('標準形式一括取込【Combined CSV / XLSX】', {}),
    'legacy':('既存Excel取込【Legacy Excel】', {}),
    'demo':('サンプル再現【V0.2 demo】', {}),
}

def missing_methods(settings):
    return [f'{name}: {methods[settings[name]].label}（V{methods[settings[name]].release}）' for name,methods in REGISTRY.items() if not methods[settings[name]].available]

PRESET_HELP={
 'basic':'年間の需要・発電量だけで試算。毎日の仮定パターンを使用します。 / Annual totals with assumed daily profiles.',
 'regional':'地域ごとの日射・気温の参考データ（NEDO）でPV発電の時期を推定し、既存案件の需要パターンを使用する予定です。年間発電量は入力値のままです。現在は簡易概算を使用してください。 / Planned: regional weather and reference demand profiles.',
 'detailed':'PVsystや実測需要等を組み合わせる予定です。現時点では標準形式一括取込をご利用ください。 / Use combined import for available profiles.',
 'weather':'緯度・経度、傾斜角、方位角、設備容量、日射・気温から発電量を推定する予定です。 / Planned site-specific PV modeling.',
 'custom':'各入力方法を個別に選択できます。対応済みの組み合わせで試算してください。 / Mix supported methods.',
 'combined':'標準形式の30分需要・発電データを一括で読み込みます。 / Import aligned 30-minute profiles.',
 'legacy':'既存Excelの保存値を読み込み、同一条件の需給計算を比較できます。 / Recalculate saved legacy profiles.',
 'demo':'V0.2のデモ用入力を再現します。実案件ではありません。 / Synthetic example.'}

# V0.3 independent adapters: context-aware handlers are dispatched in simulation.py.
def contextual(*args, **kwargs):
    raise RuntimeError('Use independent_profile with source context')
PV.update({
 'regional':Method('地域選択（簡易設定）【Regional NEDO】','0.3',contextual,guidance='年間発電量を地域の参考気象で配分 / Scales annual PV using candidate weather profile.'),
 'weights':Method('正規化PV分布【PV weights】','0.3',contextual),
 'irradiation':Method('30分日射データ【Irradiation】','0.3',contextual),
 'actual':Method('30分発電電力量【Actual PV】','0.3',contextual),
 'hourly':Method('1時間発電量【Hourly PV】','0.3',contextual,guidance='1時間値を均等に2分割 / Uniform half-hour split; approximate.'),
 'nedo_raw':Method('METPV-20 生データ取込【Raw NEDO】','0.3',contextual,guidance='暫定モデル・南向き30°の2ファイル / Candidate model, two south 30° files.'),
})
# Preserve old internal PV method ID for compatibility (actual 30-minute energy).
PV['normalized']=PV['actual']
DEMAND.update({
 'facility':Method('施設別標準パターン【Facility-specific】','0.3',contextual,guidance='仮定の平日・週末パターン。祝日・季節補正なし / Assumed pattern, no holidays or seasonality.'),
 'normalized':Method('正規化需要分布【Demand weights】','0.3',contextual),
 'actual':Method('30分需要電力量【Actual demand】','0.3',contextual),
 'raw':Method('需要生データ【Raw demand】','0.3',contextual),
})
CHP['profile']=Method('30分発電電力量【Actual CHP】','0.3',contextual)
PRESETS['regional']=('地域の気象を使う概算【Regional weather estimate】',{'pv':'regional','demand':'daytime','chp':'annual'})
PRESETS['detailed']=('実データ試算【Profile-based】',{'pv':'actual','demand':'actual','chp':'none'})
PRESET_HELP['regional']='地域のNEDO参照気象で年間PV発電量を配分。需要は仮定パターンを選択できます。候補データ・許可確認が必要。 / Regional candidate weather shape; annual PV total unchanged.'
PRESET_HELP['detailed']='30分の発電・需要データを読み込みます。各入力方法を変更できます。 / Independent actual profiles; mix methods as needed.'

PV['gps']=Method('緯度・経度指定（詳細設定）【GPS weather · experimental】','0.3.1',contextual,guidance='年間発電量は入力値を保持。観測地点の参考気象で分布を作成 / Distributes annual PV using nearest-station reference weather; not annual yield estimation.')
PRESETS['gps']=('地点の気象を使う概算【GPS weather · experimental】',{'pv':'gps','demand':'daytime','chp':'annual'})
PRESET_HELP['gps']='緯度・経度・傾斜角・方位角からNEDO参照分布を取得する実験機能。年間発電量は入力値を保持 / Experimental, annual generation is user-specified.'

# V0.3.2: user-facing terminology only; preserve all adapter and preset IDs.
from dataclasses import replace
_USER_LABELS={
 'pv':{
  'math':('年間発電量・簡易分布【Annual PV – Basic profile】','6～18時の簡易発電パターンを毎日繰り返し、年間発電量を配分します。季節・気象変動は考慮しません。 / Uses the same assumed 06:00–18:00 daylight profile every day, scaled to annual PV energy; no seasonal or weather variation.'),
  'regional':('年間発電量・地域別METPV-20【Annual PV – Regional METPV】','選択地域の代表1地点のMETPV-20平均年参考データ（南向き・傾斜角30°）から作成した発電分布に、指定年間発電量を配分します。設置地点の実気象とは異なる場合があります。 / Scales a preprocessed average-year METPV-20 profile from one representative station per region (south-facing, 30° tilt) to the specified annual PV energy; actual site weather may differ.'),
  'gps':('年間発電量・METPV-20自動取得【Annual PV – Automatic METPV】','入力座標に最も近い観測地点のMETPV-20平均年気象・指定方位角／傾斜角の傾斜面日射データを取得し、暫定温度補正を含む30分発電分布を作成します。年間発電量は入力値です。 / Fetches nearest-station average-year weather and inclined-plane irradiation for the requested orientation, prepares a 30-min profile with provisional temperature correction, and scales it to user-specified annual energy.'),
  'nedo_raw':('METPV-20生データ取込【Raw METPV-20 import】','同一地点のMETPV-20気象・傾斜面日射量の原本2ファイル（南向き30°）を使用します。暫定温度補正と30分分布への変換を行い、指定年間発電量を配分します。 / Processes the original weather and inclined-plane irradiation file pair from the same station (south 30°), applies provisional temperature correction, and scales the 30-min distribution to annual PV energy.'),
  'irradiation':('30分日射データ取込【30-min irradiation】','30分日射量（kWh/m²又は平均W/m²）を発電分布の重みとして使用し、指定年間発電量を配分します。設備容量からの発電量推定や追加の温度補正は行いません。 / Uses 30-min irradiation as distribution weights, scaled to annual PV energy; no capacity-based yield estimate or additional temperature correction.'),
  'weights':('正規化発電分布データ取込【Normalized PV profile】','アップロードした非負の無次元発電分布を正規化し、指定年間発電量に配分します。年間発電量を変更しても分布の形状は維持されます。 / Normalizes uploaded nonnegative dimensionless weights and scales them to annual PV energy, retaining the distribution shape.'),
  'actual':('30分発電電力量データ取込【30-min PV energy】','実績又はモデルの30分電力量を使用します。平均kWの場合は0.5時間を乗じてkWhに変換し、年間発電量は合計から求めます。再配分は行いません。 / Uses uploaded measured or modeled interval energy; average kW is converted to kWh, annual energy is summed, and no rescaling is applied.'),
  'hourly':('1時間発電電力量データ取込【Hourly PV energy】','1時間電力量を均等に2分割して30分電力量に変換します。年間合計は保持しますが、時間内の変動は再現できません。 / Splits each hourly energy value equally into two half-hours, preserving annual energy but not within-hour variation.'),
  'none':('太陽光発電なし【No PV】','太陽光発電量を全時間帯で0とします。 / Assumes zero PV generation in every interval.'),
 },
 'demand':{
  'facility':('年間需要量・施設別標準分布【Facility profile】','選択施設の平日・週末の仮定需要パターンを使用し、指定年間需要量を配分します。実測値ではなく、祝日・季節変動は考慮しません。 / Uses assumed facility-specific weekday/weekend patterns scaled to annual demand; not measured data; no holiday or seasonal correction.'),
  'daytime':('年間需要量・昼間需要型【Daytime profile】','毎日8～18時の需要を基準の1.5倍、その他を基準値として年間需要量を配分します。曜日・季節変動は考慮しません。 / Assumes demand at 1.5× base level from 08:00 to 18:00 each day, otherwise at base level; no weekday or seasonal variation.'),
  'constant':('年間需要量・一定需要型【Constant profile】','年間需要量を全30分コマに均等配分します。年間を通じて需要電力が一定であると仮定します。 / Distributes annual demand equally over all half-hour intervals, assuming constant power throughout the year.'),
  'normalized':('正規化需要分布データ取込【Normalized demand profile】','アップロードした非負の無次元需要分布を正規化し、指定年間需要量に配分します。年間需要量を変更しても分布の形状は維持されます。 / Normalizes uploaded nonnegative dimensionless demand weights and scales them to annual demand, preserving the distribution shape.'),
  'actual':('30分需要電力量データ取込【30-min demand data】','実績又はモデルの30分需要電力量を使用します。平均kWは0.5時間を乗じてkWhに変換します。年間需要量は合計から求め、再配分は行いません。 / Uses uploaded measured or modeled interval energy; converts average kW to kWh and sums annual demand without rescaling.'),
  'raw':('需要生データ取込【Raw demand CSV/Excel】','日付＋48コマの需要CSV／Excelを標準30分電力量データへ変換します。指定単位に従いkWhに換算し、年間合計を求めます。うるう年の生データ形式は未対応です。 / Converts date-plus-48-slot CSV/Excel data into standard half-hour energy, converts units to kWh and sums annual demand; raw leap-year matrices are unsupported.'),
 },
 'chp':{
  'none':('CHP発電なし【No CHP】','CHP発電量を全時間帯で0とします。 / Assumes zero CHP generation.'),
  'annual':('年間発電量・一定出力【Annual CHP – Constant output】','年間CHP発電量を全30分コマに均等配分します。停止・保守期間や負荷変動は考慮しません。 / Distributes annual CHP energy equally across intervals, without outages, maintenance or load variation.'),
  'profile':('30分発電電力量データ取込【30-min CHP energy】','実績又はモデルの30分CHP発電電力量を使用します。平均kWはkWhに換算し、年間合計を求めます。再配分は行いません。 / Uses uploaded measured or modeled CHP energy, converts average kW to kWh, and sums annual energy without rescaling.'),
 },
}
for _kind,_methods in _USER_LABELS.items():
    for _id,(_label,_guidance) in _methods.items():
        REGISTRY[_kind][_id]=replace(REGISTRY[_kind][_id],label=_label,guidance=_guidance)
PV['normalized']=PV['actual']
PRESETS['custom']=('個別データ入力【Independent inputs】',{})
