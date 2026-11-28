import pathlib,subprocess,tempfile,random
root=pathlib.Path(__file__).parent
rng=random.Random(1207)
checks=0
with tempfile.TemporaryDirectory() as d:
 t=pathlib.Path(d)
 for i in range(80):
  a,b,c=[rng.randint(0,100) for _ in range(3)]
  src=f'''fn add(x: f64, y: f64) -> f64 {{ return x + y; }}
fn square(x: f64) -> f64 {{ return x * x; }}
print u32(add({a}.25, {b}.5));
print u32(add(square({a}.0), add({b}.0, {c}.0)));
'''
  csrc=f'''#include <stdio.h>\n#include <stdint.h>\nstatic double add(double x,double y){{return x+y;}}\nstatic double square(double x){{return x*x;}}\nint main(void){{printf("%u\\n",(uint32_t)add({a}.25,{b}.5));printf("%u\\n",(uint32_t)add(square({a}.0),add({b}.0,{c}.0)));}}\n'''
  (t/'a.ax').write_text(src);(t/'a.c').write_text(csrc)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(t/'a.ax'),str(t/'a')],check=True,capture_output=True)
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-O3',str(t/'a.c'),'-o',str(t/'c')],check=True,capture_output=True)
   assert subprocess.check_output([str(t/'a')])==subprocess.check_output([str(t/'c')]),(i,cc)
   checks+=1
 for src in ['fn f(a: f64, b: f64) -> f64 { return a; }\nprint u32(f(1.0));']:
  (t/'bad.ax').write_text(src)
  p=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(t/'bad.ax'),str(t/'bad')],capture_output=True)
  assert p.returncode!=0
  checks+=1
print(f'PASS {checks} f64 two-arg checks')
