from crypto.signature import verify
from blockchain.wallet import str_to_key
from blockchain.transactions import validate_transaction, utxo_key
from blockchain.pos import (
    compute_pos_block_hash,
    compute_tx_merkle_root,
    get_stakes,
    select_validator,
    REWARD_AMOUNT,
)


def verify_pos_chain(blocks):
    if not blocks:
        return False, "Blockchain is empty"

    utxo_set = {}
    starting_validator = None
    faucet_accounts = set()

    for i, block in enumerate(blocks):
        header = block.get("header", {})
        txs = block.get("transactions", [])

        if header.get("index") != i:
            return False, f"Block {i}: wrong block index"

        expected_hash = compute_pos_block_hash(header)
        if block.get("hash") != expected_hash:
            return False, f"Block {i}: invalid block hash"

        expected_merkle = compute_tx_merkle_root(txs)
        if header.get("merkle_root") != expected_merkle:
            return False, f"Block {i}: invalid Merkle root"

        if i == 0:
            if header.get("previous_hash") != "0" * 64:
                return False, "Block 0: invalid previous hash"
            if len(txs) != 1 or txs[0].get("type") != "genesis":
                return False, "Block 0: must contain exactly one genesis transaction"
            gen_out = txs[0]["outputs"][0]
            if gen_out.get("amount") != 50 or not gen_out.get("locked", False):
                return False, "Block 0: genesis must give 50 locked coins"
            starting_validator = gen_out["receiver"]
            utxo_set[utxo_key(txs[0]["id"], 0)] = gen_out
            continue

        prev_block = blocks[i - 1]
        if header.get("previous_hash") != prev_block["hash"]:
            return False, f"Block {i}: invalid previous hash"

        stakes_before = get_stakes(utxo_set)
        expected_validator = select_validator(prev_block["hash"], i, stakes_before)
        if header.get("validator") != expected_validator:
            return False, f"Block {i}: wrong validator"

        sig = header.get("signature")
        if sig is None or not verify(block["hash"], sig, str_to_key(expected_validator)):
            return False, f"Block {i}: invalid validator signature"

        reward_count = 0
        for tx in txs:
            tx_type = tx.get("type")

            if tx_type == "genesis":
                return False, f"Block {i}: genesis transaction allowed only in block 0"

            if tx_type == "reward":
                reward_count += 1
                if len(tx.get("outputs", [])) != 1 or tx["outputs"][0]["amount"] != REWARD_AMOUNT:
                    return False, f"Block {i}: invalid reward amount"
                if tx["outputs"][0]["receiver"] != expected_validator:
                    return False, f"Block {i}: reward sent to wrong validator"
            elif tx_type == "faucet":
                if len(tx.get("outputs", [])) != 1 or tx["outputs"][0]["amount"] != 100:
                    return False, f"Block {i}: invalid faucet amount"
                receiver = tx["outputs"][0]["receiver"]
                if receiver == starting_validator:
                    return False, f"Block {i}: starting validator cannot receive faucet"
                if receiver in faucet_accounts:
                    return False, f"Block {i}: duplicate faucet for account"
                faucet_accounts.add(receiver)
            else:
                ok, reason = validate_transaction(tx, utxo_set)
                if not ok:
                    return False, f"Block {i}: {reason}"

            for inp in tx.get("inputs", []):
                utxo_set.pop(utxo_key(inp["tx_id"], inp["output_index"]), None)
            for idx, out in enumerate(tx.get("outputs", [])):
                utxo_set[utxo_key(tx["id"], idx)] = out

        if reward_count != 1:
            return False, f"Block {i}: must contain exactly one reward transaction"

    actual_total = sum(out["amount"] for out in utxo_set.values())
    expected_total = 50 + 100 * len(faucet_accounts) + REWARD_AMOUNT * (len(blocks) - 1)
    if actual_total != expected_total:
        return False, f"Total coins mismatch: expected {expected_total}, got {actual_total}"

    return True, "OK: Blockchain is valid"