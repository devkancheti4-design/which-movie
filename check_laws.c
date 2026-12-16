/* Proves every law in laws.h against its plain definition.  cc -O2 -fwrapv check_laws.c -o check && ./check */
#include <stdio.h>
#include "laws.h"
static int near6(int e){ int a=e<0?-e:e; return a<6?6-a:0; }
int main(void){
  long long bad=0; int sum=0;
  for(int x=0;x<64;x++){ bad+=LAW_FOLD(x)!=(x<32?x:x-64); sum+=LAW_FAIR(LAW_FOLD(x)); }
  printf("FOLD  64 of 64 inputs, %lld wrong\n",bad); long long all=bad; bad=0;
  for(int e=-32;e<32;e++) bad+=LAW_FAIR(e)!=16*near6(e)-9;
  printf("FAIR  64 of 64 inputs, %lld wrong, adds to %d over the octave\n",bad,sum); all+=bad+(sum!=0); bad=0;
  for(long long v=INT32_MIN;v<=INT32_MAX;v++) bad+=LAW_PLUS((int32_t)v)!=(v>0?v:0);
  printf("PLUS  all 2^32 inputs, %lld wrong\n",bad); all+=bad; bad=0;
  for(long long v=INT32_MIN;v<=INT32_MAX;v++){ int lead=(int)v>>16,spread=(int16_t)v; bad+=LAW_WIN((int32_t)v)!=(lead>=2*spread); }
  printf("WIN   all 2^32 inputs, %lld wrong\n",bad); all+=bad; bad=0;
  for(int a=-32768;a<32768;a++) for(int b=-32768;b<32768;b++) bad+=LAW_MAX(a,b)!=(a>b?a:b);
  printf("MAX   all 2^32 pairs of 16-bit numbers, %lld wrong\n",bad); all+=bad;
  return all!=0; }
