#!/usr/bin/env python3
"""Differential IEEE-754 bit-output tests; not a performance benchmark."""
import pathlib, subprocess, tempfile, random, struct
p=pathlib.Path(__file__).resolve().parent
r=random.Random(20261109)
values=['0.0','-0.0','1.5','-2.25','0.1','1e-300','1e300']
for _ in range(100):
    whole=r.randrange(0,1000000)
    fraction=r.randrange(1,1000000)
    values.append(f'{whole}.{fraction:06d}')
with tempfile.TemporaryDirectory() as td:
    td=pathlib.Path(td)
    ax='\n'.join('print_bits '+v+';' for v in values)+'\n'
    (td/'p.ax').write_text(ax)
    c='''#include <stdio.h>\n#include <stdint.h>\n#include <string.h>\nint main(void){\n'''
    for v in values:
        c+=f'{{ double d={v}; uint64_t b; memcpy(&b,&d,8); printf("0x%016llx\\n",(unsigned long long)b); }}\n'
    c+='return 0;}\n'
    (td/'p.c').write_text(c)
    subprocess.run([str(p/'axiomc'),'--policy',str(p/'supervisor.policy'),str(td/'p.ax'),str(td/'ax')],check=True,capture_output=True)
    actual=subprocess.check_output([str(td/'ax')])
    for cc in ('gcc','clang'):
        subprocess.run([cc,'-O3','-std=c11',str(td/'p.c'),'-o',str(td/cc)],check=True,capture_output=True)
        expected=subprocess.check_output([str(td/cc)])
        assert actual==expected,cc+' output mismatch'
    for bad in ('print_bits 3;', 'print_bits 1.0 + 2;'):
        (td/'bad.ax').write_text(bad)
        cp=subprocess.run([str(p/'axiomc'),'--policy',str(p/'supervisor.policy'),str(td/'bad.ax'),str(td/'bad')],capture_output=True)
        assert cp.returncode!=0,bad+' unexpectedly accepted'
    (td/'deny.policy').write_text('allow argv\n')
    cp=subprocess.run([str(p/'axiomc'),'--policy',str(td/'deny.policy'),str(td/'p.ax'),str(td/'bad')],capture_output=True)
    assert cp.returncode!=0,'stdout denied but compiled'
print(f'PASS: {len(values)} values matched GCC -O3 and Clang -O3 (214 output comparisons), 3 rejection checks')
