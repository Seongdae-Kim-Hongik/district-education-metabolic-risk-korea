# Code for: Fewer components or more syndrome? District education and the intermediate metabolic risk category among screened Korean adults

Archived version: https://doi.org/10.5281/zenodo.25001244 (all versions: https://doi.org/10.5281/zenodo.24999661)

This repository contains the code, model settings and model list for a district-level analysis of the share of national health screening examinees with one or two metabolic risk factors in the Republic of Korea, 2019-2024. It contains no source data, analysis panels, model results, figures or manuscript text.

## Study overview
The outcome is the number of examinees with one or two of the five metabolic syndrome components among all examinees in each of 229 districts and six years, compared with an expected count standardised for sex and age. Bayesian spatiotemporal negative binomial models (R-INLA) relate the outcome to physical activity, sport facilities, education, smoking, drinking, poverty and screening uptake, with five forced controls, a fixed set of alternative, sensitivity, structure and negative-control models, and a judgement rule written before fitting (`docs/specification.md`).

## Contents
| Path | Purpose |
|---|---|
| `scripts/01_outcome_E.py` | Rebuilds counts, denominators and expected counts (E) from the source tables by district code; compares with an independently built reference outcome file |
| `scripts/02_busan_swap.py`, `03_names.py`, `04_offset_vs_N001_1.py` | Checks of district assignment (two Busan district codes are swapped between source tables) and of the denominator against general screening examinees |
| `scripts/05_panel_vif.py` | Merges the outcome with the covariates and computes variance inflation factors |
| `scripts/06_outcome_meaning.py` | Builds companion outcomes (one or more, three to five, exactly one, exactly two risk factors) and their E |
| `scripts/07_spec_freeze.py` | Builds the fitting panel (z-scores, row flags, lags, logit offset) and the model list |
| `scripts/10_port_to_kit.py` | Ports the frozen panel and model list to the kit format and writes `config.json` |
| `scripts/11_judge.py`, `12_test_judge.py` | Final robustness judgement (9 of 11 rule) and its boundary tests |
| `scripts/20_numbers_figures.py` | Collects numbers for the text and draws the figures |
| `kit/` | Fitting kit: freezes inputs, fits each model with R-INLA, checks and summarises (see `kit/README.md`) |
| `config/config.json`, `config/models.csv` | Kit settings and the list of 73 model specifications (formulas only, no data) |
| `docs/specification.md` | English summary of the analysis specification fixed before fitting |

## Requirements
- Python 3.9 or later (the code uses the dict union operator) with pandas, NumPy, GeoPandas and Matplotlib.
- R 4.6.0 (recorded in the saved model objects) with INLA, Matrix, jsonlite and digest. The INLA version was not recorded in the run logs; a different INLA version may shift WAIC, DIC and posterior summaries slightly. Models were fitted with one thread each (`num.threads = "1:1"`).
- The scripts check `os.stat().st_flags` for cloud placeholder files, which is available on macOS/BSD; the kit runner calls macOS `caffeinate`.

## How to run
Set the environment variables, then run every script from `WORK_DIR` (create the subfolders `data/`, `checks/` and `spec/` there first).
```
export SOURCE_DIR=/path/to/kosis_tables      # KOSIS screening tables
export COMMON_DIR=/path/to/district_files    # code map, population, covariates
export WORK_DIR=/path/to/project             # working folder (scripts write data/, checks/, spec/)
export MODEL_KIT_DIR=/path/to/kit            # this kit/ folder plus area_map_229.csv and graph_593.graph
export BOUNDARY_SHP=/path/to/districts.shp   # for the maps only
export OUT_DIR=/path/to/manuscript           # for numbers and figures (needs tables/ and figures/)
```
1. `python3 scripts/01_outcome_E.py`, then the checks `02`-`04`.
2. `python3 scripts/05_panel_vif.py`, `06_outcome_meaning.py`, `07_spec_freeze.py`.
3. `python3 scripts/10_port_to_kit.py` (writes `panel.csv`, `models.csv` and `config.json` to `WORK_DIR`).
4. Fit with the kit (`kit/README.md`): `kit_prepare.py`, `kit_drive.py ... first`, `kit_check.py ... shape|freeze`, `kit_drive.py ... all`, `kit_check.py ... complete`, `kit_summary.py`.
5. `python3 -I scripts/11_judge.py $WORK_DIR`, then `scripts/20_numbers_figures.py`.

