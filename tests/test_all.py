import json
import os
import tempfile
import unittest

from hash_module.sha256 import avalanche_diff, sha256
from blockchain.merkle import get_merkle_proof, merkle_root, verify_merkle_proof
from blockchain.block import add_pending_record, load_chain
from blockchain.mining import DIFFICULTY_PREFIX, mine_block
from blockchain.verify import verify_chain


class TestBlockchain(unittest.TestCase):
    def test_sha256_vectors(self):
        self.assertEqual(
            sha256(""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )
        self.assertEqual(
            sha256("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_avalanche_effect(self):
        diff = avalanche_diff("hello", "hellp")
        self.assertGreater(diff, 90)
        self.assertLess(diff, 166)

    def test_merkle_root_vectors(self):
        self.assertEqual(
            merkle_root(["a", "b"]),
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )
        self.assertEqual(
            merkle_root(["a", "b", "c"]),
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )

    def test_merkle_proof(self):
        records = ["tx1", "tx2", "tx3", "tx4", "tx5"]
        root = merkle_root(records)
        proof = get_merkle_proof(records, 2)
        self.assertTrue(verify_merkle_proof("tx3", proof, root))
        self.assertFalse(verify_merkle_proof("fake_tx", proof, root))

    def test_mining_and_verification(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            chain_path = os.path.join(tmpdir, "test_chain.json")

            data = load_chain(chain_path)
            self.assertEqual(len(data["blocks"]), 1)

            add_pending_record("Alice -> Bob: 10", chain_path)
            block1 = mine_block("MinerA", chain_path)
            self.assertTrue(block1["hash"].startswith(DIFFICULTY_PREFIX))

            add_pending_record("Bob -> Charlie: 5", chain_path)
            block2 = mine_block("MinerB", chain_path)
            self.assertTrue(block2["hash"].startswith(DIFFICULTY_PREFIX))

            valid, msg = verify_chain(chain_path)
            self.assertTrue(valid, msg)

            with open(chain_path, "r", encoding="utf-8") as f:
                tampered = json.load(f)
            tampered["blocks"][1]["records"][1] = "Alice -> Bob: 999999"
            with open(chain_path, "w", encoding="utf-8") as f:
                json.dump(tampered, f, indent=2)

            valid, msg = verify_chain(chain_path)
            self.assertFalse(valid)
            self.assertIn("Block 1", msg)


if __name__ == "__main__":
    unittest.main()