"""Check the cause of the 12-cell mismatch for Gangseo-gu and Yeonje-gu, Busan (source codes and names, 229-district code list, population, other screening tables)."""
import os,pandas as pd
R=os.environ['COMMON_DIR'];S=os.environ['SOURCE_DIR']
m=pd.read_csv(f'{R}/screening_code_crosswalk.csv',dtype=str);print(m[m.t.isin(['21120','21130'])].to_string())
K=pd.read_csv(f'{R}/district_codes_229.csv',dtype=str);print(K[K.sigungu_cd.str.startswith('21')].to_string())
B=pd.read_csv('data/MSPRE_outcome_offset_E_229x6.csv',dtype={'sigungu_cd':str});o=pd.read_csv(f'{R}/MSPRE_earlier_outcome.csv')
pool=pd.read_csv(f'{R}/covariates_v2.csv',dtype={'sigungu_cd':str});pool=pool.rename(columns={pool.columns[0]:'sigungu_cd'})
c=B.merge(o[['year','key','cases','offset']],on=['year','key'],suffixes=('','_old')).merge(pool[['sigungu_cd','year','population']],on=['sigungu_cd','year'])
print(c[c.key.isin(['부산시|강서구','부산시|연제구'])][['sigungu_cd','key','year','cases','cases_old','offset','offset_old','population']].to_string())
for t in('DT_35007_N135','DT_35007_N138','DT_35007_N098','DT_35007_N001_1'):
    f=f'{S}/{t}.csv'
    if os.stat(f).st_flags&0x40000000: print(t,'dataless: 열지 않음');continue
    d=pd.read_csv(f,dtype=str);x=d[d.C1.str.startswith('15350AC400B1')&d.C1_NM.isin(['강서구','연제구'])];print(t,x.groupby(['C1','C1_NM']).PRD_DE.agg(['min','max']).to_dict('index'))
d=pd.read_csv(f'{S}/DT_35007_N135.csv',dtype=str)
x=d[d.C1.str.startswith('15350AC400B1')&(d.PRD_DE=='2024')&(d.C2=='B001')&(d.C3=='C000')&(d.ITM_ID=='E01')];print(x[['C1','C1_NM','DT']].to_string())
# Name check for all districts: where the source-table name differs from the 229-district code list
n=m[(m.role=='시군구')][['C1','n','t']].drop_duplicates().merge(K,left_on='t',right_on='sigungu_cd');n['sg']=n.key.str.split('|').str[1];print('이름이 다른 연결',n[n.n!=n.sg][['C1','n','key']].values.tolist())
print('수검자/인구 범위 밖(0.2–0.5)',c[(c.offset/c.population<.2)|(c.offset/c.population>.5)][['key','year']].values.tolist()[:10])
