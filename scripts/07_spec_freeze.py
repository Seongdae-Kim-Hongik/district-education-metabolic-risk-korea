"""Build the fitting panel (z-scores, row flags, lags, logit offset) and the model list. Outcome-covariate relations are not computed. No model fitting."""
import os,json,hashlib,pandas as pd,numpy as np
POOL=os.path.join(os.environ['COMMON_DIR'],'covariates_v2.csv');ST=POOL.replace('.csv','_cell_status.csv')
F=['urban_population_share','physicians_per_1000','sex_ratio','fiscal_autonomy','pop80_share']
Y=['walking_rate','moderate_pa_rate','public_sport_fac_per100k','village_sport_fac_per100k','university_graduate_share','smoking_rate','high_risk_drinking','general_recipient_rate','screening_uptake']
X=['obesity_rate','university_level_share_incl_enrolled','university_graduate_share_each','university_graduate_share_fixed2015','total_recipient_rate_2013_2024','village_sport_relocated','monthly_drinking_rate','living_alone_elderly','clinics_per100k','traffic_culture_index','hit_and_run_rate','fires_per_10000']
d=pd.read_csv('data/MSPRE_panel_v2_229x6.csv',dtype={'sigungu_cd':str},encoding='utf-8-sig');o=pd.read_csv('data/MSPRE_companion_outcomes_E_229x6.csv',dtype={'sigungu_cd':str},encoding='utf-8-sig')
p=d[['sigungu_cd','key','year','offset','cases']].copy();p=p.merge(o.drop(columns='key'),on=['sigungu_cd','year'],validate='one_to_one');assert (p.cases==p.cases_pre).all() and len(p)==1374
p['E']=d.E_std_15_19.values;p['E_crude']=d.E_crude;p['E_sex']=d.E_sex;p['E_pop']=d.E_pop_raw
q=p.E/p.offset;assert ((q>0)&(q<1)).all();p['logit_pE']=np.log(q/(1-q))
sc={}
for v in F+Y+X:
    mu,sd=d[v].mean(),d[v].std(ddof=1);sc[v]=[float(mu),float(sd)];p['z_'+v]=(d[v]-mu)/sd
c=pd.read_csv(POOL,dtype={'sigungu_cd':str},encoding='utf-8-sig')[['sigungu_cd','year']+Y];c['year']+=1
l=p[['sigungu_cd','year']].merge(c,on=['sigungu_cd','year'],how='left',validate='one_to_one')
for v in Y:p['zlag1_'+v]=np.where(p.year>=2020,(l[v]-sc[v][0])/sc[v][1],np.nan);assert p.loc[p.year>=2020,'zlag1_'+v].notna().all()
for v in('walking_rate','moderate_pa_rate'):b=p.groupby('sigungu_cd')['z_'+v].transform('mean');p['b_'+v]=b;p['w_'+v]=p['z_'+v]-b
s=pd.read_csv(ST,dtype={'sigungu_cd':str},encoding='utf-8-sig');s=s[(s.variable=='village_sport_fac_per100k')&s.flag.str.contains('보간')];vi=set(zip(s.sigungu_cd,s.year))
rows={'r_all':p.year>0,'r_w1':p.year<=2021,'r_w2':p.year>=2022,'r_no2020_2021':~p.year.isin([2020,2021]),'r_traffic':p.z_traffic_culture_index.notna(),'r_noJeju':~p.sigungu_cd.str.startswith('39'),
 'r_noVillInterp':pd.Series([(a,b) not in vi for a,b in zip(p.sigungu_cd,p.year)]),'r_no5low2020':~(p.key.isin(['경기도|연천군','강원도|철원군','강원도|화천군','강원도|양구군','충청남도|계룡시'])&(p.year==2020))}
for y in range(2019,2025):rows[f'r_no{y}']=p.year!=y
for k,v in rows.items():p[k]=v.astype(int).values
nr={k:int(p[k].sum()) for k in rows};assert nr['r_all']==1374 and nr['r_traffic']==1359 and nr['r_noJeju']==1362 and nr['r_noVillInterp']==1329 and nr['r_no5low2020']==1369,nr
z=lambda a:['z_'+k for k in a];M=[]
def add(i,g,r,vars,y='cases',e='E',fam='nbinomial',st='main',rw='r_all',note='',cpo=0,waic=1):
    b=fam in('binomial','betabinomial');M.append(dict(id=i,batch='',group=g,role=r,family=fam,y=y,ecol='' if b else e,ntcol='offset' if b else '',offcol='logit_pE' if b else '',vars=';'.join(vars),struct=st,graph='593',rows=rw,cpo=cpo,need_waic=waic,timeout='',note=note,n_rows_expected=nr[rw]))
