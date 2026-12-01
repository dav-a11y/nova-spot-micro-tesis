import serial,time,sys,numpy as np
cmd=sys.argv[1]; mux=int(sys.argv[2])
s=serial.Serial('/dev/ttyACM0',115200,timeout=0.2); time.sleep(2.5); s.read(5000)
s.write(cmd.encode()); t=time.time(); b=b''
while time.time()-t<14: b+=s.read(4000)
s.write(b'x'); s.close()
p=np.array([int(l.split(',')[15+mux]) for l in b.decode(errors='ignore').splitlines() if l.startswith('DATA') and len(l.split(','))>=31])
print('pote: p5 %.0f  p95 %.0f  recorrido %.0f cuentas (esperado ~%d para 40°)'%(np.percentile(p,5),np.percentile(p,95),np.percentile(p,95)-np.percentile(p,5),40*2.4))
print('serie:', ' '.join(str(int(x)) for x in p[::3]))
