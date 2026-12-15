import serial,time,sys,numpy as np
idx=sys.argv[1]; mux=int(sys.argv[2])
s=serial.Serial('/dev/ttyACM0',115200,timeout=0.2); time.sleep(2.5); s.read(5000)
s.write(b'!'+idx.encode()); t=time.time(); b=b''
while time.time()-t<9: b+=s.read(4000)
s.write(b'x'); s.close()
rows=[l.split(',') for l in b.decode(errors='ignore').splitlines() if l.startswith('DATA') and len(l.split(','))>=31]
o=np.array([int(r[3+int(idx,16)]) for r in rows]); p=np.array([int(r[15+mux]) for r in rows])
for v in sorted(set(o)): print(f"orden {v}: pote mediana {np.median(p[o==v]):.0f} (n={sum(o==v)})")
print('pendiente cuentas/grado %.2f'%np.polyfit(o,p,1)[0])
