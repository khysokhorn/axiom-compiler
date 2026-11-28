#!/usr/bin/env python3
"""Randomized else-if chain correctness against optimized C; not a benchmark."""
import pathlib, random, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent
rng=random.Random(20261114)
checks=0
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td)
 for k in range(40):
  n=rng.randrange(0,60); a=rng.randrange(0,60); b=rng.randrange(0,60)
  ax=f'''fn calc(n: u32, a: u32) -> u32 {{
let i: u32 = 0;
let sum: u32 = 0;
while i < n {{
 if i < a {{ sum = sum + 3; }} else if i < {b} {{ sum = sum + 5; }} else if i < 40 {{ sum = sum + 7; }} else {{ sum = sum + 11; }}
 i = i + 1;
}}
return sum;
}}
print calc({n}, {a});
'''
  c=f'''#include <stdint.h>
#include <stdio.h>
uint32_t calc(uint32_t n,uint32_t a){{uint32_t i=0,sum=0;while(i<n){{if(i<a)sum+=3;else if(i<{b})sum+=5;else if(i<40)sum+=7;else sum+=11;i++;}}return sum;}}
int main(void){{printf("%u\\n",calc({n},{a}));}}
'''
  (p/'a.ax').write_text(ax);(p/'a.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'a.ax'),str(p/'a')],check=True,capture_output=True)
  got=subprocess.check_output([str(p/'a')],timeout=3)
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-std=c11','-O3',str(p/'a.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   assert got==subprocess.check_output([str(p/'ref')],timeout=3),(k,cc,got)
   checks+=1
 for bad in ['fn f() -> u32 { let x: u32 = 0; if 0 { x = 1; } else if 1.5 { x = 2; } return x; } print f();',
             'fn f() -> u32 { let x: u32 = 0; if 0 { x = 1; } else if 1 { x = 1.5; } return x; } print f();']:
  (p/'bad.ax').write_text(bad)
  r=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'bad.ax'),str(p/'bad')],capture_output=True)
  assert r.returncode!=0,(bad,r.stderr)
  checks+=1
print(f'PASS: {checks} checks (80 GCC/Clang -O3 output comparisons, 2 invalid-program rejections)')
