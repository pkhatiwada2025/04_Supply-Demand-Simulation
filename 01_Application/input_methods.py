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
 'math':('年間発電量・簡易分布【Annual PV – Basic profile】','⚠️ 固定の6～18時分布、季節変動なし / Assumed daylight shape; no seasonality.'),
 'regional':('年間発電量・地域別METPV-20【Annual PV – Regional METPV】','⚠️ 南向き30°の代表年候補データ。年間発電量は指定値 / Reference weather, south 30°; annual energy supplied by user.'),
 'gps':('年間発電量・METPV-20自動取得【Annual PV – Automatic METPV】','⚠️ 試験機能。年間発電量を地点別分布に配分 / Experimental distribution of user-specified annual energy.'),
 'nedo_raw':('METPV-20生データ取込【Raw METPV-20 import】','⚠️ 南向き30°の原本2ファイル・暫定温度補正 / Original pair, south 30°, provisional temperature correction.'),
 'irradiation':('30分日射データ取込【30-min irradiation】','日射量から分布を作り年間発電量に配分 / Irradiation shape scaled to annual PV energy.'),
 'weights':('正規化発電分布データ取込【Normalized PV profile】','無次元の非負分布を年間発電量に配分 / Dimensionless weights; annual energy adjustable.'),
 'actual':('30分発電電力量データ取込【30-min PV energy】','実績またはモデルの電力量を保持 / Uploaded measured or modeled interval energy; no scaling.'),
 'hourly':('1時間発電電力量データ取込【Hourly PV energy】','⚠️ 1時間電力量を均等に2分割 / Hourly energy split equally into two half-hours.'),
 'none':('太陽光発電なし【No PV】','PVを0とします / Zero PV generation.')},
 'demand':{
 'facility':('年間需要量・施設別標準分布【Facility profile】','⚠️ 平日・週末の仮定分布。祝日・季節補正なし / Assumed pattern, no holidays or seasonality.'),
 'daytime':('年間需要量・昼間需要型【Daytime profile】','⚠️ 8～18時は基準の1.5倍 / Assumed 1.5× daytime demand.'),
 'constant':('年間需要量・一定需要型【Constant profile】','年間一定電力を仮定 / Assumed constant power.'),
 'normalized':('正規化需要分布データ取込【Normalized demand profile】','無次元分布を年間需要量に配分 / Dimensionless weights scaled to annual demand.'),
 'actual':('30分需要電力量データ取込【30-min demand data】','入力電力量を保持 / Uploaded interval energy, no scaling.'),
 'raw':('需要生データ取込【Raw demand CSV/Excel】','日付＋48コマ。うるう年の生データは未対応 / Date + 48 slots; raw leap-year matrix unsupported.')},
 'chp':{
 'none':('CHP発電なし【No CHP】','CHPを0とします / Zero CHP generation.'),
 'annual':('年間発電量・一定出力【Annual CHP – Constant output】','⚠️ 全コマ均等、保守停止なし / Constant output, no maintenance schedule.'),
 'profile':('30分発電電力量データ取込【30-min CHP energy】','入力電力量を保持 / Uploaded interval energy, no scaling.')}
}
for _kind,_methods in _USER_LABELS.items():
    for _id,(_label,_guidance) in _methods.items():
        REGISTRY[_kind][_id]=replace(REGISTRY[_kind][_id],label=_label,guidance=_guidance)
PV['normalized']=PV['actual']
PRESETS['custom']=('個別データ入力【Independent inputs】',{})
