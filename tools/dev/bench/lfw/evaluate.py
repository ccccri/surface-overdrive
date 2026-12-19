# evalu.py: for every /w/emb_*.npy: LFW 10-fold accuracy, and FAR/FRR over ALL same-person and different-person pairs
import glob, json, numpy as np
f=json.load(open("/w/files.json")); pos={x:i for i,x in enumerate(f)}
who=np.unique([x.split("/")[0] for x in f],return_inverse=True)[1]
L=[l.split("\t") for l in open("/lfw/pairs.txt").read().splitlines()[1:]]
nm=lambda p,k:pos[f"{p}/{p}_{int(k):04d}.jpg"]
A,B,Y=map(np.array,zip(*[(nm(l[0],l[1]),nm(l[0],l[2]),1) if len(l)==3 else (nm(l[0],l[1]),nm(l[2],l[3]),0) for l in L]))
edges=np.linspace(-1,1,20001); T=(.3,.4,.5,.6)
fl={}
print("model | 10-fold acc | thr: FAR(1 in N) / FRR at .3 .4 .5 .6 | thr at FAR 1e-4,1e-5,1e-6 -> FRR | cos to float")
for p in sorted(glob.glob("/w/emb_*.npy")):
    t=p[7:-4]; E=np.load(p); fl[t]=E; s=(E[A]*E[B]).sum(1); acc=[]
    fold=np.arange(6000)//600; th=np.arange(-.2,.9,.002)
    for k in range(10):
        tr=fold!=k; b=th[np.argmax([((s[tr]>x)==Y[tr]).mean() for x in th])]; acc.append(((s[~tr]>b)==Y[~tr]).mean())
    hs=np.zeros(20000,np.int64); hd=hs.copy()
    for i in range(0,len(E),1000):
        S=E[i:i+1000]@E.T; up=np.arange(len(E))[None]>np.arange(i,i+len(S))[:,None]; same=who[i:i+1000][:,None]==who[None]
        hs+=np.histogram(S[up&same].clip(-1,1),edges)[0]; hd+=np.histogram(S[up&~same].clip(-1,1),edges)[0]
    far=hd[::-1].cumsum()[::-1]/hd.sum(); frr=1-hs[::-1].cumsum()[::-1]/hs.sum(); j=[int(round((x+1)/2*20000)) for x in T]
    a=" ".join(f"{'0' if far[k]==0 else '1/%d'%round(1/far[k])}/{frr[k]*100:.2f}%" for k in j)
    b=" ".join(f"{edges[k]:.3f}->{frr[k]*100:.2f}%" for k in (np.argmax(far<=x) for x in (1e-4,1e-5,1e-6)))
    ref=fl.get(t.split("_")[0]+"_float"); c="" if ref is None else "%.3f min %.3f"%((E*ref).sum(1).mean(),(E*ref).sum(1).min())
    print(f"{t} | {np.mean(acc)*100:.2f} | {a} | {b} | {c}",flush=True)
print("same pairs",hs.sum(),"different pairs",hd.sum())
