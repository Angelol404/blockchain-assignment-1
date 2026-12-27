# AI Assistance Log (Assignment 2)

AI was used for conceptual explanations, checking project structure, and debugging errors:

1. Checking how to branch `assignment-2` from `assignment-1` and keep `wallet.json` out of Git using `.gitignore`.
2. Explaining the algorithm steps for RSA (`mod_pow`, `extended_gcd`, Miller-Rabin `is_prime`, `generate_keys`).
3. Debugging `ImportError: cannot import name 'compute_merkle_root' from 'blockchain.merkle'` — updated the import to `merkle_root as compute_merkle_root`.
4. Clarifying why `blockchain/verify.py` (PoW from Assignment 1) should stay separate from `blockchain/verify_pos.py` (PoS verification for Assignment 2).