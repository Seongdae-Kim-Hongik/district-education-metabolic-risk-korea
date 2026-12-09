"""Independent evidence for assigning Gangseo-gu and Yeonje-gu: compare examinees in N098 (opposite name definition) with N135 and N138 when grouped by name and when grouped by code."""
import os,pandas as pd
S=os.environ['SOURCE_DIR'];D={}
for t in('DT_35007_N135','DT_35007_N138','DT_35007_N098','DT_35007_N001_1'):
    f=f'{S}/{t}.csv';assert not os.stat(f).st_flags&0x40000000
    d=pd.read_csv(f,dtype=str);d=d[d.C1.isin(['15350AC400B112','15350AC400B113'])&d.PRD_DE.between('2019','2024')]
    if 'C2_NM' in d: d=d[d.C2_NM.str.strip()=='합계']
    if t!='DT_35007_N001_1': d=d[(d.C3_NM.str.strip().isin(['수검자수','계']))&(d.ITM_NM.str.contains('인원'))]
    else: d=d[d.ITM_NM=='수검인원']
    print(t);print(d.pivot_table(index=['C1','C1_NM'],columns='PRD_DE',values='DT',aggfunc=lambda s:'/'.join(s)).to_string())
