import random


def mod_pow(base, exp, mod):
    result = 1
    base = base % mod
    while exp > 0:
        if exp % 2 == 1:
            result = (result * base) % mod
        exp //= 2
        base = (base * base) % mod
    return result


def extended_gcd(a, b):
    if a == 0:
        return b, 0, 1
    g, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    return g, x, y


def mod_inverse(e, phi):
    g, x, _ = extended_gcd(e, phi)
    if g != 1:
        raise ValueError("Modular inverse does not exist")
    return x % phi


def is_prime(n, k=20):
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False

    r = 0
    d = n - 1
    while d % 2 == 0:
        d //= 2
        r += 1

    for _ in range(k):
        a = random.randrange(2, n - 1)
        x = mod_pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = mod_pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def generate_prime(bits):
    while True:
        candidate = random.getrandbits(bits)
        candidate |= (1 << (bits - 1)) | 1
        if is_prime(candidate):
            return candidate


def generate_keys(bits=512):
    half_bits = bits // 2
    p = generate_prime(half_bits)
    q = generate_prime(half_bits)
    while q == p:
        q = generate_prime(half_bits)

    n = p * q
    phi = (p - 1) * (q - 1)
    e = 65537
    while extended_gcd(e, phi)[0] != 1:
        e += 2

    d = mod_inverse(e, phi)
    public_key = (e, n)
    private_key = (d, n)
    return public_key, private_key


def encrypt_int(message_int, public_key):
    e, n = public_key
    if message_int >= n:
        raise ValueError("Message integer must be smaller than n")
    return mod_pow(message_int, e, n)


def decrypt_int(cipher_int, private_key):
    d, n = private_key
    return mod_pow(cipher_int, d, n)


def encrypt(message, public_key):
    if isinstance(message, int):
        return encrypt_int(message, public_key)
    e, n = public_key
    data = message.encode("utf-8")
    block_size = (n.bit_length() - 1) // 8
    chunks = []
    for i in range(0, len(data), block_size):
        chunk = data[i:i + block_size]
        m = int.from_bytes(chunk, "big")
        chunks.append(mod_pow(m, e, n))
    return chunks


def decrypt(ciphertext, private_key):
    if isinstance(ciphertext, int):
        return decrypt_int(ciphertext, private_key)
    d, n = private_key
    out = bytearray()
    for c in ciphertext:
        m = mod_pow(c, d, n)
        byte_len = (m.bit_length() + 7) // 8
        out.extend(m.to_bytes(max(1, byte_len), "big"))
    return out.decode("utf-8")