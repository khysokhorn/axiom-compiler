#!/usr/bin/env python3
"""Custom correctness checks for nested if/else in functions; not benchmarks."""
import pathlib,random,subprocess,tempfile
root=pathlib.Path(__file__).resolve().parent
rng=random.Random(20261113)
checks=0
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 for i in range(60):
  n=rng.randrange(0,45); threshold=rng.randrange(0,45); seed=rng.randrange(0,1000)
  ax=f'''fn calc(n: u32, threshold: u32) -> u32 {{
let j: u32 = 0;
let acc: u32 = {seed};
while j < n {{
 if j < threshold {{
  if j < 4 {{ acc = acc + 3; }} else {{ acc = acc + 5; }}
 }} else {{
  acc = acc + 7;
 }}
 j = j + 1;
}}
return acc;
}}
print calc({n}, {threshold});
'''
  c=f'''#include <stdint.h>
#include <stdio.h>
uint32_t calc(uint32_t n,uint32_t threshold){{uint32_t j=0,acc={seed}u;while(j<n){{if(j<threshold){{if(j<4){{acc=acc+3;}}else{{acc=acc+5;}}}}else{{acc=acc+7;}}j=j+1;}}return acc;}}
int main(void){{printf("%u\\n",calc({n}u,{threshold}u));}}
'''
  (p/'a.ax').write_text(ax);(p/'a.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'a.ax'),str(p/'a')],check=True,capture_output=True)
  got=subprocess.check_output([str(p/'a')],timeout=3)
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-std=c11','-O3',str(p/'a.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   assert got==subprocess.check_output([str(p/'ref')],timeout=3),(i,cc,got)
   checks+=1
 for bad in [
  'fn f() -> u32 { let x: u32 = 0; if 1.5 { x = 1; } return x; } print f();',
  'fn f() -> u32 { let x: u32 = 0; if 1 { x = 1.5; } return x; } print f();',
  'fn f() -> u32 { let x: u32 = 0; if 1 { y = 1; } return x; } print f();',
  'fn f() -> u32 { let x: u32 = 0; if 1 { return 1.5; } return x; } print f();',
 ]:
  (p/'bad.ax').write_text(bad)
  r=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'bad.ax'),str(p/'bad')],capture_output=True)
  assert r.returncode!=0,(bad,r.stderr)
  checks+=1
print(f'PASS: {checks} checks (120 GCC/Clang -O3 comparisons; 4 invalid-program rejections)')
