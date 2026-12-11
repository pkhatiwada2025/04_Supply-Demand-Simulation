# Decision log — V0.3.1

Previous decisions remain in `V0.3_REQUIREMENTS_AND_DECISIONS.md` and the roadmap history.

| ID | Decision | Status |
|---|---|---|
| GPS-D01 | Preserve V0.3 source, physical engine and legacy compatibility; revision 0.3.1 | Implemented, local acceptance pending |
| GPS-D02 | Merge orientation support, retain in-memory uploads; reference Method B | Implemented, engineering approval pending |
| GPS-D03 | User-supplied annual PV preserved; one active profile per session; no automatic fetch | Implemented and offline tested |
| GPS-D04 | Live acquisition disabled; developer opt-in only after permission; reviewer marker denies live | Implemented and offline tested |
| GPS-D05 | One developer source and allowlisted release snapshot; no user ZIP now | Implemented |
| GPS-D06 | 100 km distance limit and leap interpolation retained provisionally | Requires engineering confirmation |
| GPS-D07 | Freeze features after local acceptance; prioritize independent calculations and feedback before JEPX | Proposed sequence |


## V0.3.2 decisions
- D032-01: Normal users select independent input data. Existing presets and historical DEFAULTS remain for regressions; `user_defaults()` disables CHP.
- D032-02: Cloud trial default denies live METPV and regional candidates absent explicit authorization flags. Developer tools local opt-in only; offline review marker denies live. Raw/intermediate exports separate opt-in.
- D032-03: One active METPV reference and bounded per-session export caches; no new network on calculation, navigation or downloads. 30 s per network request, 10 s between new live attempts; no artificial waiting.
- D032-04: Private GitHub repository plus private Streamlit viewer access are required for source confidentiality; minimal toolbar is presentation only. Never upload customer data to personal/cloud trial.
- D032-05: Native XLSX generated on request; raw demand leap-year matrix remains rejected. No silent measured calendar changes.
