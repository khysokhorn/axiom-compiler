import subprocess,tempfile,pathlib
root=pathlib.Path(__file__).parent
ok=0
for typ,expression,call,expected in [('u32','42','answer()','42'),('f64','3.5','u32(twice(get()))','7')]:
 for k in range(20):
  if typ=='u32': src=f'fn answer() -> u32 {{ return {42+k}; }}\nprint answer();\n'; expected=str(42+k)
  else: src=f'fn get() -> f64 {{ return {3.5+k}.0; }}\nfn twice(x: f64) -> f64 {{ return x + x; }}\nprint u32(twice(get()));\n'; expected=str(7+2*k)
  if typ=='f64': src=src.replace(f'{3.5+k}.0',f'{3.5+k}')
  with tempfile.TemporaryDirectory() as d:
   inp=pathlib.Path(d)/'t.ax';out=pathlib.Path(d)/'a.out';inp.write_text(src)
   c=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(inp),str(out)],capture_output=True,text=True)
   assert c.returncode==0,(src,c.stderr)
   r=subprocess.run([str(out)],capture_output=True,text=True)
   assert r.returncode==0 and r.stdout.strip()==expected,(src,r.stdout,expected)
   ok+=1
for bad in ['fn f() -> u32 { return 1; }\nprint f(3);','fn f(x: u32) -> u32 { return x; }\nprint f();']:
 with tempfile.TemporaryDirectory() as d:
  inp=pathlib.Path(d)/'t.ax';inp.write_text(bad)
  r=subprocess.run([str(root/'axiomc'),'--policy',str(root/'supervisor.policy'),str(inp),str(pathlib.Path(d)/'a.out')],capture_output=True)
  assert r.returncode!=0
  ok+=1
print('zero-arg function tests passed:',ok)
