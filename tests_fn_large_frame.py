#!/usr/bin/env python3
"""Large mixed local frames, nested calls and scope reuse; correctness only."""
import pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)
 def build(s):
  (p/'a.ax').write_text(s)
  return subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(p/'a.ax'),str(p/'a')],capture_output=True)
 ax='fn inc(x: u32) -> u32 { return x + 1; } fn f(x: u32) -> u32 {\n'
 c='#include <stdio.h>\n#include <stdint.h>\nstatic uint32_t inc(uint32_t x){return x+1;} static uint32_t f(uint32_t x){\n'
 for i in range(63):
  if i%2==0:
   ax+=f'let v{i}: u32 = inc(x) + {i};\n'; c+=f'uint32_t v{i}=inc(x)+{i};\n'
  else:
   ax+=f'let v{i}: f64 = {i}.5;\n'; c+=f'double v{i}={i}.5;\n'
 for k in (3,7):
  ax+=f'{{ let temp: u32 = inc(v62) + {k}; v0 = v0 + temp; }}\n'; c+=f'{{ uint32_t temp=inc(v62)+{k}; v0+=temp; }}\n'
 ax+='return '+ ' + '.join(f'v{i}' if i%2==0 else f'u32(v{i})' for i in range(63))+'; } print f(11);\n'
 c+='return '+ ' + '.join(f'v{i}' if i%2==0 else f'(uint32_t)v{i}' for i in range(63))+';} int main(void){printf("%u\\n",f(11));}\n'
 r=build(ax); assert r.returncode==0,r.stderr
 actual=subprocess.check_output([str(p/'a')]); (p/'c.c').write_text(c)
 for cc in ('gcc','clang'):
  subprocess.run([cc,'-O3',str(p/'c.c'),'-o',str(p/'c')],check=True)
  assert actual==subprocess.check_output([str(p/'c')]),cc
 assert build('fn f() -> u32 {'+''.join(f'let v{i}: u32 = 1;' for i in range(65))+'return 0;} print f();').returncode!=0
print('PASS: 2 GCC/Clang comparisons, 65-local rejection')
