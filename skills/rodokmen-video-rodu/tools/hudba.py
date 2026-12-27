import sys,wave,numpy as np
out,du=sys.argv[1],float(sys.argv[2]);sr=48000;x=np.zeros(int((du+3)*sr));rng=np.random.default_rng(3)
def ton(m,d=1.1):
    f=440*2**((m-69)/12);t=np.arange(int(d*sr))/sr
    return sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-t*(4+3*k)) for k,a in((1,1),(2,.45),(3,.2),(4,.08)))*np.minimum(1,t/.004)
A=[(48,[60,64,67,72]),(45,[60,64,69,72]),(53,[60,65,69,72]),(55,[59,62,67,71]),(48,[60,64,67,76]),(52,[59,64,67,71]),(50,[62,65,69,74]),(55,[62,65,67,71])]
V=[[0,2,1,3,2,1,3,2],[0,1,2,3,None,2,1,2],[3,2,None,1,2,3,None,2]];n=60/104/2;i=0
while i*n<du:
    b,ch=A[(i//8)%8];k=i%8;c=V[(i//64)%3][k]
    def dej(s,g):
        o=int((i*n+rng.uniform(0,.006))*sr);s=s[:len(x)-o];x[o:o+len(s)]+=s*g
    if k in(0,5):dej(ton(b-12 if k==0 else b,1.6),.55)
    if c is not None:dej(ton(ch[c]),.32*(1.15 if k%2==0 else .85))
    i+=1
x=x[:int(du*sr)];e=int(.028*sr);w=x.copy();w[e*4:]+=.22*x[:-e*4];w[e*7:]+=.12*x[:-e*7];w*=.5/np.abs(w).max()
r=np.ones(len(w));q=3*sr;r[-q:]=np.linspace(1,0,q);r[:sr//2]=np.linspace(0,1,sr//2)
with wave.open(out,'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((w*r*32767).astype('<i2').tobytes())
