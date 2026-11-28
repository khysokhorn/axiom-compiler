#!/usr/bin/env python3
"""Bounded independent GCC/Clang parity tests for immutable typed function locals."""
import pathlib, subprocess, tempfile, struct, random
root=pathlib.Path(__file__).resolve().parent
policy=root/'supervisor.policy'
rng=random.Random(20261110)
checks=0
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 for i in range(24):
  a=rng.randrange(0,100000); b=rng.randrange(0,100000)
  ax=f'''fn calc(a: u32, b: u32) -> u32 {{
 let x: u32 = a + {i};
 let y: u32 = x + x;
 let z: u32 = y + b;
 return z;
}}
print calc({a}, {b});
'''
  c=f'''#include <stdio.h>\n#include <stdint.h>\nstatic uint32_t calc(uint32_t a,uint32_t b){{uint32_t x=a+{i}u;uint32_t y=x+x;uint32_t z=y+b;return z;}}\nint main(void){{printf("%u\\n",calc({a}u,{b}u));}}\n'''
  (p/'case.ax').write_text(ax);(p/'case.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(policy),str(p/'case.ax'),str(p/'axiom')],check=True,capture_output=True)
  got=subprocess.check_output([str(p/'axiom')])
  for compiler in ('gcc','clang'):
   subprocess.run([compiler,'-O3',str(p/'case.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   assert got==subprocess.check_output([str(p/'ref')]),(i,compiler)
   checks+=1
 for i in range(12):
  a=rng.randrange(1,100);b=rng.randrange(1,100)
  ax=f'''fn calc(a: f64, b: f64) -> f64 {{
 let x: f64 = a + 1.5;
 let y: f64 = x * b;
 return y;
}}
print_bits calc({a}.0, {b}.0);
'''
  c=f'''#include <stdio.h>\n#include <stdint.h>\n#include <string.h>\nstatic double calc(double a,double b){{double x=a+1.5;double y=x*b;return y;}}\nint main(void){{double d=calc({a}.0,{b}.0);uint64_t u;memcpy(&u,&d,8);printf("0x%016llx\\n",(unsigned long long)u);}}\n'''
  (p/'case.ax').write_text(ax);(p/'case.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(policy),str(p/'case.ax'),str(p/'axiom')],check=True,capture_output=True)
  got=subprocess.check_output([str(p/'axiom')])
  for compiler in ('gcc','clang'):
   subprocess.run([compiler,'-O3',str(p/'case.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   assert got==subprocess.check_output([str(p/'ref')]),(i,compiler)
   checks+=1
 for source in [
  'fn f(a: u32) -> u32 { let a: u32 = 1; return a; } print f(2);',
  'fn f(a: u32) -> u32 { let x: f64 = a; return a; } print f(2);',
  'fn f(a: u32) -> u32 { let x: u32 = 1; let x: u32 = 2; return x; } print f(2);',
  'fn f(a: u32) -> u32 { let x: u32 = x; return x; } print f(2);',
 ]:
  (p/'case.ax').write_text(source)
  r=subprocess.run([str(root/'axiomc'),'--policy',str(policy),str(p/'case.ax'),str(p/'bad')],capture_output=True)
  assert r.returncode!=0,source
  checks+=1
print(f'PASS: {checks} new checks (72 GCC/Clang parity, 4 rejection)')
