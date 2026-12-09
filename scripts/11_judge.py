"""Final judgement (fixed before fitting). Denominator 11 = main model 1 + the 10 alternative models that contain the variable. robust = credible in the main model and the number c of credible estimates in the same direction satisfies 5c >= 4*11.
Reads only the kit summary (요약/). Companion outcomes (other than one or two risk factors) are not counted and are not compared in direction with the main model. Usage: python3 -I 11_judge.py <project folder>"""
import csv,json,os,sys
N=11
def cred(lo,hi):return lo>0 or hi<0
def judge(rows):
    """rows=[(id,role,mean,lo,hi)]. Must be exactly 1 main model + 10 alternatives."""
    if len(rows)!=N or len({r[0] for r in rows})!=N or sum(r[1]=='주모형' for r in rows)!=1 or any(r[1] not in('주모형','대안') for r in rows):raise SystemExit('분모가 주모형 1 + 대안 10이 아님')
    m=next(r for r in rows if r[1]=='주모형');s=(m[2]>0)-(m[2]<0);mc=cred(m[3],m[4])
    c=sum(1 for r in rows if s!=0 and ((r[2]>0)-(r[2]<0))==s and cred(r[3],r[4]));o=sum(1 for r in rows if cred(r[3],r[4]))-c
    return dict(denominator=N,main_credible=int(mc),n_credible_same=c,n_credible_opposite=o,need=9,robust=int(mc and 5*c>=4*N))
def main(root):
    J=lambda f:os.path.join(root,f);rd=lambda f:list(csv.DictReader(open(J(f),encoding='utf-8')))
    if os.path.exists(J('summary_judgement')):raise SystemExit('이미 판정함')
    C=json.load(open(J('config.json'),encoding='utf-8'));A=rd('요약/모형별_계수.csv');K={r['variable']:r for r in rd('요약/강건성_개수.csv') if r['group']=='대안'};y={r['id']:r['y'] for r in rd('models.csv')};out=[]
    for v in C['hyp_vars']:
        q=[r for r in A if r['variable']==v and r['role'] in('주모형','대안')];assert all(y[r['id']]=='cases' for r in q)
        j=judge([(r['id'],r['role'],float(r['mean']),float(r['lo']),float(r['hi'])) for r in q]);k=K[v];n10=int(k['n_credible_same'])
        assert int(k['n_models'])==10 and int(k['main_credible'])==j['main_credible'] and n10+j['main_credible']==j['n_credible_same'],('키트 개수와 다름',v)
        assert j['robust']==int(j['main_credible'] and 10*n10>=8*10),v
        m=next(r for r in q if r['role']=='주모형');out.append(dict(variable=v,irr=m['irr'],irr_lo=m['irr_lo'],irr_hi=m['irr_hi'],**j))
    comp=[{k:r[k] for k in('id','variable','mean','lo','hi','credible','irr','irr_lo','irr_hi')}|{'outcome':y[r['id']]} for r in A if y[r['id']]!='cases']
    assert {r['id'] for r in comp}=={'O_any_rf','O_mets','O_pre_nonmets','O_one','O_two'}
    os.mkdir(J('summary_judgement'))
    for f,R in(('judgement_9_of_11.csv',out),('companion_outcomes.csv',comp)):
        with open(J('summary_judgement/'+f),'x',encoding='utf-8',newline='') as h:w=csv.DictWriter(h,list(R[0]));w.writeheader();w.writerows(R)
    print('판정 저장',len(out),'변수, 보조 결과',len(comp),'줄(값은 출력하지 않음)')
if __name__=='__main__':main(os.path.abspath(sys.argv[1]))
