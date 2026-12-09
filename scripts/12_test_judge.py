"""Boundary tests for 11_judge.py (made-up values)."""
import importlib.util,os
s=importlib.util.spec_from_file_location('j',os.path.join(os.path.dirname(os.path.abspath(__file__)),'11_judge.py'));j=importlib.util.module_from_spec(s);s.loader.exec_module(j)
P=(.1,.01,.2);Z=(.1,0.0,.2);O=(-.1,-.2,-.01);NN=(.1,-.01,.2);mk=lambda main,alts:[('M0','주모형',*main)]+[(f'A{i}','대안',*x) for i,x in enumerate(alts)]
def ok(n,c):print(n,'통과' if c else '실패');assert c
r=j.judge(mk(P,[P]*8+[NN]*2));ok('9/11 robust',r['robust']==1 and r['n_credible_same']==9)
r=j.judge(mk(P,[P]*7+[NN]*3));ok('8/11 아님',r['robust']==0 and r['n_credible_same']==8)
r=j.judge(mk(NN,[P]*10));ok('주모형이 credible 아니면 10/11이어도 아님',r['robust']==0 and r['n_credible_same']==10)
r=j.judge(mk(P,[P]*7+[O]*3));ok('반대 방향은 세지 않음',r['robust']==0 and r['n_credible_opposite']==3)
r=j.judge(mk(O,[O]*8+[P]*2));ok('음의 방향도 같은 규칙',r['robust']==1 and r['n_credible_same']==9 and r['n_credible_opposite']==2)
r=j.judge(mk(P,[P]*7+[Z]*3));ok('하한이 정확히 0이면 credible 아님',r['robust']==0)
r=j.judge(mk(P,[P]*7+[(.1,1e-12,.2)]+[NN]*2));ok('하한이 1e-12면 credible',r['robust']==1)
r=j.judge(mk((0.0,-.1,.1),[P]*10));ok('주모형 평균 0',r['robust']==0)
for n,bad in(('분모 10',mk(P,[P]*9)),('분모 12',mk(P,[P]*11)),('민감도 섞임',mk(P,[P]*9)+[('X','민감도',*P)]),('이름 겹침',mk(P,[P]*9)+[('A0','대안',*P)])):
    try:j.judge(bad);ok(n+' 거부',False)
    except SystemExit:ok(n+' 거부',True)
for c in range(12):assert (5*c>=44)==(c>=9) and (c<1 or (5*c>=44)==(10*(c-1)>=80))
print('정수 경계: 11개 중 9개 ⇔ (주모형 credible일 때) 대안 10개 중 8개, 모두 통과')
