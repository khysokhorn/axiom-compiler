#!/usr/bin/env python3
"""Fixed-size read-only array parameters: differential correctness, not timing."""
import pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 def build(src):
  (p/'a.ax').write_text(src)
  return subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'a.ax'),str(p/'a')],capture_output=True)
 ax='''fn sum(a: [u32; 3], n: u32) -> u32 { let i: u32 = 0; let s: u32 = 0; while i < n { s = s + a[i]; i = i + 1; } return s; }
fn mix(x: f64, a: [f64; 2]) -> f64 { return x + a[1]; }
fn pair(a: [u32; 3], b: [u32; 3]) -> u32 { return a[0] + b[2]; }
fn rev(n: u32, a: [u32; 3]) -> u32 { return a[n]; }
fn single(a: [f64; 2]) -> f64 { return a[0]; }
fn other(a: [f64; 2], x: f64) -> f64 { return a[1] * x; }
let a: [u32; 3]; let b: [u32; 3]; let f: [f64; 2];
a[0] = 7; a[1] = 11; a[2] = 13; b[2] = 19; f[0] = 1.5; f[1] = 2.5;
print sum(a, 3); print pair(a,b); print rev(1,a); print_bits mix(1.0,f); print_bits single(f); print_bits other(f,2.0);
'''
 c='''#include <stdio.h>
#include <stdint.h>
#include <string.h>
static void bits(double x){uint64_t b;memcpy(&b,&x,8);printf("0x%016llx\\n",(unsigned long long)b);}
static unsigned sum(unsigned *a,unsigned n){unsigned s=0;for(unsigned i=0;i<n;i++)s+=a[i];return s;}
static double mix(double x,double *a){return x+a[1];}
static unsigned pair(unsigned *a,unsigned *b){return a[0]+b[2];}
static unsigned rev(unsigned n,unsigned *a){return a[n];}
static double single(double *a){return a[0];}
static double other(double *a,double x){return a[1]*x;}
int main(void){unsigned a[]={7,11,13},b[]={0,0,19};double f[]={1.5,2.5};printf("%u\\n%u\\n%u\\n",sum(a,3),pair(a,b),rev(1,a));bits(mix(1,f));bits(single(f));bits(other(f,2));}
'''
 r=build(ax);assert r.returncode==0,r.stderr
 actual=subprocess.check_output([str(p/'a')]);(p/'c.c').write_text(c)
 for cc in ('gcc','clang'):
  subprocess.run([cc,'-O3',str(p/'c.c'),'-o',str(p/'c')],check=True)
  assert actual==subprocess.check_output([str(p/'c')]),(cc,actual)
 for bad in ('let a: [u32; 2]; print f(a);','let a: [f64; 3]; print f(a);','let a: u32 = 1; print f(a);','let a: [u32; 1; 3]; print f(a);'):
  assert build('fn f(a: [u32; 3]) -> u32 { return a[0]; } '+bad).returncode!=0
 assert build('fn f(a: [u32; 3]) -> u32 { return a[3]; } let a: [u32; 3]; print f(a);').returncode==0
 assert subprocess.run([str(p/'a')],capture_output=True).returncode!=0
print('PASS: 2 whole-program GCC/Clang parity comparisons (6 outputs each), 4 compile rejections, 1 runtime bounds rejection')
