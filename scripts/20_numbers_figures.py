"""Collect the numbers reported in the text (JSON) and draw the colour figures from the frozen summaries and inputs. No new fits or tests."""
import json,os,hashlib,numpy as np,pandas as pd,geopandas as gpd,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
W=os.path.abspath(os.environ.get('WORK_DIR','.'));os.chdir(os.environ.get('OUT_DIR',W+'/manuscript'));sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
for l in open(W+'/SHA256_summary.txt'):h,f=l.strip().split('  ');assert sha(f'{W}/{f}')==h,f
A=pd.read_csv(W+'/요약/모형별_계수.csv',float_precision='round_trip');J=pd.read_csv(W+'/summary_judgement/judgement_9_of_11.csv',float_precision='round_trip');Q=pd.read_csv(W+'/요약/적합도_전체.csv');PIT=pd.read_csv(W+'/요약/예측점검_CPO_PIT.csv').iloc[0]
M=pd.read_csv(W+'/models.csv',keep_default_na=False);Y=dict(zip(M.id,M.y));E,R='z_university_graduate_share','z_general_recipient_rate'
P=pd.read_csv(W+'/panel.csv',dtype={'sigungu_cd':str},float_precision='round_trip');S=json.load(open(W+'/spec/judgement_settings.json'))['scale_mean_sd']
N={}
N['n_exam']=int(P.n_exam.sum());N['cases']=int(P.cases.sum());N['mets']=int(P.cases_mets.sum());N['any']=int(P.cases_any_rf.sum())
g=P.groupby('year')[['n_exam','cases','cases_mets','cases_any_rf']].sum();N['year']={int(y):dict(exam=int(r.n_exam),cases=int(r.cases),prev=r.cases/r.n_exam*100,mets=r.cases_mets/r.n_exam*100) for y,r in g.iterrows()}
for k in('pre','mets','any_rf'):P['r_'+k]=P['cases_'+k]/P['E_'+k]
a=P.groupby('sigungu_cd')[['r_pre','r_mets','r_any_rf']].mean();N['area']=dict(lo=float(a.r_pre.min()),hi=float(a.r_pre.max()),n_low=int((a.r_pre<1).sum()),low_mets_high=int(((a.r_pre<1)&(a.r_mets>1)).sum()),n_high=int((a.r_pre>1).sum()),high_mets_low=int(((a.r_pre>1)&(a.r_mets<1)).sum()),rho_mets=float(a.corr('spearman').loc['r_pre','r_mets']),rho_any=float(a.corr('spearman').loc['r_pre','r_any_rf']),cell_lo=float(P.r_pre.min()),cell_hi=float(P.r_pre.max()))
assert (N['area']['n_low'],N['area']['low_mets_high'],N['area']['n_high'],N['area']['high_mets_low'])==(74,48,155,72)
pr=A[A.id.map(Y)=='cases'];e=pr[pr.variable==E];N['edu_n']=len(e);N['edu_cred_neg']=int(((e.credible==1)&(e['mean']<0)).sum());assert N['edu_n']==N['edu_cred_neg']==53
e2=pr[(pr.variable==E)&pr.role.isin(['주모형','대안'])];N['edu_alt']=[float(e2.irr.min()),float(e2.irr.max())]
N['sd']={k:S[k] for k in S};q=Q.set_index('id').waic;N['waic']={k:float(v) for k,v in q.items()};N['pit']=dict(n=int(PIT.n_rows),used=int(PIT.n_used),fail=int(PIT.n_failure_or_missing),cpo=float(PIT.mean_neg_log_cpo),lo=int(min(PIT[[f'pit_bin{i:02d}' for i in range(1,11)]])),hi=int(max(PIT[[f'pit_bin{i:02d}' for i in range(1,11)]])))
src=os.path.join(os.environ['SOURCE_DIR'],'')
for f in('DT_35007_N136_national_long.csv','DT_35007_N139_national_long.csv'):assert not os.stat(src+f).st_flags&0x40000000
x=pd.read_csv(src+'DT_35007_N136_national_long.csv',encoding='utf-8-sig');x=x[(x.item=='인원')&(x.age=='계')&(x.sex=='합계')].pivot_table(index='year',columns='grp',values='value')
z=pd.read_csv(src+'DT_35007_N139_national_long.csv',encoding='utf-8-sig');z['grp']=z.grp.str.strip();z0=z[(z.item=='인원')&(z.age=='계')&(z.sex=='합계')].pivot_table(index='year',columns='grp',values='value')
w=z[(z.item=='인원')&(z.sex=='여자')&(z.age=='30 ~ 34세')].pivot_table(index='year',columns='grp',values='value')
N['nat']={int(y):dict(exam=int(x.loc[y,'수검자수']),pre=x.loc[y,'주의군(1~2개)']/x.loc[y,'수검자수']*100,mets=x.loc[y,'대사증후군(3~5개)']/x.loc[y,'수검자수']*100,tg=z0.loc[y,'고중성지방혈증']/z0.loc[y,'수검자수']*100,tgw=w.loc[y,'고중성지방혈증']/w.loc[y,'수검자수']*100) for y in x.index}
for y in range(2019,2025):assert N['nat'][y]['exam']==N['year'][y]['exam']
json.dump(N,open('tables/numbers.json','w'),indent=1)
plt.rcParams.update({'font.family':'Arial','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':300})
def letter(ax,t,x=-.02):ax.text(x,1.03,t,transform=ax.transAxes,fontsize=20,fontweight='bold',ha='left',va='bottom')
# Figure 1: maps
am=pd.read_csv(W+'/area_map_229.csv',dtype={'sigungu_cd':str},encoding='utf-8-sig');s=gpd.read_file(os.environ['BOUNDARY_SHP'])
s=s[['region','geometry']].merge(am[['sigungu_cd','map_region']],left_on='region',right_on='map_region',validate='one_to_one').merge(a.reset_index(),on='sigungu_cd');assert len(s)==229;s['geometry']=s.simplify(300)
fig,ax=plt.subplots(1,2,figsize=(10,6.4))
for b,c,t,l,v in((ax[0],'r_pre','A','One or two risk factors',(.9,1,1.1)),(ax[1],'r_mets','B','Three to five risk factors',(.75,1,1.25))):
    s.plot(column=c,ax=b,cmap='RdBu_r',norm=TwoSlopeNorm(v[1],v[0],v[2]),linewidth=.15,edgecolor='#555555');b.set_axis_off();letter(b,t,0)
    cb=fig.colorbar(plt.cm.ScalarMappable(TwoSlopeNorm(v[1],v[0],v[2]),'RdBu_r'),ax=b,orientation='horizontal',fraction=.04,pad=.02,extend='both');cb.set_label(l+': mean annual observed-to-expected ratio')
    b.annotate('N',xy=(.93,.97),xytext=(.93,.80),xycoords='axes fraction',ha='center',fontsize=18,fontweight='bold',arrowprops=dict(arrowstyle='<|-',lw=3,color='black',shrinkA=0,shrinkB=2)) if False else (b.annotate('',xy=(.93,.95),xytext=(.93,.82),xycoords='axes fraction',arrowprops=dict(arrowstyle='-|>,head_width=.6,head_length=.9',lw=3,color='black')),b.text(.93,.955,'N',transform=b.transAxes,ha='center',va='bottom',fontsize=18,fontweight='bold'))
