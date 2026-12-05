import struct as s, pathlib,zipfile,re,math,json
U=lambda b,o:s.unpack_from('<I',b,o)[0]
H=lambda b,o:s.unpack_from('<H',b,o)[0]
Q=lambda b,o:s.unpack_from('<Q',b,o)[0]
END=0xfffffffe
class CFB:
 def __init__(self,b):
  self.b=b; self.sz=1<<H(b,30);self.ms=1<<H(b,32); self.fat=[]
  dif=[U(b,76+4*i) for i in range(109)]; nxt=U(b,68)
  for _ in range(U(b,72)):
   x=self.sec(nxt); dif.extend(U(x,i) for i in range(0,self.sz-4,4));nxt=U(x,self.sz-4)
  for i in dif[:U(b,44)]:self.fat.extend(s.unpack('<'+'I'*(self.sz//4),self.sec(i)))
  d=self.chain(U(b,48),self.fat,self.sec);self.entries=[]
  for i in range(0,len(d),128):
   x=d[i:i+128]; n=H(x,64); typ=x[66]; self.entries.append((x[:max(0,n-2)].decode('utf-16le',errors='replace'),typ,U(x,116),Q(x,120)))
  _,_,start,size=self.entries[0]; self.mini=self.chain(start,self.fat,self.sec)[:size]; m=self.chain(U(b,60),self.fat,self.sec);self.mfat=list(s.unpack('<'+'I'*(len(m)//4),m)); self.cut=U(b,56)
 def sec(self,i):return self.b[(i+1)*self.sz:(i+2)*self.sz]
 def chain(self,i,fat,reader):
  out=[]; seen=set()
  while i<0xfffffffa:
   if i in seen or i>=len(fat):raise ValueError('invalid chain')
   seen.add(i);out.append(reader(i));i=fat[i]
  return b''.join(out)
 def streams(self):
  for n,t,i,l in self.entries:
   if t==2:yield n,(self.chain(i,self.mfat,lambda j:self.mini[j*self.ms:(j+1)*self.ms]) if l<self.cut else self.chain(i,self.fat,self.sec))[:l]
def dec(b):
 if not b or b[0]!=1:raise ValueError('signature')
 pos=1;out=bytearray()
 while pos<len(b):
  if pos+2>len(b):raise ValueError('trunc')
  h=H(b,pos); end=pos+(h&4095)+3; pos+=2
  if ((h>>12)&7)!=3 or end>len(b):raise ValueError('header')
  base=len(out)
  if not h&0x8000:out+=b[pos:end];pos=end;continue
  while pos<end:
   flags=b[pos];pos+=1
   for bit in range(8):
    if pos>=end:break
    if flags&(1<<bit):
     tok=H(b,pos);pos+=2;bits=max(4,(len(out)-base-1).bit_length());mask=0xffff>>bits; length=(tok&mask)+3;offset=(tok>>(16-bits))+1
     if offset>len(out)-base:raise ValueError('offset')
     for _ in range(length):out.append(out[-offset])
    else:out.append(b[pos]);pos+=1
 return bytes(out)
import sys
R=pathlib.Path(sys.argv[1]); O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
for p in R.rglob('*.xlsm'):
 b=zipfile.ZipFile(p).read('xl/vbaProject.bin'); streams=dict(CFB(b).streams());d=O/p.stem;d.mkdir(exist_ok=True); print(p.name,[(n,len(x)) for n,x in streams.items()]);
 # Scan module stream for compressed source signature and exact VBA attribute header; no execution.
 for n,x in streams.items():
  if n in ['dir','PROJECT','PROJECTwm','_VBA_PROJECT'] or n.startswith('__SRP'):continue
  found=[]
  for i,byte in enumerate(x):
   if byte!=1 or i+3>=len(x) or ((H(x,i+1)>>12)&7)!=3:continue
   try:
    y=dec(x[i:]);
    if y.startswith(b'Attribute VB_Name = '):found.append((i,y))
   except (ValueError,IndexError,s.error):pass
  if found:
   i,y=max(found,key=lambda t:len(t[1]));text=y.decode('cp932',errors='replace');(d/(n+'.vba.txt')).write_text(text,encoding='utf-8');print(n,'offset',i,'chars',len(text))
  else:print('no source',n)
 (d/'PROJECT.txt').write_text(streams.get('PROJECT',b'').decode('cp932',errors='replace'),encoding='utf-8')
