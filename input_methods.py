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
    'math':Method('年間発電量・簡易分布','0.3a',pv_profile,guidance='固定の日照時間（6～18時）の推定分布。季節・気象変動なし。'),
    'regional':Method('年間発電量・地域別NEDO','0.3b',guidance='地域別の気象参照データで年間発電量を配分する予定です。'),
    'hourly':Method('1時間発電データ（PVsyst等）','0.4',template='pv_hourly'),
    'normalized':Method('30分発電データ','0.4',template='pv_30min'),
    'site':Method('年間発電量・地点別NEDO','0.6'),
    'capacity':Method('設備容量から発電量を推定','0.6'),
    'none':Method('PVなし','0.3a',zero),
}
DEMAND = {
    'daytime':Method('年間需要量・昼間需要型','0.3a',lambda idx,total: demand_profile(idx,total,'daytime'),guidance='8～18時は基準需要の1.5倍、その他は一定。毎日同じ仮定です。'),
    'constant':Method('年間需要量・一定需要型','0.3a',lambda idx,total: demand_profile(idx,total,'constant'),guidance='年間を通して一定の需要電力を仮定します。'),
    'reference':Method('年間需要量・既存案件参考','0.3b'),
    'normalized':Method('30分正規化済データ','0.4',template='demand_30min'),
    'raw':Method('需要生データ','0.5'),
    'hourly':Method('1時間需要データ','0.5'),
    'monthly':Method('月別需要量','0.5以降'),
}
CHP = {
    'annual':Method('年間発電量・一定出力','0.3a',chp_profile,guidance='年間発電量を全コマに均等配分。停止・保守期間なしの近似です。'),
    'none':Method('CHPなし','0.3a',zero),
    'profile':Method('30分発電データ','0.4',template='chp_30min'),
    'schedule':Method('定格出力・運転保守計画','0.5'),
}
REGISTRY={'pv':PV,'demand':DEMAND,'chp':CHP}
PRESETS={
    'basic':('簡易概算試算【Basic estimate】', {'pv':'math','demand':'daytime','chp':'annual'}),
    'regional':('地域別概算試算【Regional】', {'pv':'regional','demand':'reference','chp':'annual'}),
    'detailed':('実データ試算【Profile-based】', {'pv':'hourly','demand':'normalized','chp':'profile'}),
    'weather':('地点別気象試算【Site weather】', {'pv':'capacity','demand':'normalized','chp':'annual'}),
    'custom':('カスタム試算【Custom】', {}),
    'combined':('標準形式一括取込【Combined CSV / XLSX】', {}),
    'legacy':('既存Excel取込【Legacy Excel】', {}),
    'demo':('サンプル再現【V0.2 demo】', {}),
}

def missing_methods(settings):
    return [f'{name}: {methods[settings[name]].label}（V{methods[settings[name]].release}）' for name,methods in REGISTRY.items() if not methods[settings[name]].available]
