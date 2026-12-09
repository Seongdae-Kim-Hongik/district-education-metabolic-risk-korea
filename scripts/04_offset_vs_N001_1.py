"""Compare, for all districts, the N135 examinee count (metabolic risk factor table) with the N001_1 general screening examinee count (check of name and code assignment)."""
import os,pandas as pd
S=os.environ['SOURCE_DIR'];R=os.environ['COMMON_DIR'];f=f'{S}/DT_35007_N001_1.csv';assert not os.stat(f).st_flags&0x40000000
B=pd.read_csv('data/MSPRE_outcome_offset_E_229x6.csv',dtype={'sigungu_cd':str})
m=pd.read_csv(f'{R}/screening_code_crosswalk.csv',dtype=str);m=m[(m.src=='수검')].dropna(subset=['t'])[['C1','t']].drop_duplicates()
d=pd.read_csv(f,dtype=str);d=d[(d.C2_NM.str.strip()=='합계')&(d.ITM_NM=='수검인원')] if 'C2_NM' in d else d[d.ITM_NM=='수검인원']
d['year']=d.PRD_DE.astype(int);d['v']=pd.to_numeric(d.DT.str.replace(',',''),errors='coerce');d=d[d.year>=2019];print('C1×연도 중복',int(d.duplicated(['C1','year']).sum()))
g=d.merge(m,on='C1').groupby(['t','year']).v.sum().reset_index().rename(columns={'t':'sigungu_cd'});c=B.merge(g,on=['sigungu_cd','year'],how='left');c['r']=c.offset/c.v
print('비교',int(c.v.notna().sum()),'비 범위',c.r.min(),c.r.max());print(c.groupby('year').r.describe()[['min','50%','max']]);print(c[(c.r-1).abs()>.03][['key','year','offset','v','r']].to_string())
