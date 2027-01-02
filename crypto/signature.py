from hash_module.sha256 import sha256
from crypto.rsa import mod_pow


def hash_to_int(message, n):
    h_hex = sha256(message)
    h_int = int(h_hex, 16)
    return h_int % n


def sign(message, private_key):
    d, n = private_key
    h = hash_to_int(message, n)
    return mod_pow(h, d, n)


def verify(message, signature, public_key):
    e, n = public_key
    h = hash_to_int(message, n)
    return mod_pow(signature, e, n) == h