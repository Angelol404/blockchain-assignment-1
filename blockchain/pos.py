import json
import os
import time
from hash_module.sha256 import sha256
from blockchain.merkle import merkle_root as compute_merkle_root
from crypto.signature import sign
from blockchain.wallet import str_to_key
from blockchain.transactions import create_special_tx, utxo_key

POS_CHAIN_FILE = "chain_pos.json"
REWARD_AMOUNT = 10


def compute_pos_block_hash(header):
    header_no_sig = {
        "index": header["index"],
        "timestamp": header["timestamp"],
        "validator": header["validator"],
        "previous_hash": header["previous_hash"],
        "merkle_root": header["merkle_root"],
    }
    return sha256(json.dumps(header_no_sig, sort_keys=True))


def compute_tx_merkle_root(transactions):
    tx_strings = [json.dumps(tx, sort_keys=True) for tx in transactions]
    return compute_merkle_root(tx_strings)


def create_genesis_block(validator_address):
    genesis_tx = create_special_tx(
        tx_type="genesis",
        receiver_address=validator_address,
        amount=50,
        note="Genesis stake",
        locked=True,
    )
    txs = [genesis_tx]
    header = {
        "index": 0,
        "timestamp": time.time(),
        "validator": validator_address,
        "previous_hash": "0" * 64,
        "merkle_root": compute_tx_merkle_root(txs),
        "signature": None,
    }
    block_hash = compute_pos_block_hash(header)
    return {
        "header": header,
        "transactions": txs,
        "hash": block_hash,
    }


def load_pos_chain(filepath=POS_CHAIN_FILE):
    if not os.path.exists(filepath):
        return None
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_pos_chain(data, filepath=POS_CHAIN_FILE):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def init_pos_chain(validator_address, filepath=POS_CHAIN_FILE):
    genesis = create_genesis_block(validator_address)
    data = {
        "pending_txs": [],
        "blocks": [genesis],
    }
    save_pos_chain(data, filepath)
    return data


def build_utxo_set(blocks):
    utxo_set = {}
    for block in blocks:
        for tx in block["transactions"]:
            for inp in tx.get("inputs", []):
                key = utxo_key(inp["tx_id"], inp["output_index"])
                utxo_set.pop(key, None)
            for idx, out in enumerate(tx.get("outputs", [])):
                utxo_set[utxo_key(tx["id"], idx)] = out
    return utxo_set


def get_stakes(utxo_set):
    stakes = {}
    for out in utxo_set.values():
        if out.get("locked", False):
            addr = out["receiver"]
            stakes[addr] = stakes.get(addr, 0) + out["amount"]
    return stakes


def select_validator(prev_hash, block_index, stakes):
    total_stake = sum(stakes.values())
    if total_stake <= 0:
        raise ValueError("Total stake must be greater than zero")

    seed = int(sha256(f"{prev_hash}{block_index}"), 16)
    ticket = seed % total_stake

    running = 0
    for address in sorted(stakes.keys()):
        running += stakes[address]
        if running > ticket:
            return address

    return sorted(stakes.keys())[-1]


def create_pos_block(chain_data, validator_address, validator_priv_key_str, filepath=POS_CHAIN_FILE):
    blocks = chain_data["blocks"]
    pending_txs = list(chain_data["pending_txs"])
    last_block = blocks[-1]
    new_index = last_block["header"]["index"] + 1

    utxo_set = build_utxo_set(blocks)
    stakes = get_stakes(utxo_set)
    chosen = select_validator(last_block["hash"], new_index, stakes)

    if chosen != validator_address:
        raise ValueError(f"It is not your turn. Chosen validator: {chosen}")

    reward_tx = create_special_tx(
        tx_type="reward",
        receiver_address=validator_address,
        amount=REWARD_AMOUNT,
        note=f"Block {new_index} reward",
        locked=False,
    )
    txs = [reward_tx] + pending_txs

    header = {
        "index": new_index,
        "timestamp": time.time(),
        "validator": validator_address,
        "previous_hash": last_block["hash"],
        "merkle_root": compute_tx_merkle_root(txs),
        "signature": None,
    }
    block_hash = compute_pos_block_hash(header)
    header["signature"] = sign(block_hash, str_to_key(validator_priv_key_str))

    new_block = {
        "header": header,
        "transactions": txs,
        "hash": block_hash,
    }
    chain_data["blocks"].append(new_block)
    chain_data["pending_txs"] = []
    save_pos_chain(chain_data, filepath)
    return new_block


def run_pos_experiment(num_blocks=100):
    stakes = {
        "Victor": 50,
        "Bob": 30,
        "Alice": 20,
    }
    counts = {name: 0 for name in stakes}
    prev_hash = "0" * 64

    for i in range(1, num_blocks + 1):
        chosen = select_validator(prev_hash, i, stakes)
        counts[chosen] += 1
        prev_hash = sha256(f"{prev_hash}:{i}:{chosen}")

    print(f"PoS Experiment ({num_blocks} blocks):")
    total = sum(stakes.values())
    for name, stake in stakes.items():
        stake_pct = (stake / total) * 100
        block_pct = (counts[name] / num_blocks) * 100
        print(f"  {name}: stake={stake} ({stake_pct:.1f}%) | blocks={counts[name]} ({block_pct:.1f}%)")
    return counts