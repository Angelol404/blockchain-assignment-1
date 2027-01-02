import copy
import unittest
from crypto.rsa import mod_pow, generate_keys
from crypto.signature import sign, verify
from blockchain.wallet import key_to_str
from blockchain.transactions import create_special_tx, create_signed_tx, validate_transaction, utxo_key
from blockchain.pos import create_genesis_block, create_pos_block, build_utxo_set
from blockchain.verify_pos import verify_pos_chain


class TestAssignment2(unittest.TestCase):
    def test_rsa_example(self):
        c = mod_pow(65, 17, 3233)
        self.assertEqual(c, 2790)
        self.assertEqual(mod_pow(c, 2753, 3233), 65)

    def test_signature_cases(self):
        pub1, priv1 = generate_keys(512)
        pub2, _ = generate_keys(512)
        msg = "Alice -> Bob: 30"
        sig = sign(msg, priv1)
        self.assertTrue(verify(msg, sig, pub1))
        self.assertFalse(verify("Alice -> Bob: 300", sig, pub1))
        self.assertFalse(verify(msg, sig, pub2))

    def test_four_attacks(self):
        pub_v, priv_v = generate_keys(512)
        pub_a, priv_a = generate_keys(512)
        addr_v, sk_v = key_to_str(pub_v), key_to_str(priv_v)
        addr_a, sk_a = key_to_str(pub_a), key_to_str(priv_a)

        genesis = create_genesis_block(addr_v)
        chain_data = {"pending_txs": [], "blocks": [genesis]}

        faucet = create_special_tx("faucet", addr_a, 100)
        chain_data["pending_txs"].append(faucet)
        create_pos_block(chain_data, addr_v, sk_v, filepath="_tmp_chain.json")

        utxo = build_utxo_set(chain_data["blocks"])
        valid_tx = create_signed_tx(
            "transfer",
            addr_a,
            sk_a,
            [{"tx_id": faucet["id"], "output_index": 0}],
            [{"receiver": addr_v, "amount": 100, "locked": False}],
        )
        chain_data["pending_txs"].append(valid_tx)
        create_pos_block(chain_data, addr_v, sk_v, filepath="_tmp_chain.json")

        ok, msg = verify_pos_chain(chain_data["blocks"])
        self.assertTrue(ok, msg)

        tampered_amount = copy.deepcopy(chain_data["blocks"])
        tampered_amount[2]["transactions"][1]["outputs"][0]["amount"] = 999
        ok, _ = verify_pos_chain(tampered_amount)
        self.assertFalse(ok)

        double_spend_tx = create_signed_tx(
            "transfer",
            addr_a,
            sk_a,
            [{"tx_id": faucet["id"], "output_index": 0}],
            [{"receiver": addr_v, "amount": 100, "locked": False}],
        )
        ok, _ = validate_transaction(double_spend_tx, build_utxo_set(chain_data["blocks"]))
        self.assertFalse(ok)

        forged_sig = copy.deepcopy(chain_data["blocks"])
        forged_sig[2]["transactions"][1]["inputs"][0]["signature"] += 1
        ok, _ = verify_pos_chain(forged_sig)
        self.assertFalse(ok)

        wrong_validator = copy.deepcopy(chain_data["blocks"])
        wrong_validator[2]["header"]["validator"] = addr_a
        ok, _ = verify_pos_chain(wrong_validator)
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()