
import numpy as np, os, json, sys, bpy
sys.path.insert(0,'/home/dev/.openclaw/workspace/rainbow-projection')
from experiment.run_experiment import _read_png
D='/home/dev/.openclaw/workspace/rainbow-projection/experiment/chiral_trefoil_signflip'
def lum(tag,f):
    return _read_png(os.path.join(D,f'{tag}_f{f:02d}.png')).sum(axis=2).astype(np.float32)
def grad(l):
    gy,gx=np.gradient(l)
    return gx,gy
out={}
for label,ref,mir in [('object','neither','obj_mir'),('aperture','neither','ap_mir'),('both','neither','both_mir')]:
    real=[];shuf=[];flip=[]
    for f in range(8):
        R=lum(ref,f); M=lum(mir,f)
        delta=R-M
        mask=np.abs(delta)>2.0
        m=mask
        gx,gy=grad(R)
        dg=(delta*gx+delta*gy)
        real.append(float(dg[m].mean()))
        R2=lum(ref,(f+3)%8)
        gx2,gy2=grad(R2)
        dg2=(delta*gx2+delta*gy2)
        shuf.append(float(dg2[m].mean()))
        dg3=(delta*np.fliplr(gx)+delta*np.fliplr(gy))
        flip.append(float(dg3[m].mean()))
    out[label]=dict(real_mean=float(np.mean(real)), real_per_frame=real,
                    shuf_mean=float(np.mean(shuf)), shuf_per_frame=shuf,
                    flip_mean=float(np.mean(flip)), flip_per_frame=flip)
print("CTRL "+json.dumps(out))
