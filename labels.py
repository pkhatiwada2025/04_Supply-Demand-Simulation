"""Presentation labels only; internal calculation keys are unchanged."""
L = {
 'demand_kwh':'需要電力量【Demand】', 'pv_kwh':'PV発電量【PV generation】',
 'chp_kwh':'CHP発電量【CHP generation】','generation_kwh':'総発電量【Total generation】',
 'direct_kwh':'直接供給量【Direct supply】','pv_direct_kwh':'PV直接供給量【PV direct supply】',
 'chp_direct_kwh':'CHP直接供給量【CHP direct supply】','charge_kwh':'蓄電池充電量【Battery charge】',
 'discharge_kwh':'蓄電池放電量【Battery discharge】','buy_kwh':'買電量【Grid import】',
 'sell_kwh':'売電量【Grid export】','soc_kwh':'蓄電量【Stored energy】',
 'soc_pct':'SOC【State of charge】','loss_kwh':'蓄電池損失【Battery loss】',
 'balance_error_kwh':'AC側収支誤差【AC balance residual】','timestamp':'日時【Timestamp】',
 'self_kwh':'自家消費相当量【Non-grid demand supply】',
 }
MODES={'demo':'サンプルデータ【Synthetic demonstration】','normalized':'標準形式データ取込【CSV / XLSX import】','legacy':'既存Excel結果取込【Legacy Excel import】'}
ALLOC={'proportional':'比例按分【Proportional】','pv_first':'PV優先【PV first】','chp_first':'CHP優先【CHP first】'}
CHP={'input':'入力データを使用【Use input column if present】','none':'CHPなし【No CHP】','flat':'年間平均出力（近似）【Annual average approximation】'}
