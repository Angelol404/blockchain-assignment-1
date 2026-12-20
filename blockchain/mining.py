from blockchain.block import (
    CHAIN_FILE,
    calculate_block_hash,
    current_timestamp,
    load_chain,
    save_chain,
)
from blockchain.merkle import merkle_root

DIFFICULTY_PREFIX = "00"
MINING_REWARD = 50


def mine_block(miner: str, filepath: str = CHAIN_FILE) -> dict:
    data = load_chain(filepath)
    blocks = data["blocks"]
    pending = data["pending_records"]

    reward_record = f"reward -> {miner}: {MINING_REWARD}"
    records = [reward_record] + pending

    last_block = blocks[-1]
    new_index = last_block["header"]["index"] + 1
    previous_hash = last_block["hash"]
    root = merkle_root(records)
    timestamp = current_timestamp()

    nonce = 0
    while True:
        block = {
            "header": {
                "index": new_index,
                "timestamp": timestamp,
                "previous_hash": previous_hash,
                "merkle_root": root,
                "miner": miner,
                "nonce": nonce,
            },
            "records": records,
        }
        block_hash = calculate_block_hash(block)
        if block_hash.startswith(DIFFICULTY_PREFIX):
            block["hash"] = block_hash
            break
        nonce += 1

    blocks.append(block)
    data["pending_records"] = []
    save_chain(data, filepath)

    return block