full=z(F+Y);add('M0','main','주모형',full,cpo=1,note='강제 5 + 가설 9(교육 포함)')
for v in Y:add(f'A1_{v}','alt','대안',z(F+[v]),note='강제 + 1개')
for v in Y:add(f'A2_{v}','alt','대안',z(F+[k for k in Y if k!=v]),note='주모형에서 1개 제외'+('; 교육 제외 민감도를 겸함' if v=='university_graduate_share' else ''))
B={'activity':Y[:4],'behaviour':['smoking_rate','high_risk_drinking'],'social':['university_graduate_share','general_recipient_rate','screening_uptake']}
for k,v in B.items():add(f'A3_{k}','alt','대안',z(F+v),note='강제 + 묶음')
for f in('poisson','binomial','betabinomial'):add('L_'+f,'lik','비교용 우도',full,fam=f,note='효과는 오즈비' if 'bin' in f and f!='nbinomial' else '비교 Poisson')
for k in('typeI','KH2','KH3','KH4','nospatial','icar','iid','pcA','pcB','pcC'):add('S_'+k,'structure','구조',full,st=k)
def sens(i,vars=full,**k):add('X_'+i,'sens','민감도',vars,**k)
rep=lambda a,b:['z_'+b if k=='z_'+a else k for k in full]
for k in('university_level_share_incl_enrolled','university_graduate_share_each','university_graduate_share_fixed2015'):sens('edu_'+k,rep('university_graduate_share',k),note='교육 정의·시점 변경')
sens('obesity_add',full+['z_obesity_rate'],note='구성요소 중복: 2019는 보간');sens('obesity_add_2020_2024',full+['z_obesity_rate'],rw='r_no2019',note='비만율 관측 연도만')
sens('total_recipient',rep('general_recipient_rate','total_recipient_rate_2013_2024'));sens('village_relocated',rep('village_sport_fac_per100k','village_sport_relocated'));sens('monthly_drinking',rep('high_risk_drinking','monthly_drinking_rate'))
sens('living_alone_for_pop80',rep('pop80_share','living_alone_elderly'),note='함께 넣으면 VIF 31.7이라 교체(적합 전 결정)');sens('clinics',full+['z_clinics_per100k'])
np80=[k for k in full if k!='z_pop80_share'];sens('no_pop80',np80,note='연도별·지역평균 VIF>10')
sens('wb_activity',[k for k in full if k not in('z_walking_rate','z_moderate_pa_rate')]+['b_walking_rate','w_walking_rate','b_moderate_pa_rate','w_moderate_pa_rate'],note='걷기·중강도 지역 간/내 분리')
for w in('w1','w2'):sens('window_'+w,rw='r_'+w,note='2019–2021' if w=='w1' else '2022–2024');sens(f'window_{w}_no_pop80',np80,rw='r_'+w)
for k in('no2020_2021','noJeju','noVillInterp','no5low2020'):sens(k,rw='r_'+k)
for y in range(2019,2025):sens(f'no{y}',rw=f'r_no{y}',note='시차 모형과 같은 행의 동시점 비교를 겸함' if y==2019 else '')
sens('lag1',z(F)+['zlag1_'+k for k in Y],rw='r_no2019',note='가설 9개만 1년 앞, 강제는 같은 해')
for e in('E_crude','E_sex','E_pop'):sens(e,e=e)
for k in('any_rf','mets','pre_nonmets','one','two'):add('O_'+k,'companion','민감도',full,y=f'cases_{k}',e=f'E_{k}',note='결과 해석용 보조 결과; 판정 개수에 넣지 않음')
for k in('traffic_culture_index','hit_and_run_rate','fires_per_10000'):add('N_'+k,'negctrl','음성대조',full+['z_'+k],rw='r_traffic' if k[0]=='t' else 'r_all',note='음성대조 노출')
m=pd.DataFrame(M);assert m.id.is_unique
sig=m[['family','y','ecol','vars','struct','rows']].copy();sig['vars']=sig.vars.map(lambda s:';'.join(sorted(s.split(';'))));assert not sig.duplicated().any(),m[sig.duplicated(keep=False)].id.tolist()
al=m[m.role.isin(['주모형','대안'])];den={v:int(al.vars.map(lambda s:'z_'+v in s.split(';')).sum()) for v in Y};assert set(den.values())=={11},den
vf=[]
for r in M:
    g=p[p[r['rows']]==1][r['vars'].split(';')];assert g.notna().all().all() and len(g)==r['n_rows_expected'],r['id']
    a=p.loc[p[r['rows']]==1];assert (a[r['y']]==a[r['y']].round()).all() and (r['ecol']=='' or (a[r['ecol']]>0).all())
    k=pd.Series(np.diag(np.linalg.inv(g.corr().values)),g.columns);vf.append((r['id'],k.idxmax(),k.max()))
vf=pd.DataFrame(vf,columns=['id','max_var','max_vif']);vf.to_csv('checks/max_VIF_by_model.csv',index=False,encoding='utf-8-sig')
p.to_csv('spec/fitting_panel.csv',index=False,encoding='utf-8-sig',float_format='%.17g');m.to_csv('spec/model_list.csv',index=False,encoding='utf-8-sig')
json.dump({'forced':F,'hypotheses':Y,'scale_mean_sd':sc,'rows':nr,'denominator':den,'rule':'credible: 반올림하지 않은 95% CrI가 0을 포함하지 않음; robust: 주모형 credible이고 주모형과 같은 방향으로 credible인 개수 c가 5*c>=4*11(9개 이상)','window':['2019-2021','2022-2024']},open('spec/judgement_settings.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('모형',len(m),m.groupby('role').size().to_dict(),'분모',set(den.values()),nr);print('VIF>10',vf[vf.max_vif>10].round(2).values.tolist())
