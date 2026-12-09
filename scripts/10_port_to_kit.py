"""Port the 73 frozen models to the fitting-kit format. Formulas, variables, rows and E are not changed. No model fitting; no outcome-covariate relations are computed."""
import csv,json,os,hashlib,shutil,pandas as pd,numpy as np
W=os.path.abspath(os.environ.get('WORK_DIR','.'));KIT=os.environ['MODEL_KIT_DIR'];sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
for f,h in(('spec/specification.md','0248f97a6970c507'),('spec/model_list.csv','b1ef87ca2370f988'),('spec/fitting_panel.csv','167cf174c7f95a53'),('spec/judgement_settings.json','2eb7a28a11b05bcd')):assert sha(f'{W}/{f}')[:16]==h,f
assert sha(f'{KIT}/kit_SHA256.txt')=='8370521f3db00fb3dd5bdc1deee8f534a2ec343c71204480b95a6fee3ad3169e'
S=json.load(open(f'{W}/spec/judgement_settings.json'));m=pd.read_csv(f'{W}/spec/model_list.csv',encoding='utf-8-sig',keep_default_na=False,dtype=str);p=pd.read_csv(f'{W}/spec/fitting_panel.csv',encoding='utf-8-sig',dtype={'sigungu_cd':str},float_precision='round_trip')
for x in('panel.csv','models.csv','config.json','목록'):assert not os.path.exists(f'{W}/{x}'),x
assert len(m)==73 and m.id.is_unique and (m.id=='X_no2020').sum()==1 and m.set_index('id').rows['X_no2020']=='r_no2020' and p.loc[p.r_no2020==1,'year'].nunique()==5
for f in('area_map_229.csv','graph_593.graph'):shutil.copyfile(f'{KIT}/{f}',f'{W}/{f}');assert sha(f'{W}/{f}')==sha(f'{KIT}/{f}')
a=pd.read_csv(f'{W}/area_map_229.csv',dtype={'sigungu_cd':str},encoding='utf-8-sig')
q=p.merge(a.rename(columns={'key':'key_map'})[['sigungu_cd','area','key_map']],on='sigungu_cd',how='left',validate='many_to_one');assert q.area.notna().all() and (q.key==q.key_map).all(),'이름·코드 불일치'
q['area']=q.area.astype(int);q=q.drop(columns='key_map').rename(columns={'offset':'n_exam','E':'E_main'})
g={}
t=[int(v) for v in open(f'{W}/graph_593.graph').read().split()];i=1
for _ in range(t[0]):g[t[i]]=t[i+2:i+2+t[i+1]];i+=2+t[i+1]
nm=a.set_index('area').key.to_dict();ar=a.set_index('key').area.to_dict()
for k,c in(('부산시|강서구','21120'),('부산시|연제구','21130')):
    r=q[q.key==k].sort_values('year');assert set(r.sigungu_cd)=={c};print(k,c,'area',ar[k],'이웃',[nm[j] for j in g[ar[k]]],'건수/분모',r[['cases','n_exam']].values.astype(int).tolist()[:2])
# Check again against the names in the source table (N135)
f=os.path.join(os.environ['SOURCE_DIR'],'DT_35007_N135.csv');assert not os.stat(f).st_flags&0x40000000
d=pd.read_csv(f,dtype=str);d=d[d.C1.str.startswith('15350AC400B1')&d.C1_NM.isin(['강서구','연제구'])&(d.C2=='B001')&(d.ITM_ID=='E01')&(d.PRD_DE>='2019')]
n=0
for (c1,sg,y,c3),v in d.set_index(['C1','C1_NM','PRD_DE','C3']).DT.items():
    col={'C000':'n_exam','C002':'cases','C003':'cases_mets','C001':'cases_any_rf','C00201':'cases_one','C00202':'cases_two'}.get(c3)
    if col:assert q.loc[(q.key=='부산시|'+sg)&(q.year==int(y)),col].item()==float(v.replace(',',''));n+=1
assert n==72;print('강서구·연제구 원표 이름 대조 일치',n,'값')
F=['z_'+v for v in S['forced']];H=['z_'+v for v in S['hypotheses']]
cols="id,batch,group,role,family,y,ecol,ntcol,offcol,vars,struct,graph,rows,cpo,need_waic,timeout,note".split(',')
o=m.copy();o['vars']=m.vars.map(lambda s:';'.join([v for v in s.split(';') if v not in F]+[v for v in s.split(';') if v in F]))
o['batch']=m.group;o['group']=np.where(m.role=='대안','대안','');o['ecol']=m.ecol.replace({'E':'E_main'});o['ntcol']=m.ntcol.replace({'offset':'n_exam'});o['graph']='g593';o['timeout']='0'
for x,y in zip(m.to_dict('records'),o.to_dict('records')):
    assert set(x['vars'].split(';'))==set(y['vars'].split(';')) and all(x[k]==y[k] for k in('id','role','family','y','offcol','struct','rows','cpo','need_waic','note'))
    assert y['ecol']==(x['ecol'] if x['ecol']!='E' else 'E_main') and int(q[y['rows']].sum())==int(x['n_rows_expected'])
# Check that the ported values are bit-identical to the frozen values
for c in p.columns:
    c2={'offset':'n_exam','E':'E_main'}.get(c,c);assert q[c2].equals(p[c]) or (q[c2].isna()==p[c].isna()).all() and (q[c2].dropna().values==p[c].dropna().values).all(),c
q.sort_values(['year','area']).to_csv(f'{W}/panel.csv',index=False,encoding='utf-8',float_format='%.17g');o[cols].to_csv(f'{W}/models.csv',index=False,encoding='utf-8')
b=pd.read_csv(f'{W}/panel.csv',dtype={'sigungu_cd':str},float_precision='round_trip');z=b.merge(p,on=['sigungu_cd','year'],suffixes=('','_s'),validate='one_to_one')
for k in p.columns:
    if k in('sigungu_cd','year'):continue
    k2={'offset':'n_exam','E':'E_main'}.get(k,k);x,y=(z[k2],z[k]) if k2!=k else (z[k],z[k+'_s']);assert ((x==y)|(x.isna()&y.isna())).all(),k
print('panel.csv를 다시 읽어 고정 패널과 모든 열·칸이 같음(round_trip)',len(p.columns),'열')
C=dict(project='MSPRE',mock=False,panel='panel.csv',models='models.csv',area_map='area_map_229.csv',graphs={'g593':'graph_593.graph'},n_area=229,year_start=2019,n_time=6,base_rows='r_all',base_n_rows=1374,main_id='M0',hyp_vars=H,control_vars=F,
 group_denominators={'대안':21},criteria={'credible_same_min':[8,10],'same_direction_min':[8,10]},
 extra_files=['spec/specification.md','spec/model_list.csv','spec/fitting_panel.csv','spec/judgement_settings.json','spec/kit_port_record.md','SHA256_prepare.txt','scripts/10_port_to_kit.py','scripts/11_judge.py','scripts/12_test_judge.py','checks/10_port_to_kit.log','checks/12_test_judge.log'])
json.dump(C,open(f'{W}/config.json','w',encoding='utf-8'),ensure_ascii=False,indent=1);os.mkdir(f'{W}/목록')
print('옮긴 모형',len(o),'추가 0 | 대안',(o.group=='대안').sum(),'| 가설 변수별 대안 수',{v:int(sum(v in s.split(';') for s in o[o.group=='대안'].vars)) for v in H})
