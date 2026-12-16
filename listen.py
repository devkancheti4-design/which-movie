"""Turn sound into notes.  An octave is 64 steps, so a note is a number 0..63 plus its octave.

song(): the lead tune of a full mix   -> per 0.1 s, the 3 strongest pitches and their weight
hum():  one voice                     -> per 0.1 s, one pitch or -1 for silence
No audio is kept: callers pass samples in memory and store only these numbers.
"""
import numpy as np, subprocess
SR=16000; HOP=1600; WIN=2560; NF=8192; OCT=64
LO=130.81                                   # lowest lead pitch looked for in a mix (C3)
F0=LO*2**(np.arange(OCT*5//2)/OCT)          # 2.5 octaves
_freq=np.arange(NF//2+1)*SR/NF
def _combs():
    A=np.zeros((len(F0),NF//2+1),np.float32)
    for i,f in enumerate(F0):
        for h in range(1,9):
            x=f*h*NF/SR
            if x>=NF//2: break
            a=int(x); w=.82**(h-1); A[i,a]+=w*(1-(x-a)); A[i,a+1]+=w*(x-a)
        x=f*.5*NF/SR; a=int(x); A[i,a]-=.35                  # a pitch an octave below argues against this one
    return A
A=_combs(); HANN=np.hanning(WIN).astype(np.float32)
def decode(data,ch):
    p=subprocess.run(['ffmpeg','-v','error','-i','pipe:0','-t','45','-f','f32le','-ac',str(ch),'-ar',str(SR),'pipe:1'],input=data,capture_output=True)
    x=np.frombuffer(p.stdout,np.float32)
    if len(x)<SR: raise ValueError('no sound')
    return x[:len(x)//ch*ch].reshape(-1,ch)
def _stft(x,hop=HOP):
    n=1+(len(x)-WIN)//hop; i=np.arange(WIN)[None]+hop*np.arange(n)[:,None]
    return np.fft.rfft(x[i]*HANN,NF,axis=1)
def _median_t(M,k):
    from scipy.ndimage import median_filter
    return median_filter(M,size=(k,1),mode='nearest')
def salience(x2):
    half=HOP//2
    L=_stft(x2[:,0],half); R=_stft(x2[:,1],half)
    c=2*np.real(L*np.conj(R))/(np.abs(L)**2+np.abs(R)**2+1e-9)
    M=np.abs(L+R)*np.clip(c,0,1)**2                          # lead voice sits in the middle of the stereo picture
    P=_median_t(M,5); M=M*(P**2/(P**2+np.maximum(M-P,0)**2+1e-9))   # soften drum hits
    M=M[:,:]; n=len(M)//2*2; M=(M[:n:2]+M[1:n:2])/2
    M[:,_freq<110]=0
    env=np.sqrt(np.mean(M**2,axis=1,keepdims=True))+1e-6
    Y=np.log1p(4*M/env); 
    k=81; pad=np.pad(Y,((0,0),(k//2,k//2)),mode='edge'); cs=np.cumsum(np.pad(pad,((0,0),(1,0))),axis=1)
    Y=np.maximum(Y-(cs[:,k:]-cs[:,:-k])/k,0)                 # keep what stands out from its neighbourhood
    return np.maximum(Y@A.T,0)
def song(x2,top=3):
    S=salience(x2); T,B=S.shape
    # smooth path bonus: a lead tune moves little from one tenth of a second to the next
    from scipy.ndimage import maximum_filter1d
    near=maximum_filter1d(np.pad(S,((1,1),(0,0)))[:-2],9,axis=1)+maximum_filter1d(np.pad(S,((1,1),(0,0)))[2:],9,axis=1)
    Z=S*(S+.5*near)
    out=np.full((T,top),-1,np.int16); w=np.zeros((T,top),np.uint8); Z=Z.copy()
    peak=Z.max(1)+1e-9
    for k in range(top):
        j=Z.argmax(1); v=Z[np.arange(T),j]; ok=v>0
        out[ok,k]=j[ok]; w[:,k]=np.clip(np.round(8*np.sqrt(v/peak)),0,8)
        cl=j%OCT; b=np.arange(B)%OCT; d=np.abs((b[None]-cl[:,None]+32)%64-32); Z[d<=3]=0
    return out,w
def hum(x,top=1):
    """YIN on one voice, 100 looks a second, gathered into tenths of a second."""
    x=x[:,0]-x.mean(); W=1024; TM=230; hop=160
    n=(len(x)-W-TM)//hop
    if n<10: raise ValueError('too short')
    i=hop*np.arange(n)[:,None]; a=x[i+np.arange(W)[None]]; b=x[i+np.arange(W+TM)[None]]
    N=4096; r=np.fft.irfft(np.fft.rfft(b,N)*np.conj(np.fft.rfft(a,N)),N)[:,:TM]
    e=np.cumsum(np.pad(b**2,((0,0),(1,0))),axis=1); E=e[:,W:W+TM]-e[:,:TM]
    d=E[:,:1]+E-2*r; d[:,0]=0
    cm=np.cumsum(d,axis=1); q=np.ones_like(d); q[:,1:]=d[:,1:]*np.arange(1,TM)/(cm[:,1:]+1e-9)
    rms=np.sqrt(E[:,0]/W); loud=np.percentile(rms,95)
    f=np.full(n,np.nan)
    for t in range(n):
        if rms[t]<.06*loud: continue
        c=q[t]; z=c[4:TM-1]; b0=z.min()                      # 4 samples = 4000 Hz, so a whistle is heard at its own pitch
        if b0>=.18: continue
        k=np.flatnonzero((z<=b0+.05)&(z<=c[3:TM-2])&(z<=c[5:TM]))      # the shortest of the deepest dips: the note, not an overtone
        if not len(k): continue
        m=k[0]+4
        y0,y1,y2=c[m-1],c[m],c[m+1]; s=(y0-y2)/(2*(y0-2*y1+y2)+1e-12)
        f[t]=SR/(m+np.clip(s,-1,1))
    p=OCT*np.log2(f/LO)
    return p                                                 # float steps at 100 a second, NaN when silent
def frames(p,stretch=1.0):
    """100-a-second pitch -> tenths of a second, as if hummed `stretch` times faster"""
    step=10*stretch; n=int(len(p)/step); out=np.full(n,-999,np.int16)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        for t in range(n):
            s=p[int(t*step):max(int(t*step)+1,int((t+1)*step))]; g=s[~np.isnan(s)]
            if len(g)*2>=len(s): out[t]=int(round(float(np.median(g))))
    return out
