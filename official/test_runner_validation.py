"""Synthetic runner validation only: NOT a PolyBench benchmark or timing result."""
import tempfile
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import run_polybench as runner


def check(label, simulated, expected_error=None):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / 'utilities').mkdir()
        (root / 'utilities' / 'benchmark_list').write_text('kernels/example.c\n')
        (root / 'kernels').mkdir()
        (root / 'kernels' / 'example.c').write_text('/* mock only */\n')
        counter = {'n': 0}
        def fake_call(cmd, **kwargs):
            if '-O3' in cmd:
                return SimpleNamespace(stdout='', stderr='')
            n = counter['n']
            counter['n'] += 1
            return simulated(n, cmd)
        with patch.object(runner, 'call', fake_call):
            try:
                results, count, comparisons = runner.run_suite(root, root / 'out', ['gcc', 'clang'], 5, 0, 5, 2)
            except RuntimeError as exc:
                assert expected_error and expected_error in str(exc), (label, str(exc))
            else:
                assert expected_error is None, label
                assert len(results) == 2 and count == 1, label
    print('PASS', label)


def result(out='same', timing='0.25'):
    return SimpleNamespace(stdout=timing + '\n', stderr=out)

check('stable reference', lambda n, cmd: result())
check('warmup output mismatch', lambda n, cmd: result('a' if n == 0 else 'b'), 'Warmup output mismatch')
check('non-finite warmup', lambda n, cmd: result(timing='nan'), 'Invalid warmup timing')
check('non-numeric warmup', lambda n, cmd: result(timing='hello'), 'Non-numeric warmup timing')
check('cross-compiler output mismatch', lambda n, cmd: result('a' if 'gcc_' in cmd[0] else 'b'), 'Different observable outputs')
check('measured output mismatch', lambda n, cmd: result('changed' if n == 4 else 'same'), 'Measured output differs')
