#!/usr/bin/env python3
"""Bounded randomized GCC/Clang differential tests for function-local reassignment."""
import pathlib,subprocess,tempfile,random
root=pathlib.Path(__file__).resolve().parent
rng=random.Random(20261111)
checks=0
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td)
 for i in range(20):
  a=rng.randrange(100000);b=rng.randrange(100000)
  ax=f'''fn calc(a: u32, b: u32) -> u32 {{
 let x: u32 = a + {i};
 let y: u32 = x + b;
 x = y + x;
 y = x + y;
 return x + y;
}}
print calc({a}, {b});
'''
  c=f'''#include <stdio.h>\n#include <stdint.h>\nstatic uint32_t calc(uint32_t a,uint32_t b){{uint32_t x=a+{i}u;uint32_t y=x+b;x=y+x;y=x+y;return x+y;}}\nint main(void){{printf("%u\\n",calc({a}u,{b}u));}}\n'''
  (p/'case.ax').write_text(ax);(p/'case.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'case.ax'),str(p/'ax')],check=True,capture_output=True)
  actual=subprocess.check_output([str(p/'ax')])
  for compiler in ('gcc','clang'):
   subprocess.run([compiler,'-O3',str(p/'case.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   assert actual==subprocess.check_output([str(p/'ref')]),(i,compiler)
   checks+=1
 for i in range(12):
  a=rng.randrange(1,100);b=rng.randrange(1,100)
  ax=f'''fn calc(a: f64, b: f64) -> f64 {{
 let x: f64 = a + 1.5;
 let y: f64 = x * b;
 x = y + 2.0;
 y = x * 3.0;
 return y;
}}
print_bits calc({a}.0, {b}.0);
'''
  c=f'''#include <stdio.h>\n#include <stdint.h>\n#include <string.h>\nstatic double calc(double a,double b){{double x=a+1.5;double y=x*b;x=y+2.0;y=x*3.0;return y;}}\nint main(void){{double d=calc({a}.0,{b}.0);uint64_t bits;memcpy(&bits,&d,8);printf("0x%016llx\\n",(unsigned long long)bits);}}\n'''
  (p/'case.ax').write_text(ax);(p/'case.c').write_text(c)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'case.ax'),str(p/'ax')],check=True,capture_output=True)
  actual=subprocess.check_output([str(p/'ax')])
  for compiler in ('gcc','clang'):
   subprocess.run([compiler,'-O3',str(p/'case.c'),'-o',str(p/'ref')],check=True,capture_output=True)
   assert actual==subprocess.check_output([str(p/'ref')]),(i,compiler)
   checks+=1
 for source in [
  'fn f(a: u32) -> u32 { let x: u32 = a; x = 1.5; return x; } print f(2);',
  'fn f(a: u32) -> u32 { let x: u32 = a; a = 3; return x; } print f(2);',
  'fn f(a: u32) -> u32 { let x: u32 = a; z = 3; return x; } print f(2);',
 ]:
  (p/'case.ax').write_text(source)
  result=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'case.ax'),str(p/'bad')],capture_output=True)
  assert result.returncode!=0,source
  checks+=1
print(f'PASS: {checks} mutation checks (64 GCC/Clang parity, 3 rejections)')
