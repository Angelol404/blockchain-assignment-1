---

## Assignment 2: Accounts, Signatures, UTXO & Proof of Stake

Implemented on branch `assignment-2` without modifying Assignment 1's Proof of Work chain (`chain.json`).

### Structure
- `crypto/rsa.py` — custom RSA (`mod_pow`, `extended_gcd`, `mod_inverse`, Miller–Rabin `is_prime`, `generate_keys`, `encrypt`/`decrypt`).
- `crypto/signature.py` — digital signatures using `hash_module/sha256.py` and `crypto/rsa.py`.
- `blockchain/wallet.py` — account creation and balance calculation from UTXO (private keys stored only in `.gitignore`-protected `wallet.json`).
- `blockchain/transactions.py` — UTXO transactions (`genesis`, `faucet`, `reward`, `transfer`, `stake`, `unstake`) with 8 validation rules.
- `blockchain/pos.py` — Proof of Stake consensus (`chain_pos.json`), deterministic validator selection, block rewards, and 100-block experiment.
- `blockchain/verify_pos.py` — full chain verification from genesis, checking hashes, Merkle roots, signatures, validators, UTXO, and total coin supply.
- `main_pos.py` — interactive CLI wallet and blockchain explorer.
- `tests/test_pos.py` — automated tests for RSA, signatures, and 4 attack scenarios.

### How to Run
Run the interactive CLI & explorer:
```bash
python main_pos.py