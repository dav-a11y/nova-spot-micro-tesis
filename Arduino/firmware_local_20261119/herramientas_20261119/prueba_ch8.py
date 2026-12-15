import serial,time,numpy as np
s=serial.Serial('/dev/ttyACM0',115200,timeout=0.2)
def leer(seg):
    t=time.time(); b=b''
    while time.time()-t<seg: b+=s.read(4000)
    return b.decode(errors='ignore').splitlines()
leer(3.5)
def potes(lines):
    d=[l.split(',') for l in lines if l.startswith('DATA') and len(l.split(','))>=31]
    return np.array([[int(x) for x in r[15:31]] for r in d])
a=potes(leer(1.5)); s.write(b'7'); l=leer(14); b=potes(l)
print([x for x in l if not x.startswith('DATA')][:4])
print('rango en reposo ', np.ptp(a,0))
print('rango moviendo  ', np.ptp(b,0))
s.write(b'x'); time.sleep(0.3); s.close()
