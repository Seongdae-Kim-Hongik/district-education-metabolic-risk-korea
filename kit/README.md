# Fitting kit

Runs every model in a fixed model list with R-INLA, one model per R process, and checks and summarises the results. The kit never fills, standardises, lags or offsets data: the panel must already contain every column the models use. `P` below means `python3 -I <kit folder>/`, and `ROOT` is the project folder.

1. Put `config.json`, the panel, the model list, `area_map_229.csv` and `graph_593.graph` in `ROOT` (paths in `config.json` are relative to `ROOT`), place a copy of `graph_593.graph` in the kit folder as well (it is part of the kit hash list), and create an empty `목록/` folder.
2. `P kit_prepare.py ROOT` freezes the model list, the input signature of every model and the denominators, and writes the pre-fit hash list `00_SHA256_적합전.txt`. Two models with identical specifications stop the run.
3. After the inputs have been checked, write `first <SHA-256 of the pre-fit hash list>` to `목록/허용.txt` and run `P kit_drive.py ROOT first` (main model only).
4. `P kit_check.py ROOT shape` shows the row count and hyperparameter names of the first fit; `P kit_check.py ROOT freeze <n hyperparameters>` freezes the output shape.
5. Write `all <pre-fit list SHA-256> <SHA-256 of 목록/출력구조_고정.json>` to `목록/허용.txt` and run `P kit_drive.py ROOT all`.
6. `P kit_check.py ROOT complete`, then write `summary <SHA-256 of 기록/완료.json>` and run `P kit_summary.py ROOT` (output in `요약/`).

**config.json** keys: `project, mock (false), panel, models, area_map, graphs {name: path}, n_area, year_start, n_time, base_rows (0/1 column), base_n_rows, main_id, hyp_vars, control_vars, group_denominators {group: number of models}, criteria {credible_same_min: [a, b], same_direction_min: [a, b]}`; `extra_files` are hashed together with the inputs.

**Panel:** every district x year cell exactly once; required columns `sigungu_cd, area, year`. Rows to exclude are flagged with 0/1 columns. Missing values in used rows stop the run.

**Model list** (fixed column order): `id,batch,group,role,family,y,ecol,ntcol,offcol,vars,struct,graph,rows,cpo,need_waic,timeout,note`
- `role` (Korean identifiers): 주모형 main model (first row, exactly one), 대안 alternative, 민감도 sensitivity, 구조 structure, 음성대조 negative control, 비교용 우도 comparison likelihood. Only comparison likelihoods may fail without stopping the run; they must use the same rows, variables and outcome as the main model and are not counted in any denominator.
- `family`: poisson, nbinomial, binomial, betabinomial. Binomial types use `ntcol` and `offcol` (qlogis(E/Ntrials), prepared beforehand); the others use `ecol`.
- `struct`: main (BYM2 + RW1 + year iid), typeI, icar, iid, nospatial, pcA, pcB, pcC, rw2, ar1, sidoyear (needs an integer `sido_year` column), KH2, KH3, KH4 (base rows only).
- `vars` are separated by `;`; the main model lists hyp_vars then control_vars. `timeout` is in seconds (0 = none).

Resource rule: before each model, total R processes including the new one must be fewer than 7 and the 1-minute load below 14, with at least 12 GB free disk; otherwise the runner waits up to 6 hours (disk shortage stops at once). The runner uses macOS `caffeinate` and `ps`.

Exit codes: 0 normal, 90 already run, 91 input/thread/mode record problem, 92 model failure, 93 settings, 94 existing results, 95 hash, 96 R count/load/disk, 97 check failed, 98 not authorised, 99 abnormal R exit. Messages printed by the kit are in Korean.
