# Detect and align (Gaze's way: square pad, SCRFD 320, umeyama to the arcface points, bilinear) every LFW picture
import sys, os, json, numpy as np, cv2, openvino as ov
from multiprocessing import Pool
R="/lfw/x/lfw"; DST=np.array([[38.2946,51.6963],[73.5318,51.5014],[56.0252,71.7366],[41.5493,92.3655],[70.7299,92.2041]],np.float64)
cv2.setNumThreads(1)
def init():
    global nets; c=ov.Core(); nets={}
    for s in (320,224):
        m=c.read_model("/models/det_500m.onnx"); m.reshape({m.inputs[0].any_name:[1,3,s,s]})
        nets[s]=c.compile_model(m,"CPU",{"INFERENCE_NUM_THREADS":1}).create_infer_request()
def detect(sq,s):
    x=cv2.resize(sq,(s,s))[:,:,::-1].astype(np.float32); x=((x-127.5)/128).transpose(2,0,1)[None]
    nets[s].infer({0:x}); o=[nets[s].get_output_tensor(i).data for i in range(9)]
    best=None
    for i,st in enumerate((8,16,32)):
        sc=o[i].reshape(-1); bb=o[i+3].reshape(-1,4)*st; kp=o[i+6].reshape(-1,5,2)*st; g=s//st
        for j in np.where(sc>=0.3)[0]:
            p=j//2; ax,ay=(p%g)*st,(p//g)*st
            b=np.array([ax-bb[j,0],ay-bb[j,1],ax+bb[j,2],ay+bb[j,3]]); cx,cy=(b[0]+b[2])/2-s/2,(b[1]+b[3])/2-s/2
            q=sc[j]-2*np.hypot(cx,cy)/s      # LFW's subject is the face in the middle
            if best is None or q>best[0]: best=(q,kp[j]+[ax,ay])
    return None if best is None else best[1]*sq.shape[0]/s
def align(sq,k):
    n=5; ms,md=k.mean(0),DST.mean(0); a,b=k-ms,DST-md; U,S,V=np.linalg.svd(b.T@a/n); d=np.ones(2)
    if np.linalg.det(U)*np.linalg.det(V)<0: d[1]=-1
    Rm=U@np.diag(d)@V; sc=(S*d).sum()/(a**2).sum()*n; M=np.hstack([sc*Rm,(md-sc*Rm@ms)[:,None]])
    return cv2.warpAffine(sq,M,(112,112))[:,:,::-1]
def one(f):
    im=cv2.imread(f"{R}/{f}"); h,w=im.shape[:2]; m=max(h,w); t,l=(m-h)//2,(m-w)//2
    sq=cv2.copyMakeBorder(im,t,m-h-t,l,m-w-l,cv2.BORDER_CONSTANT)
    r=[]
    for s in (320,224):
        k=detect(sq,s); r.append(None if k is None else align(sq,k))
    return r
if __name__=="__main__":
    fs=sorted(f"{d}/{x}" for d in os.listdir(R) for x in os.listdir(f"{R}/{d}"))
    with Pool(8,init) as p: res=p.map(one,fs,chunksize=64)
    for i,s in enumerate((320,224)):
        ok=np.array([r[i] is not None for r in res]); print("det",s,"faces",ok.sum(),"missed",(~ok).sum())
        np.save(f"/w/crops{s}.npy",np.stack([r[i] if r[i] is not None else np.zeros((112,112,3),np.uint8) for r in res])); np.save(f"/w/ok{s}.npy",ok)
    json.dump(fs,open("/w/files.json","w"))