fig.tight_layout();fig.savefig('figures/Figure1.png');plt.close(fig)
# Figure 2: national trends (Wilson 95% CI, break in 2018) and district scatter
def wil(k,n):
    p=k/n;zz=1.959963984540054;d=1+zz*zz/n;c=(p+zz*zz/2/n)/d;h=zz*np.sqrt(p*(1-p)/n+zz*zz/4/n/n)/d;return 100*(c-h),100*(c+h)
fig,ax=plt.subplots(1,2,figsize=(10,4.6));yy=np.array(sorted(N['nat']))
for k,num,den,col,lab,mk in(('pre',x['주의군(1~2개)'],x['수검자수'],'#D55E00','One or two risk factors','o'),('mets',x['대사증후군(3~5개)'],x['수검자수'],'#0072B2','Three to five risk factors','s'),('tg',z0['고중성지방혈증'],z0['수검자수'],'#009E73','High triglycerides recorded','^')):
    for seg in([t for t in yy if t<=2017],[2018],[t for t in yy if t>=2019]):
        v=np.array([N['nat'][int(t)][k] for t in seg]);c=np.array([wil(num[t],den[t]) for t in seg]);ax[0].errorbar(seg,v,yerr=[v-c[:,0],c[:,1]-v],color=col,marker=mk,ms=5,lw=1.8,capsize=3,label=lab if seg[0]==yy[0] else None)
