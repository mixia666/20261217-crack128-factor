#!/usr/bin/env python3
"""Fastest Python factorer for up to 128 integers below 2^62.

Strategy: strip small prime factors by trial division, decide primality
with the deterministic Miller-Rabin base set for < 2^64, and split what
is left with Pollard's rho (Brent cycle search, gcd batched every 128
steps).  Duplicate inputs are factored once.
"""
import os
from math import gcd, isqrt


def small_primes(limit=1000):
    sieve = bytearray(b'\x01') * (limit + 1)
    sieve[0:2] = b'\x00\x00'
    for i in range(2, isqrt(limit) + 1):
        if sieve[i]:
            step = i
            start = i * i
            sieve[start:limit + 1:step] = b'\x00' * ((limit - start) // step + 1)
    return [i for i, v in enumerate(sieve) if v]


PRIMES = small_primes()
# Deterministic for every n < 2^64 (well-known seven-base set).
MR_BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def is_prime(n):
    # Callers have already trial-divided by every prime below 1000, so
    # no small-factor pre-check is needed here; n is 1, prime, or a
    # composite whose factors all exceed 1000.
    if n < 2:
        return False
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    for a in MR_BASES:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def pollard_brent(n):
    """Return a nontrivial factor of composite n."""
    if n % 2 == 0:
        return 2
    # Deterministic seeds: same bytes on every run.
    y, c, m = 2, 1, 128
    while True:
        g = r = q = 1
        x = ys = 0
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                for _ in range(min(m, r - k)):
                    y = (y * y + c) % n
                    q = q * (x - y) % n
                g = gcd(q, n)
                k += m
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if g != n:
            return g
        # Unlucky polynomial: restart with the next constant.
        c += 1
        y = 2 + c


def factor(n, out):
    stack = [n]
    while stack:
        v = stack.pop()
        if v == 1:
            continue
        if is_prime(v):
            out.append(v)
            continue
        d = pollard_brent(v)
        stack.append(d)
        stack.append(v // d)


def factor_line(n):
    out = []
    rest = n
    for p in PRIMES:
        if p * p > rest:
            break
        while rest % p == 0:
            out.append(p)
            rest //= p
        if rest == 1:
            break
    if rest > 1:
        factor(rest, out)
    out.sort()
    return ' '.join(map(str, out))


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name = [f for f in os.listdir(in_dir) if f.endswith('.in')][0]
    with open(os.path.join(in_dir, name), 'rb') as f:
        nums = list(map(int, f.read().split()))
    count, xs = nums[0], nums[1:1 + nums[0]]
    cache = {}
    lines = []
    for x in xs[:count]:
        line = cache.get(x)
        if line is None:
            line = cache[x] = factor_line(x)
        lines.append(line)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + '.out'), 'w') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
