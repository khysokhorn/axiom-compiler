#!/usr/bin/env python3
"""Correctness-only f64 differential tests against GCC and Clang (not benchmarks)."""
from pathlib import Path
import random, subprocess, tempfile
ROOT=Path(__file__).resolve().parent
POLICY=ROOT/'supervisor.policy'
RNG=random.Random(20261101)
PASS=0

def run(cmd, **kwargs):
    return subprocess.run(cmd, text=True, capture_output=True, timeout=20, **kwargs)

with tempfile.TemporaryDirectory(prefix='axiom-f64-') as t:
    d=Path(t)
    ax=d/'case.ax'; binary=d/'case.ax.elf'; cfile=d/'reference.c'; exe=d/'reference.elf'
    def compile_axiom(src, valid=True):
        ax.write_text(src)
        r=run([str(ROOT/'axiomc'),'--policy',str(POLICY),str(ax),str(binary)])
        if valid and r.returncode: raise AssertionError(f'axiomc failed: {r.stderr}\n{src}')
        if not valid and not r.returncode: raise AssertionError(f'axiomc accepted invalid source: {src}')
    def check(src, ref):
        global PASS
        compile_axiom(src)
        a=run([str(binary)])
        if a.returncode: raise AssertionError(f'Axiom execution failed: {a}\n{src}')
        cfile.write_text('#include <stdint.h>\n#include <stdio.h>\nint main(void){\n'+ref+'\nreturn 0;\n}\n')
        for cc in ('gcc','clang'):
            r=run([cc,'-std=c11','-O3','-fno-fast-math',str(cfile),'-o',str(exe)])
            if r.returncode: raise AssertionError(f'{cc} failed: {r.stderr}')
            b=run([str(exe)])
            if b.returncode or b.stdout!=a.stdout:
                raise AssertionError(f'{cc} mismatch: axiom={a.stdout!r}, C={b.stdout!r}\n{src}')
        PASS+=1
    for trial in range(120):
        def value():
            n=RNG.randint(-5000,5000)
            # All are exact binary fractions; allow negatives and signed zero.
            return f'{n/16:.4f}'
        a,b,c=value(),value(),value()
        if float(b)==0.0:b='0.0625'
        delta=value()
        loops=RNG.randint(0,15)
        axsrc=f'''let a: f64 = {a};
let b: f64 = {b};
let c: f64 = {c};
let d: f64 = ((a + b) * (b - c)) / 2.0;
let e: f64 = -d + (a / b);
let first: u32 = d < e;
let second: u32 = (a + c) < (b * 1.5);
print first;
print second;
let i: u32 = 0;
let limit: u32 = {loops};
while i < limit {{ d = d + {delta}; i = i + 1; }}
print d < e;
print (d < e) + (e < d);
'''
        csrc=f'''double a={a},b={b},c={c};
double d=((a+b)*(b-c))/2.0;
double e=-d+(a/b);
uint32_t first=d<e;
uint32_t second=(a+c)<(b*1.5);
printf("%u\\n%u\\n",first,second);
uint32_t i=0,limit={loops};
while(i<limit){{d=d+{delta};i=i+1;}}
printf("%u\\n%u\\n",(unsigned)(d<e),(unsigned)((d<e)+(e<d)));
'''
        check(axsrc,csrc)
    # Nested f64 expression and mixed u32 expression after comparison.
    check('''let a: f64 = 0.0;
let b: f64 = 1.0;
let nan: f64 = a / a;
let inf: f64 = b / a;
print nan < inf;
print inf < nan;
print -0.0 < 0.0;
print (-2.0 + 3.0) < 2.0;
print (1.0 < 2.0) + (3.0 < 2.0);
''', '''double a=0.0,b=1.0;
double nan=a/a,inf=b/a;
printf("%u\\n%u\\n%u\\n%u\\n%u\\n",(unsigned)(nan<inf),(unsigned)(inf<nan),(unsigned)(-0.0<0.0),(unsigned)((-2.0+3.0)<2.0),(unsigned)((1.0<2.0)+(3.0<2.0)));
''')
    # Stack-backed f64 variables intermixed with scalar and array variables.
    check('''let a: [u32; 4];
let p: u32 = 1;
let x: f64 = 1.25;
let q: u32 = 2;
let y: f64 = -2.5;
let r: u32 = 3;
let z: f64 = x * y + 3.5;
let s: u32 = 4;
let t: u32 = 5;
let u: u32 = 6;
let v: u32 = 7;
a[2] = 91;
print z < 1.0;
print a[2] + p + q + r + s + t + u + v;
''', '''uint32_t a[4]={0};uint32_t p=1,q=2,r=3,s=4,t=5,u=6,v=7;
double x=1.25,y=-2.5,z=x*y+3.5;
a[2]=91;
printf("%u\\n%u\\n",(unsigned)(z<1.0),a[2]+p+q+r+s+t+u+v);
''')
    check('''let x: f64 = -1.0;
let i: u32 = 0;
while x < 1.0 { x = x + 0.25; i = i + 1; }
print i;
print x < 1.0;
''', '''double x=-1.0;uint32_t i=0;
while(x<1.0){x=x+0.25;i=i+1;}
printf("%u\\n%u\\n",i,(unsigned)(x<1.0));
''')
    invalid=[
      'let x: f64 = 1;',
      'let x: u32 = 1.0;',
      'let x: f64 = 1.0 + 2;',
      'let x: u32 = 1.0 ^ 2.0;',
      'let x: f64 = 1.0 << 2.0;',
      'let x: u32 = 2 * 3;',
      'let x: u32 = 2 - 3;',
      'let x: f64 = 1.0; print x;',
      'let x: f64 = 1.0; while x { print 1; }',
      'let x: [u32; 4]; print x[1.0];',
      'let x: [u32; 4]; x[0] = 1.0;',
      'let x: f64 = 1.0; x = 1;',
      'let x: u32 = -1;',
      'let x: f64 = 1e400;',
    ]
    for bad in invalid:
        compile_axiom(bad,False);PASS+=1
print(f'PASS: {PASS} new f64 correctness/rejection cases (each valid case checked against GCC and Clang)')
