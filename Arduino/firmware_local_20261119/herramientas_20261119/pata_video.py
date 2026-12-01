"""Distancia horizontal (px) entre la cara amarilla del robot y las tibias verdes, en la cámara frontal (HP).
izq = pata a la izquierda de la imagen (coxa 2, canal 1); der = pata a la derecha. Mayor = más abierta."""
import subprocess,sys,json,numpy as np
W,H=320,240
def medir(video,t0,dur):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t0),'-t',str(dur),'-i',video,'-vf',f'crop=640:480:0:0,fps=5,scale={W}:{H}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    f=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3).astype(int)
    res=[]
    for im in f:
        r,g,b=im[...,0],im[...,1],im[...,2]
        am=(r>170)&(g>140)&(b<90)
        ys,xs=np.nonzero(am[20:140]); 
        if len(xs)<100: continue
        cx=np.median(xs); top=np.median(ys)+20
        ve=(g>r+25)&(g>b+15)&(g>80)
        ve[:int(top)+20]=False
        ys2,xs2=np.nonzero(ve)
        if len(xs2)<60: continue
        izq=xs2[xs2<cx]; der=xs2[xs2>cx]
        if len(izq)<25 or len(der)<25: continue
        res.append((cx-np.percentile(izq,20), np.percentile(der,80)-cx))
    a=np.array(res)
    if len(a)==0: return 0,float('nan'),float('nan')
    return len(a), np.median(a[:,0]), np.median(a[:,1])
for v,t0,dur in json.loads(sys.argv[1]):
    n,i,d=medir(v,t0,dur); print(f"{v.split('/')[-2][:34]:34s} t{t0}-{t0+dur}: n={n} izq(coxa2) {i:5.1f}px  der {d:5.1f}px")
