#!/usr/bin/env python3
"""Differential correctness tests for typed early returns (not performance tests)."""
import pathlib, random, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent
rng=random.Random(20261116)
checks=0
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 for i in range(40):
  n=rng.randrange(0,30); a=rng.randrange(0,30); b=rng.randrange(0,30)
  ax=f'''fn f(n: u32, threshold: u32) -> u32 {{
let i: u32 = 0;
let total: u32 = 0;
while i < n {{
 if i < threshold {{
  if i < {b} {{ return total + {a}; }}
 }} else {{ return total + 100; }}
 total = total + i;
 i = i + 1;
}}
return total;
}}
print f({n}, {a});
'''
  c=f'''#include <stdint.h>\n#include <stdio.h>\nuint32_t f(uint32_t n,uint32_t threshold){{uint32_t i=0,total=0;while(i<n){{if(i<threshold){{if(i<{b}u){{return total+{a}u;}}}}else{{return total+100u;}}total+=i;i++;}}return total;}}\nint main(void){{printf("%u\\n",f({n}u,{a}u));}}\n'''
  (p/'a.ax').write_text(ax);(p/'a.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'a.ax'),str(p/'a')],check=True,capture_output=True)
  got=subprocess.check_output([str(p/'a')],timeout=3)
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-std=c11','-O3',str(p/'a.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   assert got==subprocess.check_output([str(p/'ref')],timeout=3),(i,cc,got)
   checks+=1
 for bad in [
  'fn f() -> u32 { if 1 { return 1.5; } return 1; } print f();',
  'fn f() -> f64 { if 1 { return 1; } return 1.5; } print_bits f();',
  'fn f() -> u32 { while 1 { return 1.5; } return 0; } print f();',
 ]:
  (p/'bad.ax').write_text(bad)
  r=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'bad.ax'),str(p/'bad')],capture_output=True)
  assert r.returncode!=0,(bad,r.stderr)
  checks+=1
print(f'PASS {checks}: 80 GCC/Clang -O3 output comparisons; 3 invalid-program rejections')
