#!/usr/bin/env python3
"""Function-local while differential verification, no performance claims."""
import pathlib,random,subprocess,tempfile
root=pathlib.Path(__file__).resolve().parent
rng=random.Random(20261112)
checks=0
with tempfile.TemporaryDirectory() as tmp:
 p=pathlib.Path(tmp)
 def run(ax,c):
  global checks
  (p/'case.ax').write_text(ax)
  (p/'case.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'case.ax'),str(p/'ax')],check=True,capture_output=True)
  got=subprocess.check_output([str(p/'ax')],timeout=3)
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-std=c11','-O3',str(p/'case.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   assert got==subprocess.check_output([str(p/'ref')],timeout=3),(cc,ax,got)
   checks+=1
 for i in range(35):
  n=rng.randrange(0,80);k=rng.randrange(0,80);seed=rng.randrange(0,10000)
  ax=f'''fn f(n: u32, k: u32) -> u32 {{
let i: u32 = 0;
let j: u32 = 0;
let acc: u32 = {seed};
while i < n {{
  j = 0;
  while j < k {{
    acc = acc + i + j;
    j = j + 1;
  }}
  i = i + 1;
}}
return acc;
}}
print f({n}, {k});
'''
  c=f'''#include <stdio.h>\n#include <stdint.h>\nuint32_t f(uint32_t n,uint32_t k){{uint32_t i=0,j=0,acc={seed}u;while(i<n){{j=0;while(j<k){{acc=acc+i+j;j=j+1;}}i=i+1;}}return acc;}}int main(void){{printf("%u\\n",f({n}u,{k}u));}}'''
  run(ax,c)
 for i in range(15):
  n=rng.randrange(0,50);a=rng.randrange(0,200)
  ax=f'''fn f(n: u32) -> f64 {{
let i: u32 = 0;
let x: f64 = {a}.0;
while i < n {{
x = x + 1.5;
i = i + 1;
}}
return x;
}}
print_bits f({n});
'''
  c=f'''#include <stdint.h>\n#include <stdio.h>\n#include <string.h>\ndouble f(uint32_t n){{uint32_t i=0;double x={a}.0;while(i<n){{x=x+1.5;i=i+1;}}return x;}}int main(void){{double x=f({n}u);uint64_t bits;memcpy(&bits,&x,8);printf("0x%016llx\\n",(unsigned long long)bits);}}'''
  run(ax,c)
 for bad in [
  'fn f() -> u32 { let i: u32 = 0; while 1.5 { i = i + 1; } return i; } print f();',
  'fn f() -> u32 { let i: u32 = 0; while i < 2 { z = 1; } return i; } print f();',
  'fn f() -> u32 { let i: u32 = 0; while i < 2 { i = 1.5; } return i; } print f();',
  'fn f() -> u32 { let i: u32 = 0; while i < 2 { i = i + 1; return 1.5; } return i; } print f();',
 ]:
  (p/'bad.ax').write_text(bad)
  res=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'bad.ax'),str(p/'bad')],capture_output=True)
  assert res.returncode!=0,(bad,res.stderr)
  checks+=1
print(f'PASS: {checks} checks (100 optimized GCC/Clang output comparisons, 4 rejections)')
