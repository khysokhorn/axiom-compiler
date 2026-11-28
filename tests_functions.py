#!/usr/bin/env python3
"""Typed native function correctness tests, not a benchmark."""
import pathlib, subprocess, tempfile, random
P=pathlib.Path(__file__).resolve().parent
rng=random.Random(20261104)
with tempfile.TemporaryDirectory() as td:
 t=pathlib.Path(td)
 passed=0
 for i in range(80):
  a=rng.randrange(0,2**32);b=rng.randrange(0,2**32)
  source=f'''fn add(x: u32) -> u32 {{ return x + {b}; }}
fn twice(x: u32) -> u32 {{ return x + x; }}
fn combo(x: u32) -> u32 {{ return twice(add(x)); }}
let before: u32 = {a};
let result: u32 = combo(before);
print result;
print before;
'''
  (t/'test.ax').write_text(source)
  cp=subprocess.run([str(P/'axiomc'),'--policy',str(P/'supervisor.policy'),str(t/'test.ax'),str(t/'out')],capture_output=True,text=True)
  assert cp.returncode==0,cp.stderr
  run=subprocess.run([str(t/'out')],capture_output=True,text=True,timeout=3)
  expected=f'{((a+b)*2)&0xffffffff}\n{a}\n'
  assert (run.returncode,run.stdout)==(0,expected),(i,run.returncode,run.stdout,expected)
  passed+=1
 for i in range(40):
  n=rng.randrange(0,1000)
  source=f'''fn sq(x: f64) -> f64 {{ return x * x; }}
fn addhalf(x: f64) -> f64 {{ return x + 0.5; }}
let result: f64 = sq(addhalf({n}.0));
print u32(result);
'''
  (t/'test.ax').write_text(source)
  cp=subprocess.run([str(P/'axiomc'),'--policy',str(P/'supervisor.policy'),str(t/'test.ax'),str(t/'out')],capture_output=True,text=True)
  assert cp.returncode==0,cp.stderr
  run=subprocess.run([str(t/'out')],capture_output=True,text=True,timeout=3)
  expected=f'{int((n+0.5)**2)}\n'
  assert (run.returncode,run.stdout)==(0,expected),(i,run.returncode,run.stdout,expected)
  passed+=1
 for source in [
  'fn f(x: u32) -> u32 { return 1.0; }\nprint f(2);',
  'fn f(x: u32) -> u32 { return x; }\nprint f(1.0);',
  'fn f(x: f64) -> f64 { return x; }\nprint f(1);',
  'fn f(x: u32) -> u32 { return x; }\nfn f(y: u32) -> u32 { return y; }',
 ]:
  (t/'test.ax').write_text(source)
  cp=subprocess.run([str(P/'axiomc'),'--policy',str(P/'supervisor.policy'),str(t/'test.ax'),str(t/'out')],capture_output=True,text=True)
  assert cp.returncode!=0,source
  passed+=1
 print(f'PASS: {passed} typed function cases (120 runtime results, 4 compile-time rejections)')
