"""Independent bounded interpreter and native seed gate; not self-host acceptance."""
import argparse
import ast
import hashlib
import operator
import pathlib
import random
import struct
import subprocess
import tempfile

MASK = (1 << 64) - 1
SEED = pathlib.Path(__file__).with_name('seed_exit.stc')


def parse(source):
    lines = source.splitlines()
    def block(i):
        out = []
        while i < len(lines):
            line = lines[i]
            op, _, arg = line.partition(' ')
            if op in ('else', 'end'):
                return out, i
            i += 1
            if op in ('if', 'while'):
                body, i = block(i)
                otherwise = []
                if lines[i] == 'else' and op == 'if':
                    otherwise, i = block(i + 1)
                assert lines[i] == 'end'
                i += 1
                out.append((op, ast.parse(arg, mode='eval').body, body, otherwise))
            elif op in ('let', 'set'):
                name, expr = arg.split('=', 1)
                assert name.isidentifier()
                out.append((op, name, ast.parse(expr, mode='eval').body))
            elif op in ('write64', 'exit'):
                out.append((op, ast.parse(arg, mode='eval').body))
            else:
                raise ValueError(line)
        return out, i
    program, i = block(0)
    assert i == len(lines) and program[-1][0] == 'exit'
    return program


def interpret(program, data):
    env = {}
    offset = 0
    output = bytearray()
    budget = 10000
    def expr(x):
        nonlocal offset
        if isinstance(x, ast.Constant) and type(x.value) is int:
            assert 0 <= x.value <= MASK
            return x.value
        if isinstance(x, ast.Name):
            if x.id == 'input64':
                if offset + 8 > len(data):
                    raise EOFError
                value = struct.unpack_from('<Q', data, offset)[0]
                offset += 8
                return value
            return env[x.id]
        if isinstance(x, ast.BinOp):
            fn = {ast.Add: operator.add, ast.Sub: operator.sub,
                  ast.Mult: operator.mul, ast.Mod: operator.mod}[type(x.op)]
            return fn(expr(x.left), expr(x.right)) & MASK
        if isinstance(x, ast.Compare):
            assert len(x.ops) == 1
            fn = {ast.Lt: operator.lt, ast.Eq: operator.eq,
                  ast.NotEq: operator.ne}[type(x.ops[0])]
            return fn(expr(x.left), expr(x.comparators[0]))
        raise ValueError(ast.dump(x))
    def run(body):
        nonlocal budget
        for op, *args in body:
            budget -= 1
            assert budget > 0
            if op in ('let', 'set'):
                name, x = args
                assert (name not in env) == (op == 'let')
                env[name] = expr(x)
            elif op == 'write64':
                output.extend(struct.pack('<Q', expr(args[0])))
            elif op == 'exit':
                return expr(args[0]) & 255
            elif op == 'if':
                assert run(args[1] if expr(args[0]) else args[2]) is None
            elif op == 'while':
                while expr(args[0]):
                    assert run(args[1]) is None
            else:
                raise ValueError(op)
        return None
    try:
        status = run(program)
    except EOFError:
        status = 74
    return status, bytes(output)


def payload(source):
    return struct.pack('<Q', len(source)) + b''.join(struct.pack('<Q', b) for b in source)


def vectors():
    rng = random.Random(0x5EED)
    values = [0, 1, 127, 128, 255, 256, 257, MASK - 1, MASK]
    values += [rng.getrandbits(64) for _ in range(64)]
    for v in values:
        yield payload(f'exit {v}\n'.encode()), 0, v & 255
    for v in [b'', b'exit \n', b'exit -1\n', b'exit 1x\n', b'Exit 1\n',
              b'exit 1 ', b'exit 1\r\n', b'exit 18446744073709551616\n',
              b'exit 99999999999999999999\n', b'exit 000000000000000000000\n']:
        yield payload(v), 65, None
    yield payload(b'exit 1\n')[:-1], 74, None
    yield b'', 74, None
    yield struct.pack('<Q', 7) + struct.pack('<Q', 0x100), 74, None
    yield payload(b'exit 1\n')[:8] + struct.pack('<Q', 0x100) + payload(b'exit 1\n')[16:], 65, None


def check(run, label):
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        target = pathlib.Path(tmp) / 'out'
        for data, status, code in vectors():
            got, binary = run(data)
            assert got == status, (label, got, status, data)
            if code is None:
                assert binary == b''
            else:
                assert len(binary) == 192 and binary[:4] == b'\x7fELF'
                target.write_bytes(binary)
                target.chmod(0o700)
                p = subprocess.run([target], capture_output=True, timeout=5)
                assert (p.returncode, p.stdout, p.stderr) == (code, b'', b'')
                assert run(data) == (got, binary)
            count += 1
    print(label, count, 'PASS', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--firin', type=pathlib.Path)
    args = parser.parse_args()
    program = parse(SEED.read_text())
    check(lambda data: interpret(program, data), 'SEED_INTERPRETED_ELF')
    if args.firin is None:
        print('FIRIN_NATIVE_SEED NOT_RUN; FULL_SELFHOST NOT_RUN')
        return
    with tempfile.TemporaryDirectory() as tmp:
        for index, flags in enumerate((['--no-opt'], [], ['--auto-v109'])):
            out = pathlib.Path(tmp) / str(index)
            subprocess.run([args.firin.resolve(), SEED, '-o', out, *flags], check=True, timeout=120)
            def run(data):
                p = subprocess.run([out], input=data, capture_output=True, timeout=5)
                assert not p.stderr
                assert (p.returncode, p.stdout) == interpret(program, data)
                return p.returncode, p.stdout
            check(run, 'SEED_NATIVE_' + str(index))
    print('FULL_SELFHOST NOT_RUN')

if __name__ == '__main__':
    main()
