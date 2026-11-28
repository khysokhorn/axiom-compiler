#!/usr/bin/env python3
"""Block-scoped local declarations; differential correctness, not timing."""
from pathlib import Path
import random, subprocess, tempfile
root=Path(__file__).resolve().parent
rng=random.Random(20261118)
checks=0
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 for k in range(24):
  n=rng.randrange(1,20); b=rng.randrange(1,100)
  ax=f'''fn f(n: u32) -> u32 {{
let sum: u32 = 0;
let i: u32 = 0;
while i < n {{
  let x: u32 = i + {b};
  if i < 4 {{
    let y: u32 = x + 2;
    sum = sum + y;
  }} else {{
    let y: u32 = x + 3;
    sum = sum + y;
  }}
  i = i + 1;
}}
return sum;
}}
print f({n});
'''
  c=f'''#include <stdint.h>\n#include <stdio.h>\nuint32_t f(uint32_t n){{uint32_t sum=0,i=0;while(i<n){{uint32_t x=i+{b};if(i<4){{uint32_t y=x+2;sum+=y;}}else{{uint32_t y=x+3;sum+=y;}}i++;}}return sum;}}\nint main(void){{printf("%u\\n",f({n}));}}\n'''
  (d/'a.ax').write_text(ax);(d/'a.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(d/'a.ax'),str(d/'a')],check=True,capture_output=True)
  got=subprocess.check_output([str(d/'a')],timeout=3)
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-O3',str(d/'a.c'),'-o',str(d/'ref')],check=True,capture_output=True)
   assert got==subprocess.check_output([str(d/'ref')],timeout=3)
   checks+=1
 for bad in ['fn f() -> u32 { if 1 { let x: u32 = 3; } x = 4; return 0; } print f();', 'fn f() -> u32 { let x: u32 = 1; if 1 { let x: u32 = 2; } return x; } print f();']:
  (d/'bad.ax').write_text(bad)
  p=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(d/'bad.ax'),str(d/'bad')],capture_output=True)
  assert p.returncode!=0
  checks+=1
print(f'PASS: {checks} block-local checks (48 GCC/Clang -O3 comparisons, 2 rejections)')
