#!/usr/bin/env python3
"""Writable and forwarded array parameters: differential correctness, not timing."""
import pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 def build(src):
  (p/'a.ax').write_text(src)
  return subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'a.ax'),str(p/'a')],capture_output=True)
 ax='''fn bump(a: [u32; 3], b: [u32; 3]) -> u32 { a[1] = a[1] + 5; b[2] = a[1]; return b[1]; }
fn forward(a: [u32; 3], b: [u32; 3]) -> u32 { return bump(b,a); }
fn setf(x: f64, a: [f64; 2]) -> f64 { a[1] = a[0] + x; return a[1]; }
fn fw(a: [f64; 2], x: f64) -> f64 { return setf(x,a); }
fn nested(a: [u32; 3]) -> u32 { a[0] = bump(a,a); return a[0]; }
let a: [u32; 3]; let b: [u32; 3]; let f: [f64; 2];
a[1] = 7; b[1] = 20; f[0] = 1.5;
print forward(a,b); print a[2]; print b[1]; print nested(a); print a[0]; print a[2]; print_bits fw(f,2.0); print_bits f[1];
'''
 c='''#include <stdio.h>
#include <stdint.h>
#include <string.h>
static void bits(double x){uint64_t b;memcpy(&b,&x,8);printf("0x%016llx\\n",(unsigned long long)b);}
static unsigned bump(unsigned *a,unsigned *b){a[1]+=5;b[2]=a[1];return b[1];}
static unsigned forward(unsigned *a,unsigned *b){return bump(b,a);}
static double setf(double x,double *a){a[1]=a[0]+x;return a[1];}
static double fw(double *a,double x){return setf(x,a);}
static unsigned nested(unsigned *a){a[0]=bump(a,a);return a[0];}
int main(void){unsigned a[]={0,7,0},b[]={0,20,0};double f[]={1.5,0};printf("%u\\n",forward(a,b));printf("%u\\n%u\\n",a[2],b[1]);printf("%u\\n",nested(a));printf("%u\\n%u\\n",a[0],a[2]);bits(fw(f,2));bits(f[1]);}
'''
 r=build(ax);assert r.returncode==0,r.stderr
 actual=subprocess.check_output([str(p/'a')]);(p/'c.c').write_text(c)
 for cc in ('gcc','clang'):
  subprocess.run([cc,'-O3',str(p/'c.c'),'-o',str(p/'c')],check=True)
  assert actual==subprocess.check_output([str(p/'c')]),(cc,actual)
 for bad in ('fn g(a: [u32; 2]) -> u32 { return f(a); }','fn g(a: [f64; 3]) -> u32 { return f(a); }','fn g(a: u32) -> u32 { return f(a); }','fn g(a: [u32; 3]) -> u32 { a[0] = 1.5; return 0; }','fn g(a: [u32; 3]) -> u32 { a[1.0] = 1; return 0; }'):
  assert build('fn f(a: [u32; 3]) -> u32 { return a[0]; } '+bad).returncode!=0
 assert build('fn f(a: [u32; 3]) -> u32 { a[3] = 1; return 0; } let a: [u32; 3]; print f(a);').returncode==0
 assert subprocess.run([str(p/'a')],capture_output=True).returncode!=0
print('PASS: 2 GCC/Clang bytewise comparisons (8 outputs each), 5 compile rejections, 1 runtime bounds rejection')
