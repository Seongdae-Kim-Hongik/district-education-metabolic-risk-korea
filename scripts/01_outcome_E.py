"""MSPRE outcome: rebuild counts, denominators and expected counts (E) from the official tables (N135: district by sex; N136: national by sex and 15 age groups) by code only, and compare cell by cell with an independently built reference outcome file. No model fitting."""
import os,pandas as pd,numpy as np
W=os.environ.get('WORK_DIR','.');S=os.environ['SOURCE_DIR'];R=os.environ['COMMON_DIR']
fs={'N135':f'{S}/DT_35007_N135.csv','N136':f'{S}/DT_35007_N136_national_long.csv','pop':f'{R}/population_sex_age_229.csv','map':f'{R}/screening_code_crosswalk.csv','k229':f'{R}/district_codes_229.csv','old':f'{R}/MSPRE_reference_outcome.csv'}
for k,f in fs.items(): assert not os.stat(f).st_flags&0x40000000,('dataless',f)
Y=range(2019,2025);num=lambda s:pd.to_numeric(s.str.replace(',',''),errors='coerce')
d=pd.read_csv(fs['N135'],dtype=str);d['year']=d.PRD_DE.astype(int);d=d[d.year.isin(Y)&(d.ITM_ID=='E01')].copy();d['v']=num(d.DT)
assert d.v.notna().all() and not d.duplicated(['C1','C2','C3','year']).any()
print('N135 비숫자·중복 0, 행',len(d),'| 0값',int((d.v==0).sum()))
w=d.pivot_table(index=['C1','C1_NM','year','C2'],columns='C3',values='v').reset_index()
print('내부식 1개+2개=주의군 불일치',int((w.C00201+w.C00202!=w.C002).sum()),'| 3+4+5개=대사증후군',int((w.C00301+w.C00302+w.C00303!=w.C003).sum()),'| 주의군+대사=합계',int((w.C002+w.C003!=w.C001).sum()))
m=pd.read_csv(fs['map'],dtype=str).dropna(subset=['t'])[['C1','t','role']].drop_duplicates();assert not m.duplicated('C1').any()
# Province rows (12-character codes): only Sejong is used as a district
# The code crosswalk was built from other tables (N001, N103 etc.). Where the (code, name) pair in N135 differs, the code-name definition of N135 itself is used.
mm=pd.read_csv(fs['map'],dtype=str)[['C1','n']].drop_duplicates();nm=w[['C1','C1_NM']].drop_duplicates();nm['C1_NM']=nm.C1_NM.str.replace(' ','')
chg=nm.merge(mm,on='C1');chg=chg[chg.n!=chg.C1_NM];print('대응표와 N135의 이름이 다른 코드',chg.values.tolist())
assert set(map(tuple,chg[['C1','C1_NM']].values))=={('15350AC400B112','연제구'),('15350AC400B113','강서구'),('15350AC400D103','미추홀구'),('15350AC400H141','여주시')}  # the last two are renamings of the same district
m.loc[m.C1=='15350AC400B112','t']='21130';m.loc[m.C1=='15350AC400B113','t']='21120'
x=w.merge(m,on='C1',how='left');no=x[x.t.isna()][['C1','C1_NM']].drop_duplicates();print('연결 안 된 행(시도·전국이어야 함)',no.C1_NM.tolist());assert (no.C1.str.len()==12).all()
x=x[x.t.notna()]
r=x[x.C2=='B001'].groupby(['t','year']).role.agg(set);both=[i for i,s in r.items() if '일반구' in s and len(s)>1];print('시 행+일반구 행 겹친 칸',len(both))
x=x[~(pd.MultiIndex.from_frame(x[['t','year']]).isin(both)&(x.role=='일반구'))]
V=['C000','C001','C002','C00201','C00202','C003']
g=x.groupby(['t','year','C2'])[V].sum().reset_index();T=g[g.C2=='B001'].set_index(['t','year'])[V]
M=g[g.C2=='B002'].set_index(['t','year'])[V];F=g[g.C2=='B003'].set_index(['t','year'])[V]
print('행',len(T),'지역',T.index.get_level_values(0).nunique(),'연도별',T.groupby('year').size().to_dict(),'| 남+여=합계 불일치 칸',int(((M+F)!=T).any(axis=1).sum()))
nat=w[(w.C1_NM=='계')].pivot_table(index=['year','C2'],values=V);print('시군구합−전국(분모,합계,주의군,대사)\n',(g.groupby(['year','C2'])[V].sum()-nat)[['C000','C002','C003']].abs().max().to_dict())
K=pd.read_csv(fs['k229'],dtype=str);assert set(K.sigungu_cd)==set(T.index.get_level_values(0))
# E
n=pd.read_csv(fs['N136'],encoding='utf-8-sig');n=n[(n.item=='인원')&n.year.isin(Y)&n.sex.isin(['남자','여자'])]
chk=n.pivot_table(index=['year','sex','age'],columns='grp',values='value',aggfunc='sum');c0=chk.drop('계',level='age').groupby(['year','sex']).sum()-chk.xs('계',level='age')
print('N136 연령합−계 최대차',c0[['수검자수','주의군(1~2개)']].abs().max().to_dict())
nn=nat.reset_index();nn['sex']=nn.C2.map({'B002':'남자','B003':'여자'});nn=nn.dropna(subset=['sex']).set_index(['year','sex']);q=chk.xs('계',level='age')
print('N136 계−N135 전국 최대차',float((q['수검자수']-nn.C000).abs().max()),float((q['주의군(1~2개)']-nn.C002).abs().max()))
ages=['19세 이하']+[f'{a} ~ {a+4}세' for a in range(20,85,5)]+['85세 이상'];assert len(ages)==15
pb=['15-19']+[f'{a}-{a+4}' for a in range(20,85,5)]+['85+']
P=pd.read_csv(fs['pop'],dtype={'t':str},encoding='utf-8-sig');P=P[P.year.isin(Y)];assert len(P)==229*6*2 and P[pb].notna().all().all()
def build(lo):
    Q=P.copy()
    if lo=='0-19': Q['15-19']=Q[['0-4','5-9','10-14','15-19']].sum(axis=1)
    E=0;Ep=0
    for s,G in(('남자',M),('여자',F)):
        for y in Y:
            A=Q[(Q.sex==s)&(Q.year==y)].set_index('t')[pb];ex=chk.loc[(y,s)].reindex(ages)
            e=ex['수검자수'].values;c=ex['주의군(1~2개)'].fillna(0).values
            up=e/A.sum().values;raw=A.values*up;off=G.xs(y,level='year').C000.reindex(A.index).values
            yield s,y,A.index,(raw*(off/raw.sum(1))[:,None]*(c/e)).sum(1),(A.values*(c/A.sum().values)).sum(1),off*c.sum()/e.sum()
