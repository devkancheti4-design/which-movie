/* Finds where a hummed tune sits inside every song, in any key and at any speed.
   Every decision is a law from laws.h; this file only loops and adds. */
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <pthread.h>
#include <stdatomic.h>
#include "laws.h"
#define SIL (-999)
/* STRETCH: holding a note longer costs what one perfect look pays, so time can never earn by itself */
#define PRICE (8*LAW_FAIR(0))
typedef struct { int32_t song, key, off, tempo, score, fine; } Hit;
typedef struct { const uint8_t *n,*w; const int32_t *start; int songs; const int16_t *h; const int32_t *hs; int tempos; int32_t *cred; Hit *out; atomic_int next; } Job;
/* stage 1: rigid slide. Votes for each key are counted in a ring of 64. */
static void scan_song(Job *J,int s){
  const int L=J->start[s+1]-J->start[s]; const uint8_t *n=J->n+3*J->start[s],*w=J->w+3*J->start[s];
  Hit b={s,0,0,0,INT32_MIN,0};
  for(int q=0;q<J->tempos;q++){
    const int16_t *h=J->h+J->hs[q]; const int T=J->hs[q+1]-J->hs[q]; int voiced=0; for(int t=0;t<T;t++) voiced+=h[t]!=SIL;
    if(!voiced) continue;
    const int slack=T/3;
    for(int o=-slack;o<=L-T+slack;o++){
      int32_t ring[128]; memset(ring,0,sizeof ring);
      int a=o<0?-o:0,z=o+T>L?L-o:T;
      for(int t=a;t<z;t++){ if(h[t]==SIL) continue; const uint8_t *p=n+3*(o+t),*v=w+3*(o+t);
        ring[(h[t]-p[0])&63]+=v[0]; ring[(h[t]-p[1])&63]+=v[1]; ring[(h[t]-p[2])&63]+=v[2]; }
      memcpy(ring+64,ring,64*sizeof(int32_t));
      for(int k=0;k<64;k++){ int32_t S=0; for(int e=0;e<64;e++) S+=ring[k+e]*J->cred[e]; 
        S=(int32_t)((int64_t)S*64/voiced); if(S>b.score){ b.score=S;b.key=k;b.off=o;b.tempo=q; } }
    } }
  J->out[s]=b;
}
static void *run1(void *v){ Job *J=v; int s; while((s=atomic_fetch_add(&J->next,1))<J->songs) scan_song(J,s); return 0; }
/* stage 2: the singer may stretch time and slide out of key. K keys side by side, KM is the one found in stage 1.
   SLIDE: moving the key by one step is paid once, at the price one look pays for being one step out. */
#define K 24
#define KM 12
#define SLIDE (8*(LAW_FAIR(0)-LAW_FAIR(1)))
static int32_t fine_one(const uint8_t *n,const uint8_t *w,int L,const int16_t *h,int T,int key,const int32_t *cred){
  static _Thread_local int32_t M[3][800][K]; if(L>780) L=780; memset(M,0,sizeof M); int32_t best=0; const int32_t P=PRICE,D=SLIDE;
  for(int t=0;t<T;t++){ int32_t (*c)[K]=M[t%3],(*p)[K]=M[(t+2)%3];
    for(int j=L-1;j>=0;j--){ int32_t e[K]={0};
      if(h[t]!=SIL) for(int q=0;q<3;q++){ const int32_t ww=w[3*j+q]; if(!ww) continue; const int32_t *f=cred+((h[t]-n[3*j+q]-key+KM-(K-1)+128)&63); for(int k=0;k<K;k++) e[k]+=f[K-1-k]*ww; }
      int32_t *o=c[j]; const int32_t *p0=p[j],*p1=j>0?p[j-1]:p[799],*p2=j>1?p[j-2]:p[799];
      for(int k=0;k<K;k++) o[k]=LAW_PLUS(LAW_MAX(LAW_MAX(p0[k]-P,p1[k]),p2[k]-P)+e[k]);
      for(int k=1;k<K;k++) o[k]=LAW_MAX(o[k],o[k-1]-D);
      for(int k=K-2;k>=0;k--) o[k]=LAW_MAX(o[k],o[k+1]-D);
      for(int k=0;k<K;k++) best=LAW_MAX(best,o[k]); } }
  return best;
}
typedef struct { const uint8_t *n,*w; const int32_t *start; const int16_t *h; const int32_t *hs; Hit *hit; int N; atomic_int next; } Job2;
static void *run2(void *v){ Job2 *J=v; int32_t cred[128]; for(int e=0;e<128;e++) cred[e]=LAW_FAIR(LAW_FOLD(e)); int i; while((i=atomic_fetch_add(&J->next,1))<J->N){ Hit *b=J->hit+i; int s=b->song,q=b->tempo,best=0,voiced=0;
    const int16_t *h=J->h+J->hs[q]; int T=J->hs[q+1]-J->hs[q]; for(int t=0;t<T;t++) voiced+=h[t]!=SIL;
    best=fine_one(J->n+3*J->start[s],J->w+3*J->start[s],J->start[s+1]-J->start[s],h,T,b->key,cred);
    b->fine=(int32_t)((int64_t)best*64/(voiced?voiced:1)); } return 0; }
static void pool(void*(*f)(void*),void *J){ pthread_t t[10]; for(int i=0;i<10;i++) pthread_create(t+i,0,f,J); for(int i=0;i<10;i++) pthread_join(t[i],0); }
void scan(const uint8_t *n,const uint8_t *w,const int32_t *start,int songs,const int16_t *h,const int32_t *hs,int tempos,Hit *out){
  int32_t cred[64]; for(int e=0;e<64;e++) cred[e]=LAW_FAIR(LAW_FOLD(e));
  Job J={n,w,start,songs,h,hs,tempos,cred,out}; atomic_init(&J.next,0); pool(run1,&J); }
void refine(const uint8_t *n,const uint8_t *w,const int32_t *start,const int16_t *h,const int32_t *hs,Hit *hit,int N){
  Job2 J={n,w,start,h,hs,hit,N}; atomic_init(&J.next,0); pool(run2,&J); }
int32_t win(int32_t x){ return LAW_WIN(x); }
int32_t fair(int32_t e){ return LAW_FAIR(e); }
