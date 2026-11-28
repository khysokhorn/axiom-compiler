#!/usr/bin/env python3
"""Function-local native stdout correctness, not a performance benchmark."""
from pathlib import Path
import random, subprocess, tempfile
root=Path(__file__).resolve().parent
rng=random.Random(20261117)
checks=0
with tempfile.TemporaryDirectory() as temp:
 d=Path(temp)
 for i in range(32):
  n=rng.randrange(1,16); increment=rng.randrange(1,9); base=rng.randrange(1,100)
  ax=f'''fn f(n: u32, inc: u32) -> u32 {{
let i: u32 = 0;
let x: u32 = {base};
while i < n {{
 if i < 3 {{ print x; }} else {{ print_bits f64(x) + 0.5; }}
 x = x + inc;
 i = i + 1;
}}
return x;
}}
print f({n}, {increment});
'''
  c=f'''#include <stdio.h>\n#include <stdint.h>\n#include <string.h>\nuint32_t f(uint32_t n,uint32_t inc){{uint32_t i=0,x={base};while(i<n){{if(i<3)printf("%u\\n",x);else{{double v=(double)x+0.5;uint64_t bits;memcpy(&bits,&v,8);printf("0x%016llx\\n",(unsigned long long)bits);}}x+=inc;i++;}}return x;}}\nint main(void){{printf("%u\\n",f({n},{increment}));}}\n'''
  (d/'p.ax').write_text(ax);(d/'p.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(d/'p.ax'),str(d/'ax')],check=True,capture_output=True)
  actual=subprocess.check_output([str(d/'ax')],timeout=5)
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-std=c11','-O3',str(d/'p.c'),'-o',str(d/'ref')],check=True,capture_output=True)
   expected=subprocess.check_output([str(d/'ref')],timeout=5)
   assert actual==expected,(i,cc,actual,expected)
   checks+=1
 for bad in ['fn f() -> u32 { print 1.0; return 0; } print f();',
             'fn f() -> u32 { print_bits 1; return 0; } print f();']:
  (d/'bad.ax').write_text(bad)
  result=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(d/'bad.ax'),str(d/'bad')],capture_output=True)
  assert result.returncode!=0,(bad,result.stderr)
  checks+=1
 (d/'deny.policy').write_text('allow argv\n')
 (d/'p.ax').write_text('fn f() -> u32 { print 3; return 0; } print f();')
 result=subprocess.run([str(root/'axiomc'),'--policy',str(d/'deny.policy'),str(d/'p.ax'),str(d/'deny')],capture_output=True)
 assert result.returncode!=0
 checks+=1
print(f'PASS {checks}: 64 GCC/Clang -O3 bytewise output comparisons and 3 rejection checks')
