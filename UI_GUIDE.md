# V0.2 UI integration notes
Theme colors approximate the supplied Smart Solar logo and Mori-san's dashboard. Merge config.toml with existing configuration if present. Keep the logo in assets/ (subject to company permission). Restart Streamlit after theme changes.

In app.py, retain existing st.set_page_config and all calculation code. Add the following after page configuration, replacing the existing title only. Avoid duplicate titles. The exact insertion point requires inspection of app.py.

```python
from pathlib import Path
logo_path = Path(__file__).resolve().parent / "assets" / "sms_logo2.webp"
st.sidebar.image(str(logo_path), width=180)
st.title("需給シミュレーション【Supply–Demand Simulation】")
st.caption("太陽光・CHP・蓄電池 | V0.2 | 開発版【Development version】")
st.caption("エネルギー収支計算・料金計算未実装【Energy balance only; tariff calculation not implemented】")
```

Translate widget labels but preserve keys, defaults, units, internal option values and logic. Example for allocation (adapt to existing variable and widget key; do not blindly replace):
```python
labels = {"pv_first": "太陽光優先【PV first】", "proportional": "比例配分【Proportional】"}
# Add format_func=lambda x: labels.get(x, x) to existing selectbox.
```

Use navy headers, pale blue background, white KPI cards, solar red accents. Separate input data, battery settings, CHP settings, results and exports. Keep chart changes separate from calculation changes. Verify chart legend, month labels and units before release. No source code was available for direct integration or testing; these are starter assets, not a completed V0.2 application.
