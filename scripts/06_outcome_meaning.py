"""Meaning of the outcome definition: only national tables and relations among district outcome cells are examined (no covariates, no model results). Also builds E for the companion outcomes."""
import os,pandas as pd,numpy as np
S=os.environ['SOURCE_DIR'];R=os.environ['COMMON_DIR'];P0=f'{R}/population_sex_age_229.csv'
fs=[f'{S}/DT_35007_N136_national_long.csv',f'{S}/DT_35007_N139_national_long.csv',f'{S}/DT_35007_N135.csv',P0]
for f in fs: assert not os.stat(f).st_flags&0x40000000,('dataless',f)
B=pd.read_csv('data/MSPRE_panel_v2_229x6.csv',dtype={'sigungu_cd':str},encoding='utf-8-sig').set_index(['sigungu_cd','year']).sort_index()
# Sex-specific source table (same assignment as script 01; crosswalk that passed the name check)
d=pd.read_csv(fs[2],dtype=str);d['year']=d.PRD_DE.astype(int);d=d[(d.year>=2019)&(d.ITM_ID=='E01')].copy();d['v']=pd.to_numeric(d.DT.str.replace(',',''))
m=pd.read_csv(f'{R}/screening_code_crosswalk.csv',dtype=str).dropna(subset=['t'])[['C1','t']].drop_duplicates()
m.loc[m.C1=='15350AC400B112','t']='21130';m.loc[m.C1=='15350AC400B113','t']='21120'
g=d.merge(m,on='C1').groupby(['C2','t','year','C3']).v.sum().unstack();g.index.names=['C2','sigungu_cd','year']
assert (g.loc['B001'].C002.reindex(B.index)==B.cases).all() and (g.loc['B001'].C000.reindex(B.index)==B.offset).all()
n=pd.read_csv(fs[0],encoding='utf-8-sig');n=n[(n.item=='인원')&(n.year>=2019)];N=n.pivot_table(index=['year','sex','age'],columns='grp_code',values='value',aggfunc='sum').fillna(0)
print('N136 구분코드',n[['grp_code','grp']].drop_duplicates().values.tolist())
name=dict(n[['grp','grp_code']].drop_duplicates().values);code={k.strip():v for k,v in name.items()}
ages=['19세 이하']+[f'{a} ~ {a+4}세' for a in range(20,85,5)]+['85세 이상'];pb=['15-19']+[f'{a}-{a+4}' for a in range(20,85,5)]+['85+']
P=pd.read_csv(P0,dtype={'t':str},encoding='utf-8-sig')
G=lambda s,c:g.loc[s][c]
def nat(y,s,k): return N.loc[(y,s)].reindex(ages)[code[k]].values.astype(float)
def E(num,den):
    """num = N136 group name; den: denominator = all examinees ('all') or examinees minus metabolic syndrome ('nonmets')"""
    o=[]
    for sx,s in(('남자','B002'),('여자','B003')):
        for y in range(2019,2025):
            A=P[(P.sex==sx)&(P.year==y)].set_index('t')[pb];e=nat(y,sx,'수검자수')-(nat(y,sx,'대사증후군(3~5개)') if den=='nonmets' else 0)
            c=nat(y,sx,num);off=(G(s,'C000')-(G(s,'C003') if den=='nonmets' else 0)).xs(y,level='year').reindex(A.index).values
            raw=A.values*(e/A.sum().values);ee=(raw*(off/raw.sum(1))[:,None]*(c/e)).sum(1);o.append(pd.DataFrame({'sigungu_cd':A.index,'year':y,'E':ee}))
    return pd.concat(o).groupby(['sigungu_cd','year']).E.sum().reindex(B.index)
key={'pre':('C002','주의군(1~2개)','all'),'any_rf':('C001','합계','all'),'mets':('C003','대사증후군(3~5개)','all'),'one':('C00201',next(k for k in code if k.endswith('1개')),'all'),'two':('C00202',next(k for k in code if k.endswith('2개') and '~' not in k),'all'),'pre_nonmets':('C002','주의군(1~2개)','nonmets')}
O=B[['key']].copy()
for k,(cc,nm,den) in key.items():
    obs=G('B001',cc).reindex(B.index);e=E(nm,den);e=e*obs.groupby('year').transform('sum')/e.groupby('year').transform('sum')
    O[f'cases_{k}']=obs;O[f'E_{k}']=e;O[f'offset_{k}']=B.offset-(O['cases_mets'] if den=='nonmets' else 0)
assert np.allclose(O.E_pre,B.E_std_15_19,rtol=1e-12,atol=0);assert (O.cases_one+O.cases_two==O.cases_pre).all() and (O.cases_pre+O.cases_mets==O.cases_any_rf).all()
R=pd.DataFrame({k:O[f'cases_{k}']/O[f'E_{k}'] for k in key});none=(B.offset-O.cases_any_rf)/(B.offset-O.E_any_rf);R['none']=none
print('연도별 비(관측/기대)의 Spearman 상관: pre 대 …');print(pd.DataFrame({y:z.corr('spearman').loc['pre'] for y,z in R.groupby('year')}).round(3).to_string())
a=R.groupby('sigungu_cd').mean();print('지역 6년 평균의 Spearman\n',a.corr('spearman').round(3).to_string());print('pre 비 범위',R.pre.min().round(3),R.pre.max().round(3))
print('지역 평균 pre<1 중 mets>1인 곳',int(((a.pre<1)&(a.mets>1)).sum()),'/ pre<1',int((a.pre<1).sum()),'| 지역 평균 pre>1 중 mets<1인 곳',int(((a.pre>1)&(a.mets<1)).sum()),'/ pre>1',int((a.pre>1).sum()))
O.reset_index().to_csv('data/MSPRE_companion_outcomes_E_229x6.csv',index=False,encoding='utf-8-sig',float_format='%.17g')
b=pd.read_csv(fs[1],encoding='utf-8-sig');b=b[(b.item=='인원')&(b.age!='계')];b['grp']=b.grp.str.strip()
w=b.pivot_table(index=['year','sex','age'],columns='grp',values='value',aggfunc='sum');w['tg%']=w['고중성지방혈증']/w['수검자수']*100
print('고중성지방 % (전국, 여 30–34·40–44, 남 30–34·40–44)');print(w['tg%'].unstack([1,2])[[(s,k) for s in('여자','남자') for k in('30 ~ 34세','40 ~ 44세')]].round(1).to_string())
