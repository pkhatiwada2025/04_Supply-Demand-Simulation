"""Input adapters for 30-minute local-JST interval energy. No dispatch logic."""
import math
import numpy as np
import pandas as pd
from engine import check_timestamps

COLUMNS = ['timestamp', 'demand_kwh', 'pv_kwh', 'chp_kwh']


def annual_index(year):
    return pd.date_range(f'{int(year)}-01-01', f'{int(year)+1}-01-01', freq='30min', inclusive='left')


def scale_weights(total, weights):
    total = float(total)
    w = np.asarray(weights, dtype=float)
    if not math.isfinite(total) or total < 0 or w.ndim != 1 or not len(w) or not np.isfinite(w).all() or (w < 0).any():
        raise ValueError('年間電力量・分布データは有限の非負値で指定してください。')
    if total == 0:
        return np.zeros(len(w))
    s = w.sum()
    if not np.isfinite(s) or s <= 0:
        raise ValueError('正の年間電力量には有効な分布が必要です。')
    return (w / s) * total


def demand_profile(index, total, pattern='daytime'):
    h = index.hour + index.minute / 60
    if pattern == 'daytime':
        # Same relative shape as the V0.2 sample: 1.5 times base demand, 08:00–18:00.
        w = np.where((h >= 8) & (h < 18), 1.5, 1.0)
    elif pattern == 'constant':
        w = np.ones(len(index))
    else:
        raise ValueError('未実装の需要パターンです。')
    return scale_weights(total, w)


def pv_profile(index, total):
    # Midpoint of each interval; fixed 06:00–18:00 daylight, all days.
    h = index.hour + index.minute / 60 + .25
    w = np.where((h >= 6) & (h < 18), np.maximum(0, np.sin(np.pi*(h-6)/12)), 0.)
    return scale_weights(total, w)


def chp_profile(index, total):
    return scale_weights(total, np.ones(len(index)))


def validate_frame(frame):
    if not len(frame):
        raise ValueError('入力データがありません。')
    if any(k not in frame.columns for k in COLUMNS[:3]):
        raise ValueError('必須列: timestamp, demand_kwh, pv_kwh（chp_kwh は任意）')
    x = frame.copy().reset_index(drop=True)
    x['timestamp'] = pd.to_datetime(check_timestamps(x['timestamp']))
    if 'chp_kwh' not in x:
        x['chp_kwh'] = 0.0
    for k in COLUMNS[1:]:
        x[k] = pd.to_numeric(x[k], errors='raise').astype(float)
        if not np.isfinite(x[k]).all() or (x[k] < 0).any():
            raise ValueError(f'{k}: 欠損・負値・非有限値があります。')
    return x[COLUMNS]


def is_full_year(frame):
    t = frame.timestamp
    return bool(len(t) and pd.DatetimeIndex(t).equals(annual_index(t.iloc[0].year)))


def sample_frame():
    """Original V0.2 demonstration, unchanged for regression comparison."""
    idx = annual_index(2026)
    h = idx.hour + idx.minute/60
    return pd.DataFrame({'timestamp':idx, 'demand_kwh':[20+10*(8<=v<18) for v in h],
                         'pv_kwh':[35*max(0,math.sin(math.pi*(v-6)/12)) for v in h],
                         'chp_kwh':0.0})


def template_csv(kind):
    """A one-day example, not a full-year dataset; energy per stated interval."""
    if kind == 'combined':
        idx = pd.date_range('2026-01-01', periods=48, freq='30min')
        x = pd.DataFrame({'timestamp':idx,'demand_kwh':20.,'pv_kwh':pv_profile(idx, 200.),'chp_kwh':0.})
    elif kind in ('pv_hourly','pv_30min','demand_30min','chp_30min'):
        step = 60 if kind == 'pv_hourly' else 30
        idx = pd.date_range('2026-01-01', periods=1440//step, freq=f'{step}min')
        k = kind.split('_')[0]+'_kwh'
        x = pd.DataFrame({'timestamp':idx,k:pv_profile(idx,200.) if k=='pv_kwh' else 20.})
    else:
        raise ValueError('Unknown template')
    return x.to_csv(index=False).encode('utf-8-sig')
