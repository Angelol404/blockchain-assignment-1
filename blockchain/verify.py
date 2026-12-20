from blockchain.block import CHAIN_FILE, calculate_block_hash, load_chain
from blockchain.merkle import merkle_root
from blockchain.mining import DIFFICULTY_PREFIX


def verify_chain(filepath: str = CHAIN_FILE) -> tuple[bool, str]:
    data = load_chain(filepath)
    blocks = data["blocks"]

    if not blocks:
        return False, "Blockchain is empty"

    for i, block in enumerate(blocks):
        header = block["header"]
        records = block["records"]

        if header["index"] != i:
            return False, f"Block {header['index']}: invalid index (expected {i})"

        if i > 0:
            prev_block = blocks[i - 1]
            if header["previous_hash"] != prev_block["hash"]:
                return False, f"Block {i}: wrong previous block hash"

        expected_merkle = merkle_root(records)
        if header["merkle_root"] != expected_merkle:
            return False, f"Block {i}: wrong Merkle root"

        expected_hash = calculate_block_hash(block)
        if block["hash"] != expected_hash:
            return False, f"Block {i}: wrong block hash"

        if i > 0 and not block["hash"].startswith(DIFFICULTY_PREFIX):
            return False, f"Block {i}: hash does not start with {DIFFICULTY_PREFIX}"

    return True, "Blockchain is valid"