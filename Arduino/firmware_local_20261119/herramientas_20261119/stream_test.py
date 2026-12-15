import serial,time
s=serial.Serial('/dev/ttyACM0',115200,timeout=0.3)
time.sleep(2.5); print('arranque:', [l for l in s.read(3000).decode(errors='replace').splitlines() if not l.startswith('DATA')][:3])
s.write(b'+'); t=time.time()
while time.time()-t<8:
    l=s.readline().decode(errors='replace').strip()
    if l.startswith('STREAM_LISTO'): break
base=[159,42,64,82,110,100,100,100,100,166,100,144]
malas=0; buenas=0; ej=[]
for k in range(200):
    s.write(("S,"+",".join(map(str,base))+"\n").encode())
    l=s.readline().decode(errors='replace').strip()
    if l.startswith('R,') and all(x.lstrip('-').isdigit() for x in l.split(',')[1:]): buenas+=1
    else:
        malas+=1
        if len(ej)<5: ej.append((k,l[:120]))
print('buenas',buenas,'malas',malas); print(ej)
s.write(b'X\n'); time.sleep(0.5); s.reset_input_buffer(); s.write(b'?'); time.sleep(0.5)
print([l for l in s.read(2000).decode(errors='replace').splitlines() if not l.startswith('DATA')])
s.write(b'x'); s.close()
