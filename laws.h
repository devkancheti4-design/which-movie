#ifndef LAWS_H
#define LAWS_H
#include <stdint.h>
/* Every decision the finder makes. Machine-authored: found by integer program synthesis, not written by hand,
   and proven against a plain definition by check_laws.c. No branches, no tables, no number fitted on anyone's humming.
   FOLD  the distance between two notes on a circle of 64 steps to the octave, so the octave never matters
   PLUS  keep it if it is positive, else 0
   MAX   the larger of two
   FAIR  what one look is worth: +87 for the same note, down to -9 from a semitone away.
         Over a whole octave it adds to exactly 0, so a random note is worth nothing
   WIN   "sure" only when the lead is at least twice the spread of the songs behind it */
#define LW static inline int32_t
LW LAW_FOLD(int32_t x){ return ((x & 31) - (x & 32)); }
LW LAW_PLUS(int32_t x){ return (x - (x & (x >> 31))); }
LW LAW_FAIR(int32_t x){ return ((-9) + ((((6 - (((x) ^ ((x) >> 31)) - ((x) >> 31)))) - (((6 - (((x) ^ ((x) >> 31)) - ((x) >> 31)))) & (((6 - (((x) ^ ((x) >> 31)) - ((x) >> 31)))) >> 31))) << 4)); }
LW LAW_WIN(int32_t x){ return (1 + ((((x) >> 16) - ((((x) << 16) >> 16) << 1)) >> 31)); }
LW LAW_MAX(int32_t a,int32_t b){ return (b + (((a - b)) - (((a - b)) & (((a - b)) >> 31)))); }
#endif
