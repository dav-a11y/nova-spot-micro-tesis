import serial,time,sys
s=serial.Serial('/dev/ttyACM0',115200,timeout=0.2)
t=time.time(); b=b''
while time.time()-t<4: b+=s.read(2000)
print('ARRANQUE:', [l for l in b.decode(errors='ignore').splitlines() if l.startswith('ENC_MALOS')])
for cmd in sys.argv[1:]:
    s.write(cmd.encode()); t=time.time(); out=b''
    while time.time()-t<6: out+=s.read(4000)
    print('---',cmd); print('\n'.join(l for l in out.decode(errors='ignore').splitlines() if l.strip() and not l.startswith('DATA')))
s.write(b'x'); s.close()
