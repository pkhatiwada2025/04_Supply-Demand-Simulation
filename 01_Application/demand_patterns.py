"""Provisional theoretical 24-hour weights, not measured facility data."""
import numpy as np
FACILITIES={'未指定':'Unspecified','工場':'Factory','事務所':'Office','学校・教育施設':'School','商業施設':'Commercial','病院・介護施設':'Healthcare','倉庫・物流施設':'Warehouse','24時間稼働施設':'24-hour operation','その他':'Other'}
PATTERNS={
'事務所':([15,15,15,15,15,20,35,65,85,90,95,90,85,95,100,95,85,70,45,25,20,15,15,15],.30),
'学校・教育施設':([8,8,8,8,8,10,20,45,85,100,95,95,90,95,85,65,40,20,12,10,8,8,8,8],.20),
'工場':([25,25,25,25,25,30,50,85,95,100,95,95,80,95,95,95,95,90,80,65,45,30,25,25],.40),
'商業施設':([12,12,12,12,12,12,15,20,35,65,85,95,100,95,95,100,95,95,90,85,70,40,20,15],1.),
'病院・介護施設':([50,48,48,48,50,55,65,75,85,95,100,95,95,95,100,95,90,85,80,75,70,65,60,55],1.),
'倉庫・物流施設':([20,20,20,20,20,25,45,70,90,100,90,85,80,90,95,90,85,70,50,35,25,20,20,20],.50),
'24時間稼働施設':([100]*24,1.)}

def facility_weights(index, facility):
    if facility not in PATTERNS:
        raise ValueError('施設別パターン未定義。昼間・一定需要型を選択 / No facility pattern; choose daytime or constant.')
    hourly, weekend=PATTERNS[facility]
    # Hourly average level repeated for both half hours; weekend factor scales whole day.
    return np.asarray(hourly,dtype=float)[index.hour]*np.where(index.dayofweek>=5,weekend,1.)
