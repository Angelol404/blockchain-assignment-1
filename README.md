# Simple Blockchain (Assignment 1)

A simplified Bitcoin-style blockchain implemented in pure Python without any external or cryptographic libraries.

## Project Structure

- `hash_module/sha256.py` - Custom SHA-256 hash function (FIPS 180-4) and avalanche effect check.
- `blockchain/merkle.py` - Merkle tree root calculation, proof generation, and proof verification.
- `blockchain/block.py` - Block structure, genesis block creation, and shared JSON storage (`chain.json`).
- `blockchain/mining.py` - Proof-of-Work mining with difficulty prefix `00` and mining reward.
- `blockchain/verify.py` - Full blockchain integrity verification (indices, previous hashes, Merkle roots, block hashes, PoW).
- `tests/test_all.py` - Automated unit tests covering all modules.
- `main.py` - Interactive console client supporting multiple concurrent terminal windows.

## Requirements

- Python 3.10+
- No external packages required (uses only standard library modules `json`, `os`, `datetime`, `unittest`, `tempfile`).

## How to Run

### Run the Console Client
Open one or more terminals in the project root directory and run:

```bash
python main.py