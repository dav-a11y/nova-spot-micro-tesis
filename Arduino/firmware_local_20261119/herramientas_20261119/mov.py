import subprocess,sys,numpy as np
d=sys.argv[1]
t0=float(open(d+'/camaras.inicio_aprox.txt').read()); t1=float(open(d+'/caminata.inicio.txt').read())
off=t1-t0+2.0  # el video arranca ~2 s antes de inicio_aprox
W,H=160,120
raw=subprocess.run(['ffmpeg','-v','error','-i',d+'/camaras.mkv','-vf',f'fps=15,scale={W*2}:{H*2},format=gray','-f','rawvideo','-'],capture_output=True).stdout
f=np.frombuffer(raw,np.uint8).reshape(-1,H*2,W*2).astype(np.int16)
q={'HP':f[:,:H,:W],'GENERAL':f[:,:H,W:],'C170':f[:,H:,:W]}
print(d,'inicio caminata en video ≈ %.1f s'%off)
for k,v in q.items():
    m=np.abs(v[3:]-v[:-3]).mean(axis=(1,2))  # cambio en 0,2 s
    s=[m[i*15:(i+1)*15].mean() for i in range(len(m)//15)]
    print(f'{k:8s}',' '.join(f'{x:4.1f}' for x in s))
