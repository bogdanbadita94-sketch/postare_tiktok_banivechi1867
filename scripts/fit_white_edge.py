import sys, numpy as np, cv2
from PIL import Image
def fit(path, cx, cy, rmin, rmax):
    im=np.asarray(Image.open(path).convert('RGB')).astype(int)
    L=im.mean(2); sat=im.max(2)-im.min(2); H,W=L.shape
    white=(L>=228)&(sat<25)
    pts=[]
    for a in np.linspace(0,2*np.pi,1440,endpoint=False):
        rs=np.arange(rmin,rmax,0.25)
        xs=np.round(cx+rs*np.cos(a)).astype(int); ys=np.round(cy+rs*np.sin(a)).astype(int)
        if (xs<0).any() or (xs>=W).any() or (ys<0).any() or (ys>=H).any(): continue
        w=white[ys,xs]; nw=np.where(~w)[0]
        if len(nw)==0 or nw[-1]>=len(rs)-8: continue
        i=nw[-1]+1
        pts.append((cx+rs[i]*np.cos(a),cy+rs[i]*np.sin(a)))
    P=np.array(pts,np.float32)
    for _ in range(4):
        (ex,ey),(ea,eb),ang=cv2.fitEllipse(P)
        t=np.deg2rad(ang); c,s=np.cos(t),np.sin(t)
        dx,dy=P[:,0]-ex,P[:,1]-ey; u=dx*c+dy*s; v=-dx*s+dy*c
        res=(np.sqrt((u/(ea/2))**2+(v/(eb/2))**2)-1)*(ea+eb)/4
        P=P[np.abs(res)<max(2*np.std(res),0.8)]
    return dict(cx=round(float(ex),2),cy=round(float(ey),2),a=round(float(ea/2),2),b=round(float(eb/2),2),angle=round(float(ang),2),std=round(float(np.std(res)),2),n=int(len(P)))
if __name__=='__main__':
    print(fit(sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5])))
