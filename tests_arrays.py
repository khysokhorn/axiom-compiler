#!/usr/bin/env python3
"""Array correctness and bounds tests; NOT a performance benchmark."""
import pathlib, random, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parent
compiler=ROOT/'axiomc'
policy=ROOT/'supervisor.policy'
MASK=0xffffffff
rng=random.Random(20261031)
count=0
with tempfile.TemporaryDirectory(prefix='axiom-array-') as temp:
    d=pathlib.Path(temp)
    src=d/'case.ax'; exe=d/'case.elf'
    def build(text,success=True):
        src.write_text(text)
        result=subprocess.run([str(compiler),'--policy',str(policy),str(src),str(exe)],capture_output=True,text=True)
        if success and result.returncode!=0: raise AssertionError(result.stderr+'\n'+text)
        if not success and result.returncode==0: raise AssertionError('Expected compiler failure:\n'+text)
        return result
    for trial in range(180):
        n=rng.randrange(1,65); seed=rng.getrandbits(32); k=rng.randrange(0,1024)
        text=f'''let a: [u32; {n}];
let b: [u32; {n}];
let i: u32 = 0;
let limit: u32 = {n};
while i < limit {{
 a[i] = ((i << 3) ^ {seed}) + (i >> 1);
 b[i] = a[i] ^ (i + {k});
 i = i + 1;
}}
let sum: u32 = 0;
let j: u32 = 0;
while j < limit {{
 sum = sum + a[j] + b[j];
 j = j + 1;
}}
print sum;
print a[0];
print b[{n-1}];
'''
        a=[(((i<<3)^seed)+(i>>1))&MASK for i in range(n)]
        b=[(a[i]^(i+k))&MASK for i in range(n)]
        expected=f'{sum(a+b)&MASK}\n{a[0]}\n{b[-1]}\n'
        build(text)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        assert result.returncode==0 and result.stdout==expected,(trial,result,expected)
        count+=1
    # Uninitialized array elements are zero, and two arrays cannot overlap.
    build('let a: [u32; 1024];\nlet b: [u32; 1024];\na[1023] = 99;\nprint a[0];\nprint a[1023];\nprint b[1023];\n')
    r=subprocess.run([str(exe)],capture_output=True,text=True)
    assert r.returncode==0 and r.stdout=='0\n99\n0\n',r
    count+=1
    # Nested dynamic array indexes, a non-home scalar variable, and two stack-resident scalars.
    build('''let a: [u32; 8];
let b: [u32; 8];
let c: u32 = 1;
let d: u32 = 2;
let e: u32 = 3;
let f: u32 = 4;
let g: u32 = 5;
let h: u32 = 6;
let i: u32 = 7;
a[c] = 3;
a[d] = 1;
b[a[c]] = 100;
print b[a[c]];
print a[d];
print h + i;
''')
    r=subprocess.run([str(exe)],capture_output=True,text=True)
    assert r.returncode==0 and r.stdout=='100\n1\n13\n',r
    count+=1
    # Both loads and stores must fail closed on OOB, including UINT32_MAX.
    for bad in ['let a: [u32; 3];\nprint a[3];\n',
                'let a: [u32; 3];\na[4294967295] = 9;\n',
                'let a: [u32; 3];\nlet i: u32 = 4;\nprint a[i];\n']:
        build(bad)
        r=subprocess.run([str(exe)],capture_output=True,text=True)
        assert r.returncode==3,(bad,r)
        count+=1
    for bad in ['let a: [u32; 0];', 'let a: [u32; 1025];',
                'let a: u32 = 1;\nprint a[0];',
                'let a: [u32; 4];\nprint a;',
                'let a: [u32; 4];\na = 1;',
                'let a: [u32; 4];\nlet a: u32 = 1;']:
        build(bad,False)
        count+=1
print(f'PASS: {count} deterministic array correctness and rejection cases')
