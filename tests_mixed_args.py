import pathlib,random,subprocess,tempfile
root=pathlib.Path(__file__).parent
rng=random.Random(1308)
checks=0
with tempfile.TemporaryDirectory() as d:
 t=pathlib.Path(d)
 for i in range(40):
  a,b,c=[rng.randrange(0,100) for _ in range(3)]
  ax=f'''fn uf(x: u32, y: f64) -> f64 {{ return f64(x) + y; }}
fn fu(x: f64, y: u32) -> f64 {{ return x + f64(y); }}
fn iu(x: u32, y: f64) -> u32 {{ return x + u32(y); }}
fn fi(x: f64, y: u32) -> u32 {{ return u32(x) + y; }}
print u32(uf({a}, fu({b}.5, {c})));
print u32(fu(uf({a}, {b}.5), iu({c}, {a}.25)));
print iu({a}, {b}.5);
print fi({a}.5, {c});
'''
  csrc=f'''#include <stdio.h>
#include <stdint.h>
static double uf(uint32_t x,double y){{return (double)x+y;}}
static double fu(double x,uint32_t y){{return x+(double)y;}}
static uint32_t iu(uint32_t x,double y){{return x+(uint32_t)y;}}
static uint32_t fi(double x,uint32_t y){{return (uint32_t)x+y;}}
int main(void){{printf("%u\\n",(uint32_t)uf({a},fu({b}.5,{c})));printf("%u\\n",(uint32_t)fu(uf({a},{b}.5),iu({c},{a}.25)));printf("%u\\n",iu({a},{b}.5));printf("%u\\n",fi({a}.5,{c}));}}
'''
  (t/'a.ax').write_text(ax);(t/'a.c').write_text(csrc)
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(t/'a.ax'),str(t/'ax')],check=True,capture_output=True)
  got=subprocess.check_output([str(t/'ax')])
  for cc in ('gcc','clang'):
   subprocess.run([cc,'-O3',str(t/'a.c'),'-o',str(t/'ref')],check=True,capture_output=True)
   want=subprocess.check_output([str(t/'ref')]);assert got==want,(i,cc,got,want)
   checks+=1
 for bad in ['fn f(a: u32, b: f64) -> u32 { return a; }\nprint f(1.0,2.0);','fn f(a: f64, b: u32) -> u32 { return b; }\nprint f(1.0,2.0);']:
  (t/'bad.ax').write_text(bad)
  p=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(t/'bad.ax'),str(t/'bad')],capture_output=True)
  assert p.returncode!=0
  checks+=1
print(f'PASS {checks} mixed-type checks (80 GCC/Clang output comparisons, 2 rejection checks)')
