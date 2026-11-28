#!/usr/bin/env python3
"""Differential correctness tests for nested break/continue; not a speed benchmark."""
import pathlib, random, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent
rng=random.Random(20261115)
checks=0
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td)
 for k in range(48):
  n=rng.randrange(1,60); limit=rng.randrange(1,30); cut=rng.randrange(1,limit+1); skip=rng.randrange(1,8)
  ax=f'''fn f(n: u32, lim: u32) -> u32 {{
let i: u32 = 0;
let j: u32 = 0;
let acc: u32 = 0;
while i < n {{
  i = i + 1;
  if i < {skip} {{ continue; }}
  j = 0;
  while j < lim {{
    j = j + 1;
    if {cut-1} < j {{ break; }}
    if j < 3 {{ continue; }}
    acc = acc + i + j;
  }}
  if {n//2} < i {{ break; }}
}}
return acc;
}}
print f({n}, {limit});
'''
  c=f'''#include <stdint.h>\n#include <stdio.h>\nuint32_t f(uint32_t n,uint32_t lim){{uint32_t i=0,j=0,acc=0;while(i<n){{i=i+1;if(i<{skip})continue;j=0;while(j<lim){{j=j+1;if(j=={cut})break;if(j<3)continue;acc=acc+i+j;}}if(i>{n//2})break;}}return acc;}}int main(void){{printf("%u\\n",f({n},{limit}));}}'''
  (p/'t.ax').write_text(ax);(p/'t.c').write_text(c)
  r=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'t.ax'),str(p/'ax')],capture_output=True); assert r.returncode==0,r.stderr.decode()
  got=subprocess.check_output([str(p/'ax')],timeout=3)
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-std=c11','-O3',str(p/'t.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   expected=subprocess.check_output([str(p/'ref')],timeout=3)
   assert got==expected,(k,cc,got,expected)
   checks+=1
 for bad in ['fn f() -> u32 { break; return 0; } print f();',
             'fn f() -> u32 { continue; return 0; } print f();',
             'fn f() -> u32 { let x: u32 = 0; while x < 1 { break } return x; } print f();']:
  (p/'bad.ax').write_text(bad)
  r=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'bad.ax'),str(p/'bad')],capture_output=True)
  assert r.returncode!=0,(bad,r.stderr)
  checks+=1
print(f'PASS: {checks} checks (96 GCC/Clang -O3 byte-output comparisons, 3 rejection checks)')
