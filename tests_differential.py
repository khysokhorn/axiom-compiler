#!/usr/bin/env python3
"""Compare native Axiom v0.4 with v0.2 on generated correctness cases.
Python is a test driver only, never part of the language/compiler runtime.
"""
from pathlib import Path
import random
import subprocess
import tempfile
ROOT = Path(__file__).parent
OLD = ROOT / 'bench' / 'axiomc_v02'
NEW = ROOT / 'axiomc'

cases = {
    'counter_not_read': '''let i: u32 = arg(1); let limit: u32 = arg(2);
let x: u32 = 123456789;
while i < limit { x = x ^ (x << 13); x = x + 17; i = i + 1; }
print i; print x;
''',
    'counter_read': '''let i: u32 = arg(1); let limit: u32 = arg(2);
let x: u32 = 123456789;
while i < limit { x = x + i; i = i + 1; }
print i; print x;
''',
    'bound_written': '''let i: u32 = arg(1); let limit: u32 = arg(2);
while i < limit { limit = i + 1; i = i + 1; }
print i; print limit;
''',
    'body_stdout': '''let i: u32 = arg(1); let limit: u32 = arg(2);
while i < limit { print i; i = i + 1; }
print i;
''',
    'declaration_inside_loop': '''let i: u32 = arg(1); let limit: u32 = arg(2);
let total: u32 = 0;
while i < limit { let x: u32 = 9; total = total + x; i = i + 1; }
print total; print i;
''',
    'counter_last_statement_not_increment': '''let i: u32 = arg(1); let limit: u32 = arg(2);
let total: u32 = 5;
while i < limit { i = i + 1; total = total + 1; }
print total; print i;
''',
}

if not OLD.is_file():
    raise RuntimeError('Missing v0.2 compiler; build the regression baseline first')

rng = random.Random(4171)
inputs = [(0,0),(0,1),(0,2),(0,7),(0,8),(0,9),(0,31),(0,32),(0,33),(0,100),
          (100,99),(100,100),(100,101),(4294967294,4294967295),(4294967295,4294967295)]
for _ in range(80):
    start = rng.randint(0, 200000)
    delta = rng.randint(-10,120)
    inputs.append((start, max(0,start+delta)))

with tempfile.TemporaryDirectory(prefix='axiom_diff_') as tmp:
    tmp = Path(tmp)
    for name,src in cases.items():
        path=tmp / (name+'.ax')
        path.write_text(src)
        compiled=[]
        for label,cc in [('v02',OLD),('v04',NEW)]:
            exe=tmp/(name+'_'+label)
            p=subprocess.run([str(cc),'--policy',str(ROOT/'supervisor.policy'),str(path),str(exe)],
                             text=True,capture_output=True)
            if p.returncode:
                raise RuntimeError(f'{label} failed compilation: {p.stderr}')
            compiled.append(exe)
        for start,end in inputs:
            outputs=[]
            for exe in compiled:
                r=subprocess.run([str(exe),str(start),str(end)],text=True,capture_output=True,timeout=3)
                if r.returncode:
                    raise RuntimeError(f'{name} exited with {r.returncode}: {r.stderr}')
                outputs.append(r.stdout)
            if outputs[0] != outputs[1]:
                raise AssertionError((name,start,end,outputs))
        print(f'PASS {name}: {len(inputs)} parity cases')
print(f'ALL PASSED: {len(cases)*len(inputs)} differential cases')