def agg(lo):
    o=pd.concat([pd.DataFrame({'t':i,'year':y,'E':a,'Epop':b,'Esex':cc}) for s,y,i,a,b,cc in build(lo)]);return o.groupby(['t','year'])[['E','Epop','Esex']].sum()
B=T.rename(columns={'C000':'offset','C002':'cases','C003':'mets','C00201':'one','C00202':'two','C001':'any_rf'})
for lo in('15-19','0-19'):
    z=agg(lo);k=lo.replace('-','_')
    B['E_raw_'+k]=z.E;B['E_std_'+k]=z.E*(B.groupby('year').cases.transform('sum')/z.E.groupby('year').transform('sum'));
    if lo=='15-19':B['E_pop_raw']=z.Epop;B['E_sex']=z.Esex
B['E_crude']=B.offset*B.groupby('year').cases.transform('sum')/B.groupby('year').offset.transform('sum')
B['cases_m']=M.C002;B['cases_f']=F.C002;B['offset_m']=M.C000;B['offset_f']=F.C000
B=B.reset_index().rename(columns={'t':'sigungu_cd'}).merge(K[['sigungu_cd','key']],on='sigungu_cd');print('합 O/E 연도별',B.groupby('year')[['cases','E_raw_15_19','E_std_15_19','E_sex','E_crude']].sum().round(1).to_string())
o=pd.read_csv(fs['old']);c=B.merge(o,on=['year','key'],how='outer',suffixes=('','_old'),indicator=True);print('기존과 결합',c._merge.value_counts().to_dict())
print('건수 다른 칸',int((c.cases!=c.cases_old).sum()),'분모 다른 칸',int((c.offset!=c.offset_old).sum()))
for a,b in(('E_raw_15_19','E_raw'),('E_std_15_19','E_std'),('E_std_0_19','E_std'),('E_pop_raw','E_pop'),('E_sex','E_sex_old'),('E_crude','E_crude_old')):
    rr=(c[a]/c[b]-1).abs();print(f'{a} 대 기존 {b}: 최대 상대차 {rr.max():.3e}, 1e-9 초과 {int((rr>1e-9).sum())}칸',c[rr>1e-6].key.value_counts().head(5).to_dict())
for k in('창원시','청주시','세종시','제주시','서귀포시','부천시','군위군'):
    print(k,B[B.key.str.contains(k)][['year','cases','offset']].values.astype(int).tolist())
G=B.copy();G['p']=G.cases/G.offset;G['dp']=G.sort_values('year').groupby('sigungu_cd').p.diff().abs();G['ro']=G.offset/G.groupby('sigungu_cd').offset.transform('median')
print('비율 연변화 최대(점)',round(G.dp.max()*100,2),'| 분모/자기중앙값 범위',G.ro.min().round(3),G.ro.max().round(3),'| 건수 최소',G.cases.min())
B.to_csv(f'{W}/data/MSPRE_outcome_offset_E_229x6.csv',index=False,encoding='utf-8-sig',float_format='%.17g')
# Meaning of the outcome (national tables only; district outcomes and covariates are not used)
z=chk.xs(2024,level='year');z=z.assign(pre=z['주의군(1~2개)']/z['수검자수'],met=z['대사증후군(3~5개)']/z['수검자수']);z['none']=1-z.pre-z.met
(z[['수검자수','pre','met','none']].reset_index()).to_csv(f'{W}/checks/national_2024_sex_age_composition.csv',index=False,encoding='utf-8-sig')
print(z[['none','pre','met']].mul(100).round(1).unstack(0).reindex(ages+['계']).to_string())
