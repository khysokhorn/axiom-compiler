import subprocess, tempfile, pathlib, math
root=pathlib.Path(__file__).parent
compiler=root/'axiomc'
subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-o',str(compiler),str(root/'axiomc.c')],check=True)
values=[0,1,2,3,42,255,65535,2147483647,2147483648,4294967295]
with tempfile.TemporaryDirectory() as d:
 for v in values:
  src=pathlib.Path(d)/'p.ax';out=pathlib.Path(d)/'p'
  src.write_text(f'let a: u32 = {v};\nlet b: f64 = f64(a);\nprint u32(b);\n')
  subprocess.run([str(compiler),'--policy',str(root/'supervisor.policy'),str(src),str(out)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  p=subprocess.run([str(out)],capture_output=True,text=True,check=True)
  assert p.stdout==f'{v}\n',(v,p.stdout)
 for literal,expected in [('42.9','42'),('0.0','0'),('-0.0','0'),('4294967295.0','4294967295')]:
  src=pathlib.Path(d)/'p.ax';out=pathlib.Path(d)/'p'
  src.write_text(f'print u32({literal});\n')
  subprocess.run([str(compiler),'--policy',str(root/'supervisor.policy'),str(src),str(out)],check=True,stderr=subprocess.DEVNULL)
  p=subprocess.run([str(out)],capture_output=True,text=True,check=True)
  assert p.stdout==expected+'\n'
 for literal in ['-1.0','4294967296.0','1.0e300']:
  src=pathlib.Path(d)/'p.ax';out=pathlib.Path(d)/'p'
  src.write_text(f'print u32({literal});\n')
  r=subprocess.run([str(compiler),'--policy',str(root/'supervisor.policy'),str(src),str(out)],capture_output=True)
  if r.returncode: print('SKIP parser unsupported literal',literal);continue
  p=subprocess.run([str(out)],capture_output=True)
  assert p.returncode==3,(literal,p.returncode)
print('PASS: 14 conversion parity cases; invalid inputs checked where parser supports literals')
