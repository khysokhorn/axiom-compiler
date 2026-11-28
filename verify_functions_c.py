#!/usr/bin/env python3
"""Independent compiler output parity tests; not a performance benchmark."""
import pathlib,subprocess,tempfile,random
P=pathlib.Path(__file__).resolve().parent
r=random.Random(8801)
with tempfile.TemporaryDirectory() as d:
 t=pathlib.Path(d);checks=0
 for i in range(36):
  a=r.randrange(2**32);b=r.randrange(2**32)
  ax=f'fn add(x: u32) -> u32 {{ return x + {b}; }}\nfn twice(x: u32) -> u32 {{ return x + x; }}\nfn combo(x: u32) -> u32 {{ return twice(add(x)); }}\nlet v: u32 = {a};\nprint combo(v);\nprint v;\n'
  c=f'#include <stdint.h>\n#include <stdio.h>\nuint32_t add(uint32_t x){{return x+{b}U;}}\nuint32_t twice(uint32_t x){{return x+x;}}\nuint32_t combo(uint32_t x){{return twice(add(x));}}\nint main(void){{uint32_t v={a}U;printf("%u\\n%u\\n",combo(v),v);}}\n'
  (t/'case.ax').write_text(ax);(t/'case.c').write_text(c)
  cp=subprocess.run([str(P/'axiomc'),'--policy',str(P/'supervisor.policy'),str(t/'case.ax'),str(t/'axiom')],capture_output=True)
  assert cp.returncode==0,cp.stderr
  axout=subprocess.run([str(t/'axiom')],capture_output=True,timeout=5)
  assert axout.returncode==0
  for cc in ('gcc','clang'):
   cp=subprocess.run([cc,'-O3','-std=c11',str(t/'case.c'),'-o',str(t/'c')],capture_output=True)
   assert cp.returncode==0,cp.stderr
   cout=subprocess.run([str(t/'c')],capture_output=True,timeout=5)
   assert (cout.returncode,cout.stdout)==(axout.returncode,axout.stdout),(i,cc,cout.stdout,axout.stdout)
   checks+=1
 print(f'PASS: {checks} output comparisons against optimized GCC and Clang (36 inputs)')
