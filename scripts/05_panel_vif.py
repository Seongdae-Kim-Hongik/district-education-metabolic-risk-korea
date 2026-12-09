"""Covariate panel (v2) and variance inflation factors. Relations between the outcome (counts, E) and covariates are not examined. No filling."""
import os,hashlib,pandas as pd,numpy as np
R=os.environ['COMMON_DIR']
P,S=f'{R}/covariates_v2.csv',f'{R}/covariates_v2_cell_status.csv'
for f,h in((P,'adec47ba64bace12'),(S,'40e2de1b5d6d4c4d')):
    assert not os.stat(f).st_flags&0x40000000;assert hashlib.sha256(open(f,'rb').read()).hexdigest()[:16]==h
FORCED=['urban_population_share','physicians_per_1000','sex_ratio','fiscal_autonomy','pop80_share']
HYP=['walking_rate','moderate_pa_rate','public_sport_fac_per100k','village_sport_fac_per100k','university_graduate_share','smoking_rate','high_risk_drinking','general_recipient_rate','screening_uptake']
SENS=['obesity_rate','university_level_share_incl_enrolled','university_graduate_share_each','university_graduate_share_fixed2015','total_recipient_rate_2013_2024','village_sport_relocated','monthly_drinking_rate','living_alone_elderly','clinics_per100k']
NC=['traffic_culture_index','hit_and_run_rate','fires_per_10000']
c=pd.read_csv(P,dtype={'sigungu_cd':str},encoding='utf-8-sig');c=c[c.year>=2019]
y=pd.read_csv('data/MSPRE_outcome_offset_E_229x6.csv',dtype={'sigungu_cd':str},encoding='utf-8-sig')
d=y.merge(c[['sigungu_cd','year','population','excluded']+FORCED+HYP+SENS+NC],on=['sigungu_cd','year'],how='outer',validate='one_to_one',indicator=True)
assert (d._merge=='both').all() and len(d)==1374 and d.sigungu_cd.nunique()==229 and d.groupby('year').size().eq(229).all();d=d.drop(columns='_merge')
print('행',len(d),'excluded 합',int(d.excluded.sum()),'| 주모형 후보 빈칸',d[FORCED+HYP].isna().sum().sum(),'| 그 밖의 빈칸',d[SENS+NC].isna().sum()[lambda s:s>0].to_dict())
print('traffic 빈칸',d[d.traffic_culture_index.isna()][['key','year']].groupby('key').year.apply(list).to_dict())
s=pd.read_csv(S,dtype={'sigungu_cd':str},encoding='utf-8-sig');s=s[(s.year>=2019)&s.variable.isin(FORCED+HYP+SENS+NC)]
f=s.groupby(['variable','flag']).size().reset_index(name='n');f.to_csv('checks/cell_status_counts.csv',index=False,encoding='utf-8-sig')
t=s[s.variable.isin(['university_graduate_share','obesity_rate'])];print(t.groupby(['variable','year']).flag.agg(lambda q:'/'.join(sorted(set(q)))).to_string())
v=s[(s.variable=='village_sport_fac_per100k')&s.flag.str.contains('보간')];print('마을체육시설 보간',v.groupby('year').size().to_dict())
def vif(X):
    Z=(X-X.mean())/X.std();return pd.Series(np.diag(np.linalg.inv(Z.corr().values)),X.columns)
A=FORCED+HYP;out=[]
def seq(cols,tag):
    cols=list(cols);drop=[]
    while True:
        q=vif(d[cols]);out.append(q.rename(f'{tag}_{len(drop)}'))
        if q.max()<=10:return cols,drop
        k=q.idxmax();drop.append((k,round(q.max(),3)));cols.remove(k)
keep,drop=seq(A,'후보14');print('제외',drop,'\n',out[-1].round(3).to_string())
wo=seq([k for k in A if k!='university_graduate_share'],'교육제외');print('교육 제외 시 제외',wo[1],'최대',out[-1].max().round(3))
ob=seq(A+['obesity_rate'],'비만포함');print('비만 포함 시 제외',ob[1]);print(out[-1].round(2).to_string())
for a in('university_level_share_incl_enrolled','university_graduate_share_each','university_graduate_share_fixed2015'):
    q=vif(d[[a if k=='university_graduate_share' else k for k in A]]);print('교육 대체',a,'최대',q.idxmax(),round(q.max(),3),'교육',round(q[a],3))
yv=pd.DataFrame({k:vif(g[A]) for k,g in d.groupby('year')});print('연도별 최대 VIF',yv.max().round(2).to_dict(),yv.idxmax().to_dict())
bw=vif(d.groupby('sigungu_cd')[A].mean());print('지역 평균 VIF 최대',bw.idxmax(),bw.max().round(2))
r=d[A].corr(method='pearson').loc['university_graduate_share'].drop('university_graduate_share');print('교육과의 상관',r.round(2).to_dict())
pd.concat(out,axis=1).to_csv('checks/VIF_stepwise.csv',encoding='utf-8-sig');yv.to_csv('checks/VIF_by_year.csv',encoding='utf-8-sig')
d.sort_values(['sigungu_cd','year']).to_csv('data/MSPRE_panel_v2_229x6.csv',index=False,encoding='utf-8-sig',float_format='%.17g')
