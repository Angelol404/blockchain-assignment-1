import json
import os
from datetime import datetime, timezone
from hash_module.sha256 import sha256
from blockchain.merkle import merkle_root

CHAIN_FILE = "chain.json"


def current_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def calculate_block_hash(block: dict) -> str:
    header = block["header"]
    header_str = (
        f"{header['index']}|"
        f"{header['timestamp']}|"
        f"{header['previous_hash']}|"
        f"{header['merkle_root']}|"
        f"{header['miner']}|"
        f"{header['nonce']}"
    )
    return sha256(header_str)


def create_genesis_block(miner: str = "Genesis", message: str = "Genesis block") -> dict:
    records = [message]
    block = {
        "header": {
            "index": 0,
            "timestamp": current_timestamp(),
            "previous_hash": "0" * 64,
            "merkle_root": merkle_root(records),
            "miner": miner,
            "nonce": 0,
        },
        "records": records,
    }
    block["hash"] = calculate_block_hash(block)
    return block


def save_chain(data: dict, filepath: str = CHAIN_FILE) -> None:
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_chain(filepath: str = CHAIN_FILE) -> dict:
    if not os.path.exists(filepath):
        initial_data = {
            "blocks": [create_genesis_block()],
            "pending_records": [],
        }
        save_chain(initial_data, filepath)
        return initial_data

    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def add_pending_record(record: str, filepath: str = CHAIN_FILE) -> None:
    data = load_chain(filepath)
    data["pending_records"].append(record)
    save_chain(data, filepath)