Several scripts assert SHA-256 hashes of the frozen inputs; these assertions fail on any other copy of the inputs and can be removed to run the code on rebuilt files.

## Input files and columns
| File | Columns |
|---|---|
| `SOURCE_DIR/DT_35007_N135.csv` (district x sex x number of metabolic risk factors), `DT_35007_N138.csv` (district x sex x risk factor), `DT_35007_N098.csv` (general screening judgement), `DT_35007_N001_1.csv` (eligible people and examinees) | KOSIS download format: `C1` region code, `C1_NM` region name, `C2` sex code (B001 total, B002 men, B003 women), `C3` category code (C000 examinees, C001 any risk factor, C002 one or two, C00201 one, C00202 two, C003 three to five), `ITM_ID`/`ITM_NM` item, `PRD_DE` year, `DT` value |
| `SOURCE_DIR/DT_35007_N136_national_long.csv`, `DT_35007_N139_national_long.csv` (national tables by sex and age, reshaped to long form) | `year, age_code, age, sex, grp_code, grp, item, value` |
| `COMMON_DIR/population_sex_age_229.csv` | `t` district code, `year`, `sex`, resident population in 18 five-year age groups `0-4` ... `85+` |
| `COMMON_DIR/screening_code_crosswalk.csv` | `C1` source region code, `n` name, `t` 229-district code, `role` (district or sub-city district), `src` source table |
| `COMMON_DIR/district_codes_229.csv` | `sigungu_cd`, `key` (province and district name), `fbd_region` |
| `COMMON_DIR/MSPRE_reference_outcome.csv` | independently built reference outcome file (`year, key, cases, offset, E_*`), used only for comparison |
| `COMMON_DIR/covariates.csv` | `sigungu_cd, key, year, population, excluded` and the covariates named in `scripts/07_spec_freeze.py` |
| `COMMON_DIR/covariates_cell_status.csv` | `sigungu_cd, year, variable, flag` (observed, interpolated, carried forward) |
| `MODEL_KIT_DIR/area_map_229.csv` | `sigungu_cd, area` (1-229, graph order), `key, map_region` |
| `MODEL_KIT_DIR/graph_593.graph` | INLA graph file of district adjacency |

## Data sources and access
- Outcome and denominator: National Health Insurance Service health screening statistics published on KOSIS (Korean Statistical Information Service, kosis.kr), tables DT_35007_N135 and DT_35007_N138, with the national companion tables DT_35007_N136 and DT_35007_N139 and the screening tables DT_35007_N098 and DT_35007_N001_1. Resident population by sex and age: Statistics Korea resident registration population.
- Covariates: Korea Community Health Survey (walking, moderate-to-vigorous physical activity, current smoking, high-risk drinking, obesity, monthly drinking; KOSIS DT_H_EX_WALK, DT_H_EX_PHY, DT_H_SM, DT_117075_H_DR_HIGH_WH), public and village sport facility records, Population and Housing Census 2015 and 2020 (university graduate share), national basic livelihood security recipient statistics, NHIS general screening uptake (DT_35007_N001_1), physicians (KOSIS DT_1YL20981), sex ratio (DT_1YL20701), fiscal autonomy (DT_1YL20891), resident population aged 80+, urban population share, and official statistics on older adults living alone, clinics, traffic culture index, hit-and-run collisions and fires (negative controls).
- All sources are public aggregate statistics; they can be downloaded from KOSIS and the publishing agencies under their own terms of use. They are not redistributed here.
- District adjacency: the 229-district adjacency graph was built from the official administrative boundaries. It is not distributed, but it can be rebuilt by reading the boundary file (for example with GeoPandas or `spdep::poly2nb`), joining it to the 229 district codes in `area_map_229.csv` order, giving any district without a shared land border at least one neighbour so that no node is isolated, and writing the INLA graph format (number of areas, then for each area its index, number of neighbours and neighbour indices). The graph used has 593 neighbour pairs and two connected components; the kit builds the Knorr-Held constraints per component.

## Notes
- Korean text is kept where it names source columns, categories, districts, data flags, model roles, kit folders and run messages; changing these identifiers would stop the code from matching the data and the kit.
- Internal paths were replaced by environment variables. Code comments are in English. The analysis logic was not changed.

## Licence
MIT (code only). The source statistics are published by Statistics Korea, the National Health Insurance Service and other agencies under their own terms of use.

## Citation
Please cite this repository using `CITATION.cff` or the Zenodo record of this release.
