from blockchain.block import CHAIN_FILE, add_pending_record, load_chain
from blockchain.merkle import get_merkle_proof, verify_merkle_proof
from blockchain.mining import mine_block
from blockchain.verify import verify_chain


def print_menu() -> None:
    print("\n--- Simple Blockchain Client ---")
    print("1. Add pending record")
    print("2. View pending records")
    print("3. Mine block")
    print("4. View blockchain")
    print("5. Verify blockchain")
    print("6. Verify Merkle proof for a record")
    print("0. Exit")


def handle_add_record() -> None:
    record = input("Enter record (e.g. Alice -> Bob: 10): ").strip()
    if not record:
        print("Record cannot be empty.")
        return
    add_pending_record(record, CHAIN_FILE)
    print(f"Added to pending: {record}")


def handle_view_pending() -> None:
    data = load_chain(CHAIN_FILE)
    pending = data["pending_records"]
    if not pending:
        print("No pending records.")
        return
    print("\nPending records:")
    for i, rec in enumerate(pending):
        print(f"  [{i}] {rec}")


def handle_mine_block() -> None:
    miner = input("Enter miner name: ").strip()
    if not miner:
        miner = "Miner"
    print("Mining block...")
    block = mine_block(miner, CHAIN_FILE)
    header = block["header"]
    print(f"Block #{header['index']} mined successfully!")
    print(f"  Miner:       {header['miner']}")
    print(f"  Nonce:       {header['nonce']}")
    print(f"  Merkle Root: {header['merkle_root']}")
    print(f"  Hash:        {block['hash']}")


def handle_view_chain() -> None:
    data = load_chain(CHAIN_FILE)
    blocks = data["blocks"]
    for block in blocks:
        header = block["header"]
        print(f"\nBlock #{header['index']}")
        print(f"  Timestamp:     {header['timestamp']}")
        print(f"  Miner:         {header['miner']}")
        print(f"  Previous Hash: {header['previous_hash']}")
        print(f"  Merkle Root:   {header['merkle_root']}")
        print(f"  Nonce:         {header['nonce']}")
        print(f"  Hash:          {block['hash']}")
        print(f"  Records ({len(block['records'])}):")
        for idx, rec in enumerate(block["records"]):
            print(f"    [{idx}] {rec}")


def handle_verify_chain() -> None:
    valid, message = verify_chain(CHAIN_FILE)
    if valid:
        print(f"OK: {message}")
    else:
        print(f"INVALID: {message}")


def handle_merkle_proof() -> None:
    data = load_chain(CHAIN_FILE)
    blocks = data["blocks"]
    try:
        block_index = int(input("Enter block index: ").strip())
        if block_index < 0 or block_index >= len(blocks):
            print("Block index out of range.")
            return
        block = blocks[block_index]
        records = block["records"]
        print(f"Records in Block #{block_index}:")
        for idx, rec in enumerate(records):
            print(f"  [{idx}] {rec}")
        rec_index = int(input("Enter record index: ").strip())
        proof = get_merkle_proof(records, rec_index)
        root = block["header"]["merkle_root"]
        target = records[rec_index]
        is_valid = verify_merkle_proof(target, proof, root)
        print(f"Proof steps: {len(proof)}")
        print(f"Merkle proof valid: {is_valid}")
    except ValueError:
        print("Invalid input. Please enter valid integers.")


def main() -> None:
    load_chain(CHAIN_FILE)
    while True:
        print_menu()
        choice = input("Select an option: ").strip()
        if choice == "1":
            handle_add_record()
        elif choice == "2":
            handle_view_pending()
        elif choice == "3":
            handle_mine_block()
        elif choice == "4":
            handle_view_chain()
        elif choice == "5":
            handle_verify_chain()
        elif choice == "6":
            handle_merkle_proof()
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("Unknown option. Try again.")


if __name__ == "__main__":
    main()