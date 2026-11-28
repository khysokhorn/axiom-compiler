#!/usr/bin/env python3
"""Correctness-only bounded f64 array tests; not performance benchmarks."""
from pathlib import Path
import random, subprocess, tempfile
ROOT=Path(__file__).resolve().parent
rng=random.Random(0xF6401101)
count=0
with tempfile.TemporaryDirectory(prefix='axiom-f64-array-') as t:
    d=Path(t); ax=d/'case.ax'; out=d/'case'; c=d/'case.c'; ref=d/'ref'
    def run(args):return subprocess.run(args,capture_output=True,text=True,timeout=30)
    def build(src,ok=True):
        ax.write_text(src)
        r=run([str(ROOT/'axiomc'),'--policy',str(ROOT/'supervisor.policy'),str(ax),str(out)])
        if (r.returncode==0)!=ok:raise AssertionError((src,r.stderr))
    for case in range(100):
        n=rng.randrange(1,65)
        val=rng.randrange(-50,50)/8
        v=f'{val:.3f}'
        bias=f'{rng.randrange(-100,100)/16:.4f}'
        limit=f'{rng.randrange(-100,100)/4:.2f}'
        src=f'''let a: [f64; {n}];
let b: [f64; {n}];
let i: u32 = 0;
let limit: u32 = {n};
while i < limit {{
 a[i] = {v};
 b[i] = a[i] * 2.0 + {bias};
 i = i + 1;
}}
let sum: f64 = 0.0;
let j: u32 = 0;
while j < limit {{ sum = sum + b[j]; j = j + 1; }}
print sum < {limit};
print a[0] < b[{n-1}];
print b[{n-1}] < 1000.0;
'''
        reference=f'''#include <stdint.h>
#include <stdio.h>
int main(void){{
 double a[{n}]={{0}},b[{n}]={{0}};
 uint32_t i=0,lim={n};
 while(i<lim){{a[i]={v};b[i]=a[i]*2.0+{bias};i=i+1;}}
 double sum=0.0;uint32_t j=0;
 while(j<lim){{sum=sum+b[j];j=j+1;}}
 printf("%u\\n%u\\n%u\\n",(unsigned)(sum<{limit}),
  (unsigned)(a[0]<b[{n-1}]),(unsigned)(b[{n-1}]<1000.0));
 return 0;}}
'''
        build(src)
        actual=run([str(out)])
        assert actual.returncode==0,(case,actual)
        c.write_text(reference)
        for cc in ('gcc','clang'):
            comp=run([cc,'-std=c11','-O3','-fno-fast-math',str(c),'-o',str(ref)])
            assert comp.returncode==0,(case,cc,comp.stderr)
            result=run([str(ref)])
            assert result.returncode==0 and result.stdout==actual.stdout,(case,cc,actual.stdout,result.stdout)
        count+=1
    # Bounds checks for f64 loads/stores and zero initialization.
    for src,expected in [
        ('let a: [f64; 4]; print a[0] < 0.5;','1\n'),
        ('let a: [f64; 4]; a[3] = -0.5; print a[3] < 0.0;','1\n'),
        ('let a: [f64; 4]; let b: [u32; 4]; b[2]=7; a[3]=3.0; print a[3] < 4.0; print b[2];','1\n7\n'),
        ('let a: [f64; 1024]; a[1023]=3.0; print a[1023] < 4.0;','1\n'),
    ]:
        build(src);r=run([str(out)]);assert r.returncode==0 and r.stdout==expected,(src,r);count+=1
    for src in [
        'let a: [f64; 2]; print a[2] < 1.0;',
        'let a: [f64; 2]; a[2] = 1.0;',
        'let a: [f64; 2]; a[4294967295] = 1.0;',
        'let a: [f64; 2]; let i: u32 = 3; print a[i] < 1.0;',
    ]:
        build(src);r=run([str(out)]);assert r.returncode==3,(src,r);count+=1
    for src in [
        'let a: [f64; 0];',
        'let a: [f64; 1025];',
        'let a: [f64; 4]; a[1] = 1;',
        'let a: [u32; 4]; a[1] = 1.0;',
        'let a: [f64; 4]; print a[0];',
        'let a: [f64; 1024]; let b: [f64; 1024]; let c: [f64; 1024];',
    ]:
        build(src,False);count+=1
print(f'PASS: {count} f64 array correctness and rejection cases; 100 matched against GCC and Clang')
