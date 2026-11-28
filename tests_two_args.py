import pathlib,subprocess,tempfile,random
root=pathlib.Path(__file__).parent
rng=random.Random(1206)
checks=0
with tempfile.TemporaryDirectory() as tmp:
 for i in range(60):
  a,b,c=[rng.randrange(0,2**32) for _ in range(3)]
  src=f'fn add(x: u32, y: u32) -> u32 {{ return x + y; }}\nfn twice(x: u32) -> u32 {{ return x + x; }}\nprint add({a}, {b});\nprint add(twice({a}), add({b}, {c}));\n'
  csrc=f'#include <stdint.h>\n#include <stdio.h>\nstatic uint32_t add(uint32_t x,uint32_t y){{return x+y;}}\nstatic uint32_t twice(uint32_t x){{return x+x;}}\nint main(void){{printf("%u\\n",add({a}u,{b}u));printf("%u\\n",add(twice({a}u),add({b}u,{c}u)));}}\n'
  ax=pathlib.Path(tmp)/'a.ax';ax.write_text(src)
  cc=pathlib.Path(tmp)/'a.c';cc.write_text(csrc)
  exe=pathlib.Path(tmp)/'ax';cref=pathlib.Path(tmp)/'c'
  subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(ax),str(exe)],check=True,capture_output=True)
  subprocess.run(['gcc','-O3',str(cc),'-o',str(cref)],check=True,capture_output=True)
  x=subprocess.check_output([str(exe)]);y=subprocess.check_output([str(cref)])
  assert x==y,(i,x,y)
  checks+=1
 for src in ['fn f(a: u32, a: u32) -> u32 { return a; }\nprint f(1,2);', 'fn f(a: u32, b: u32) -> u32 { return a; }\nprint f(1);']:
  ax=pathlib.Path(tmp)/'bad.ax';ax.write_text(src)
  p=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(ax),str(pathlib.Path(tmp)/'bad')],capture_output=True)
  assert p.returncode!=0,src
  checks+=1
print(f'PASS {checks} two-argument checks (60 GCC -O3 output comparisons, 3 invalid programs)')
