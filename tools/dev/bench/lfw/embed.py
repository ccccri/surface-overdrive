# embed.py <model.onnx> <tag> <crops size> <cpus>: embeddings of every LFW crop, OpenVINO
import sys, numpy as np, openvino as ov, time
mod,tag,size,n=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4])
c=np.load(f"/w/crops{size}.npy",mmap_mode="r"); core=ov.Core(); m=core.read_model(mod); m.reshape({m.inputs[0].any_name:[1,3,112,112]})
cm=core.compile_model(m,"CPU",{"PERFORMANCE_HINT":"THROUGHPUT","INFERENCE_NUM_THREADS":n}); E=np.zeros((len(c),512),np.float32)
q=ov.AsyncInferQueue(cm); 
def cb(r,i): E[i]=r.get_output_tensor(0).data[0]
q.set_callback(cb); t=time.time()
for i in range(len(c)): q.start_async({0:((c[i].astype(np.float32)-127.5)/127.5).transpose(2,0,1)[None]},i)
q.wait_all(); np.save(f"/w/emb_{tag}.npy",E/np.linalg.norm(E,axis=1,keepdims=True)); print(tag,"%.0fs"%(time.time()-t))