ax[0].axvspan(2017.5,2018.5,color='#DDDDDD',zorder=0);ax[0].set(xlabel='Year',ylabel='Percentage of examinees (95% CI)',xticks=yy[::2],ylim=(0,72));ax[0].legend(frameon=False,fontsize=8,loc='upper left',ncol=1);letter(ax[0],'A',-.1)
for m,col in(((a.r_pre<1)&(a.r_mets>1),'#CC79A7'),((a.r_pre<1)&(a.r_mets<=1),'#0072B2'),((a.r_pre>=1)&(a.r_mets>1),'#D55E00'),((a.r_pre>=1)&(a.r_mets<=1),'#009E73')):ax[1].scatter(a.r_pre[m],a.r_mets[m],s=20,color=col,edgecolor='white',lw=.4)
ax[1].axvline(1,color='k',lw=.8,ls='--');ax[1].axhline(1,color='k',lw=.8,ls='--');ax[1].set(xlabel='Observed-to-expected ratio: one or two risk factors',ylabel='Observed-to-expected ratio: three to five risk factors');letter(ax[1],'B',-.12)
fig.tight_layout();fig.savefig('figures/Figure2.png');plt.close(fig)
# Figure 3: all models for one or two risk factors except the alternatives (none selected out)
T=json.load(open('tables/model_names.json')) if os.path.exists('tables/model_names.json') else {}
ids=[i for i in M.id if M.set_index('id').role[i]!='대안' and Y[i]=='cases'];K=pr.set_index(['id','variable']);fig,ax=plt.subplots(1,2,figsize=(10,11),sharey=True);pos=np.arange(len(ids))[::-1]
sub={E:{'X_edu_university_level_share_incl_enrolled':'z_university_level_share_incl_enrolled','X_edu_university_graduate_share_each':'z_university_graduate_share_each','X_edu_university_graduate_share_fixed2015':'z_university_graduate_share_fixed2015','X_lag1':'zlag1_university_graduate_share'},R:{'X_total_recipient':'z_total_recipient_rate_2013_2024','X_lag1':'zlag1_general_recipient_rate'}}
for b,v,t,l in((ax[0],E,'A','University graduate share'),(ax[1],R,'B','General recipient rate')):
    for yv,i in zip(pos,ids):
        r=K.loc[(i,sub[v].get(i,v))];o=i in('L_binomial','L_betabinomial');col=('#0072B2' if r['mean']<0 else '#D55E00') if r.credible else '#777777'
        b.errorbar(r.irr,yv,xerr=[[r.irr-r.irr_lo],[r.irr_hi-r.irr]],color=col,marker='D' if i=='M0' else ('s' if o else 'o'),mfc='white' if o else col,ms=6 if i=='M0' else 4,lw=1.3,capsize=1.5)
    b.axvline(1,color='k',lw=.8,ls='--');b.set_xlabel(l+': ratio per 1 SD (95% CrI)');letter(b,t,-.05)
ax[0].set_yticks(pos);ax[0].set_yticklabels([T.get(i,i) for i in ids],fontsize=7.5);ax[0].set_ylim(-1,len(ids));fig.tight_layout();fig.savefig('figures/Figure3.png');plt.close(fig)
print('그림 3개, 주모형 포함 forest',len(ids),'개');print({k:N[k] for k in('n_exam','cases','area','edu_alt','pit')})
