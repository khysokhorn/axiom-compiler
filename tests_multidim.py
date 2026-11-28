#!/usr/bin/env python3
"""Correctness tests for row-major 2D/3D arrays, NOT benchmark workloads.

Each valid randomized case is checked against independently compiled GCC and
Clang C programs. C programs are test oracles, not official PolyBench sources.
"""
from pathlib import Path
import random
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parent
rng=random.Random(0xA7102026)
passed=0
parity=0

def run(argv):
    return subprocess.run(argv,capture_output=True,text=True,timeout=20)

with tempfile.TemporaryDirectory(prefix='axiom-multidim-') as tmp:
    d=Path(tmp)
    ax=d/'test.ax'; output=d/'test'; c=d/'test.c'; ref=d/'ref'
    def compile_ax(src,ok=True):
        ax.write_text(src)
        r=run([str(ROOT/'axiomc'),'--policy',str(ROOT/'supervisor.policy'),str(ax),str(output)])
        assert (r.returncode==0)==ok,('axiom compile',src,r.stderr)
    def check_pair(src,reference):
        global passed,parity
        compile_ax(src)
        a=run([str(output)])
        assert a.returncode==0,('axiom runtime',src,a)
        c.write_text(reference)
        for cc in ('gcc','clang'):
            r=run([cc,'-std=c11','-O3','-fno-fast-math',str(c),'-o',str(ref)])
            assert r.returncode==0,('C compile',cc,r.stderr)
            b=run([str(ref)])
            assert b.returncode==0 and a.stdout==b.stdout,('parity',cc,src,a.stdout,b.stdout)
            parity+=1
        passed+=1
    # 2D f64 matrices: dynamic reads/writes, nested loops, zero initialization,
    # f64 arithmetic, and row-major positions at every corner.
    for _ in range(100):
        h=rng.randrange(1,9);w=rng.randrange(1,9)
        val=rng.randrange(-50,50)/8
        inc=rng.randrange(1,10)/8
        value=f'{val:.4f}'; delta=f'{inc:.4f}'
        src=f'''let a: [f64; {h}; {w}];
let b: [f64; {h}; {w}];
let i: u32 = 0;
let h: u32 = {h};
let w: u32 = {w};
while i < h {{
 let j: u32 = 0;
 while j < w {{
  a[i][j] = {value};
  a[i][j] = a[i][j] + {delta};
  b[i][j] = a[i][j] * 2.0 - 0.5;
  j = j + 1;
 }}
 i = i + 1;
}}
let sum: f64 = 0.0;
let x: u32 = 0;
while x < h {{
 let y: u32 = 0;
 while y < w {{ sum = sum + b[x][y]; y = y + 1; }}
 x = x + 1;
}}
print sum < 500.0;
print b[0][0] < 1000.0;
print a[{h-1}][{w-1}] < b[{h-1}][{w-1}];
'''
        reference=f'''#include <stdint.h>
#include <stdio.h>
int main(void){{
 double a[{h}][{w}]={{0}},b[{h}][{w}]={{0}};
 uint32_t i=0,h={h},w={w};
 while(i<h){{uint32_t j=0;while(j<w){{
 a[i][j]={value};a[i][j]=a[i][j]+{delta};
 b[i][j]=a[i][j]*2.0-0.5;j=j+1;}}i=i+1;}}
 double sum=0.0;uint32_t x=0;
 while(x<h){{uint32_t y=0;while(y<w){{sum=sum+b[x][y];y=y+1;}}x=x+1;}}
 printf("%u\\n%u\\n%u\\n",(unsigned)(sum<500.0),
 (unsigned)(b[0][0]<1000.0),(unsigned)(a[{h-1}][{w-1}]<b[{h-1}][{w-1}]));
 return 0;}}
'''
        check_pair(src,reference)
    # 3D f64 tensors: three independent indices and stride calculation.
    for _ in range(55):
        a=rng.randrange(1,6);b=rng.randrange(1,6);c_dim=rng.randrange(1,6)
        v=rng.randrange(-32,32)/8
        value=f'{v:.4f}'
        src=f'''let tensor: [f64; {a}; {b}; {c_dim}];
let x: u32 = 0;
let ax: u32 = {a};
let by: u32 = {b};
let cz: u32 = {c_dim};
while x < ax {{
 let y: u32 = 0;
 while y < by {{
  let z: u32 = 0;
  while z < cz {{ tensor[x][y][z] = {value}; z = z + 1; }}
  y = y + 1;
 }}
 x = x + 1;
}}
let sum: f64 = 0.0;
let i: u32 = 0;
while i < ax {{
 let j: u32 = 0;
 while j < by {{
  let k: u32 = 0;
  while k < cz {{ sum = sum + tensor[i][j][k]; k = k + 1; }}
  j = j + 1;
 }}
 i = i + 1;
}}
print sum < 500.0;
print tensor[0][0][0] < tensor[{a-1}][{b-1}][{c_dim-1}] + 1.0;
'''
        reference=f'''#include <stdint.h>
#include <stdio.h>
int main(void){{
 double tensor[{a}][{b}][{c_dim}]={{0}};
 uint32_t x=0,ax={a},by={b},cz={c_dim};
 while(x<ax){{uint32_t y=0;while(y<by){{uint32_t z=0;
 while(z<cz){{tensor[x][y][z]={value};z=z+1;}}y=y+1;}}x=x+1;}}
 double sum=0.0;uint32_t i=0;
 while(i<ax){{uint32_t j=0;while(j<by){{uint32_t k=0;
 while(k<cz){{sum=sum+tensor[i][j][k];k=k+1;}}j=j+1;}}i=i+1;}}
 printf("%u\\n%u\\n",(unsigned)(sum<500.0),
 (unsigned)(tensor[0][0][0]<tensor[{a-1}][{b-1}][{c_dim-1}]+1.0));
 return 0;}}
'''
        check_pair(src,reference)
    # 2D u32 arrays and nested array subscripts: ensure register/spill safety.
    for _ in range(35):
        n=rng.randrange(2,9)
        i=rng.randrange(n);j=rng.randrange(n)
        src=f'''let a: [u32; {n}; {n}];
let indices: [u32; 2];
indices[0] = {i}; indices[1] = {j};
a[indices[0]][indices[1]] = 99;
print a[{i}][{j}];
print a[indices[0]][indices[1]];
print a[{(i+1)%n}][{j}];
'''
        reference=f'''#include <stdint.h>
#include <stdio.h>
int main(void){{uint32_t a[{n}][{n}]={{0}},indices[2]={{0}};
 indices[0]={i};indices[1]={j};a[indices[0]][indices[1]]=99;
 printf("%u\\n%u\\n%u\\n",a[{i}][{j}],a[indices[0]][indices[1]],a[{(i+1)%n}][{j}]);return 0;}}
'''
        check_pair(src,reference)
    # Important: reject per-axis OOB even when flattened index might be in range.
    for src in [
        'let a: [f64; 2; 3]; print a[0][3] < 1.0;',
        'let a: [f64; 2; 3]; print a[2][0] < 1.0;',
        'let a: [f64; 2; 3]; a[0][3] = 1.0;',
        'let a: [f64; 2; 3]; a[2][0] = 1.0;',
        'let a: [f64; 2; 3]; a[4294967295][0] = 1.0;',
        'let a: [f64; 2; 3]; a[0][4294967295] = 1.0;',
        'let a: [f64; 2; 2; 2]; print a[0][2][0] < 1.0;',
        'let a: [f64; 2; 2; 2]; a[0][0][2] = 1.0;',
        'let a: [f64; 2; 2; 2]; a[2][0][0] = 1.0;',
    ]:
        compile_ax(src)
        r=run([str(output)])
        assert r.returncode==3,('bounds',src,r.returncode,r.stdout,r.stderr)
        passed+=1
    for src in [
        'let a: [f64; 0; 2];',
        'let a: [f64; 2; 0];',
        'let a: [f64; 2; 1025];',
        'let a: [f64; 1025; 2];',
        'let a: [f64; 1024; 1024];',
        'let a: [f64; 2; 2; 2; 2];',
        'let a: [f64; 2; 3]; print a[0] < 1.0;',
        'let a: [f64; 2; 3]; print a[0][1][0] < 1.0;',
        'let a: [f64; 2; 3]; a[0] = 1.0;',
        'let a: [f64; 2; 3]; a[0][0][0] = 1.0;',
        'let a: [f64; 2; 3]; a[0][0] = 1;',
        'let a: [f64; 2; 3]; a[0][0] = 1.0; print a[0][0];',
        'let a: [f64; 2; 3]; let i: f64 = 0.0; a[i][0] = 1.0;',
        'let a: [f64; 2; 3]; let i: f64 = 0.0; print a[0][i] < 1.0;',
    ]:
        compile_ax(src,False)
        passed+=1
    # Test zero initialization, mixed rank and max allocation at runtime.
    for src,expected in [
        ('let a: [f64; 2; 3]; print a[1][2] < 0.5;','1\n'),
        ('let a: [f64; 2; 3; 4]; a[1][2][3] = 3.0; print a[1][2][3] < 4.0;','1\n'),
        ('let a: [f64; 32; 64]; a[31][63] = 3.0; print a[31][63] < 4.0;','1\n'),
        ('let a: [u32; 64; 64]; a[63][63] = 123; print a[63][63];','123\n'),
        ('let a: [u32; 2; 3]; let b: [f64; 3; 2]; a[1][2] = 7; b[2][1] = 2.0; print a[1][2]; print b[2][1] < 3.0;','7\n1\n'),
    ]:
        compile_ax(src)
        r=run([str(output)])
        assert r.returncode==0 and r.stdout==expected,('runtime',src,r.returncode,r.stdout)
        passed+=1

print(f'PASS: {passed} multidimensional array cases; {parity} GCC/Clang output comparisons')
