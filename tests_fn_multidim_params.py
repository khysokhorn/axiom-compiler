#!/usr/bin/env python3
"""Rank-2/3 parameter correctness; not a performance benchmark."""
import pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 def build(src):
  (p/'a.ax').write_text(src)
  return subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'a.ax'),str(p/'a')],capture_output=True)
 ax='''fn idx(x: u32) -> u32 { return x; }
fn mutate(a: [u32; 2; 3], b: [u32; 2; 3]) -> u32 { a[idx(1)][idx(2)] = b[0][1] + 7; return b[1][2]; }
fn forward(a: [u32; 2; 3]) -> u32 { return mutate(a,a); }
fn cube(a: [f64; 2; 3; 4], x: f64) -> f64 { a[idx(1)][idx(2)][idx(3)] = a[0][1][2] + x; return a[1][2][3]; }
let a: [u32; 2; 3]; let b: [f64; 2; 3; 4]; a[0][1] = 9; b[0][1][2] = 1.25;
print forward(a); print a[1][2]; print_bits cube(b,2.5); print_bits b[1][2][3];
'''
 c='''#include <stdio.h>
#include <stdint.h>
#include <string.h>
static void bits(double x){uint64_t b;memcpy(&b,&x,8);printf("0x%016llx\\n",(unsigned long long)b);}
static unsigned idx(unsigned x){return x;}
static unsigned mutate(unsigned a[2][3],unsigned b[2][3]){a[idx(1)][idx(2)]=b[0][1]+7;return b[1][2];}
static unsigned forward(unsigned a[2][3]){return mutate(a,a);}
static double cube(double a[2][3][4],double x){a[idx(1)][idx(2)][idx(3)]=a[0][1][2]+x;return a[1][2][3];}
int main(void){unsigned a[2][3]={{0}};double b[2][3][4]={0};a[0][1]=9;b[0][1][2]=1.25;printf("%u\\n",forward(a));printf("%u\\n",a[1][2]);bits(cube(b,2.5));bits(b[1][2][3]);}
'''
 r=build(ax);assert r.returncode==0,r.stderr
 actual=subprocess.check_output([str(p/'a')]);(p/'c.c').write_text(c)
 for cc in ('gcc','clang'):
  subprocess.run([cc,'-O3',str(p/'c.c'),'-o',str(p/'c')],check=True)
  assert actual==subprocess.check_output([str(p/'c')]),(cc,actual)
 prefix='fn f(a: [u32; 2; 3]) -> u32 { return a[0][0]; } '
 for bad in ('let a: [u32; 3; 2]; print f(a);','let a: [u32; 6]; print f(a);','fn g(a: [u32; 3; 2]) -> u32 { return f(a); }','fn g(a: [u32; 2; 3]) -> u32 { return a[0]; }','fn g(a: [u32; 2; 3]) -> u32 { a[0][0][0] = 1; return 0; }','fn g(a: [u32; 0; 3]) -> u32 { return 0; }','fn g(a: [f64; 1024; 3]) -> u32 { return 0; }','fn g(a: [u32; 1; 1; 1; 1]) -> u32 { return 0; }'):
  assert build(prefix+bad).returncode!=0,bad
 for access in ('return a[2][0];','return a[0][3];','a[2][0] = 1; return 0;','a[0][3] = 1; return 0;'):
  r=build('fn f(a: [u32; 2; 3]) -> u32 { '+access+' } let a: [u32; 2; 3]; print f(a);');assert r.returncode==0,r.stderr
  assert subprocess.run([str(p/'a')],capture_output=True).returncode!=0,access
print('PASS: 2 bytewise GCC/Clang comparisons (4 outputs each), 8 compile rejections, 4 runtime bounds rejections')
