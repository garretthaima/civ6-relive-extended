"""python -I compare_wars.py <base prefix> <test prefix>... : prefix-1.json .. are results.json files; prints mean and difference +- standard error per country"""
import json,sys,glob,statistics as st
def load(p):
    o={}
    for f in glob.glob(p+'-[0-9]*.json'):
        for n,r in json.load(open(f)).items(): o.setdefault(n,[]).extend(r)
    return o
B=load(sys.argv[1]); H=['sea','home%','people%','ahead%','ships0','taken','lost']; mul=[1,1,1,100,1,1,1]
f=lambda r,i:(mul[i]*st.mean(x[i] for x in r),mul[i]*st.stdev(x[i] for x in r)/len(r)**.5)
print('base',{n:len(r) for n,r in list(B.items())[:1]}); print(' '*20,*[f'{h:>8}' for h in H])
for n in sorted(B,key=lambda n:-f(B[n],3)[0]): print(f'{n[:20]:20}',*[f'{f(B[n],i)[0]:8.1f}' for i in range(7)])
for p in sys.argv[2:]:
    T=load(p); print('test',p.split('/')[-1])
    for n in B:
        d=[(f(T[n],i)[0]-f(B[n],i)[0],(f(T[n],i)[1]**2+f(B[n],i)[1]**2)**.5) for i in range(7)]
        if any(abs(a)>2.5*s for a,s in d): print(f'  {n[:18]:18}',*[f'{a:+6.1f}±{s:.1f}' for a,s in d])
