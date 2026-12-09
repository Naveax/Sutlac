"""R03 independent differential model; not a frozen benchmark or native emitter."""
import random

MASK = (1 << 64) - 1


def physical(length, n, x, y, t, u, different, stride):
    a = [((i * i ^ x) + y) & MASK for i in range(length)]
    b = [((i * i ^ y) + x) & MASK for i in range(length)] if different else a
    if n > length:
        return (76,)
    for i in range(0, n, stride):
        t = (t + a[i]) & MASK
    for i in range(n):
        u ^= b[i]
    return 0, t, u, n


def fused(length, n, x, y, t, u, different, stride):
    if n > length:
        return (76,)
    assert stride in (1, 2)
    # Four lanes: q_j(k)=(4*k+j)^2, delta_j(k)=8*(4*k+j)+16.
    # Advance q by delta, then delta by 32, modulo 2**64.
    q = [0, 1, 4, 9]
    delta = [16, 24, 32, 40]
    sums = [0] * 4
    xors = [0] * 4
    for base in range(0, n, 4):
        for j in range(min(4, n - base)):
            a = ((q[j] ^ x) + y) & MASK
            b = ((q[j] ^ y) + x) & MASK if different else a
            if stride == 1 or j % 2 == 0:
                sums[j] = (sums[j] + a) & MASK
            xors[j] ^= b
            q[j] = (q[j] + delta[j]) & MASK
            delta[j] = (delta[j] + 32) & MASK
    for j in range(4):
        t = (t + sums[j]) & MASK
        u ^= xors[j]
    return 0, t, u, n


def main():
    rng = random.Random(120120)
    checks = 0
    cases = ((False, 1), (True, 1), (False, 2), (True, 2))
    edges = (0, 1, 2, (1 << 63), MASK - 1, MASK)
    for length in (1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 127, 1023, 2048):
        counts = sorted({0, 1, 2, 3, 4, 5, 6, 7, 8, length // 2,
                         max(0, length - 1), length, length + 1, MASK})
        for n in counts:
            for x in edges:
                for y in edges:
                    for different, stride in cases:
                        args = (length, n, x, y, MASK, 11, different, stride)
                        assert fused(*args) == physical(*args), args
                        checks += 1
    for _ in range(2000):
        length = rng.randrange(1, 2049)
        n = rng.randrange(length + 2)
        x, y, t, u = (rng.getrandbits(64) for _ in range(4))
        for different, stride in cases:
            args = (length, n, x, y, t, u, different, stride)
            assert fused(*args) == physical(*args), args
            checks += 1
    # Independently check lane recurrence at full-width indices, not only
    # small array sizes. This checks wrap without huge allocations.
    for _ in range(10000):
        i = rng.getrandbits(64)
        q = i * i & MASK
        delta = (8 * i + 16) & MASK
        assert (q + delta) & MASK == ((i + 4) ** 2) & MASK
        assert (delta + 32) & MASK == (8 * (i + 4) + 16) & MASK
        checks += 1
    print(f'R03_MODEL {checks} PASS (diagnostic only)')


if __name__ == '__main__':
    main()
