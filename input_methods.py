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
