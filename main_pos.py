import os
from blockchain.wallet import (
    load_wallet,
    create_account,
    get_account,
    get_name_by_address,
    format_account,
    get_balance_from_utxo,
)
from blockchain.transactions import (
    create_special_tx,
    create_signed_tx,
    validate_transaction,
    utxo_key,
)
from blockchain.pos import (
    POS_CHAIN_FILE,
    load_pos_chain,
    save_pos_chain,
    init_pos_chain,
    build_utxo_set,
    get_stakes,
    select_validator,
    create_pos_block,
    run_pos_experiment,
)
from blockchain.verify_pos import verify_pos_chain


def ensure_chain():
    data = load_pos_chain(POS_CHAIN_FILE)
    if data is None:
        wallet = load_wallet()
        if "Victor" not in wallet:
            acc = create_account("Victor")
        else:
            acc = wallet["Victor"]
        data = init_pos_chain(acc["public_key"], POS_CHAIN_FILE)
        print(f"Initialized chain_pos.json with genesis validator {format_account('Victor', acc['public_key'])} (50 locked).")
    return data


def show_label(address):
    name = get_name_by_address(address)
    return format_account(name, address) if name else address[:12] + "..."


def print_menu():
    print("\n=== PoS Blockchain CLI (Assignment 2) ===")
    print("1. Create account (+100 faucet)")
    print("2. Show balances (available / locked)")
    print("3. Send transfer")
    print("4. Stake coins (lock)")
    print("5. Unstake coins (unlock)")
    print("6. Create block (PoS validator)")
    print("7. Verify blockchain")
    print("8. Explorer: find transaction by ID")
    print("9. Explorer: list blocks")
    print("10. Run 100-block PoS experiment")
    print("0. Exit")


def collect_utxos(address, utxo_set, locked_only=False, unlocked_only=False):
    refs = []
    total = 0
    for key, out in utxo_set.items():
        if out["receiver"] != address:
            continue
        is_locked = out.get("locked", False)
        if locked_only and not is_locked:
            continue
        if unlocked_only and is_locked:
            continue
        tx_id, idx = key.rsplit(":", 1)
        refs.append({"tx_id": tx_id, "output_index": int(idx), "amount": out["amount"]})
        total += out["amount"]
    return refs, total


def main():
    chain_data = ensure_chain()

    while True:
        print_menu()
        choice = input("Select action: ").strip()

        if choice == "0":
            break

        elif choice == "1":
            name = input("Account name: ").strip()
            try:
                acc = create_account(name)
                faucet_tx = create_special_tx("faucet", acc["public_key"], 100, note=f"Faucet for {name}")
                chain_data["pending_txs"].append(faucet_tx)
                save_pos_chain(chain_data, POS_CHAIN_FILE)
                print(f"Created {format_account(name, acc['public_key'])}. Faucet tx queued: {faucet_tx['id'][:12]}...")
            except Exception as e:
                print("Error:", e)

        elif choice == "2":
            wallet = load_wallet()
            utxo_set = build_utxo_set(chain_data["blocks"])
            print("\nBalances (confirmed UTXO):")
            for name, acc in wallet.items():
                avail, locked = get_balance_from_utxo(acc["public_key"], utxo_set)
                print(f"  {format_account(name, acc['public_key'])}: available={avail}, locked={locked}")

        elif choice == "3":
            sender_name = input("Sender name: ").strip()
            receiver_name = input("Receiver name: ").strip()
            amount = int(input("Amount (whole number): ").strip())
            note = input("Note (optional): ").strip()

            sender = get_account(sender_name)
            receiver = get_account(receiver_name)
            if not sender or not receiver:
                print("Error: Account not found in wallet.json")
                continue

            utxo_set = build_utxo_set(chain_data["blocks"])
            refs, total = collect_utxos(sender["public_key"], utxo_set, unlocked_only=True)
            if total < amount:
                print(f"Error: Not enough available coins ({total} < {amount})")
                continue

            selected = []
            acc_sum = 0
            for r in refs:
                selected.append({"tx_id": r["tx_id"], "output_index": r["output_index"]})
                acc_sum += r["amount"]
                if acc_sum >= amount:
                    break

            outputs = [{"receiver": receiver["public_key"], "amount": amount, "locked": False}]
            change = acc_sum - amount
            if change > 0:
                outputs.append({"receiver": sender["public_key"], "amount": change, "locked": False})

            tx = create_signed_tx("transfer", sender["public_key"], sender["private_key"], selected, outputs, note)
            ok, msg = validate_transaction(tx, utxo_set, chain_data["pending_txs"])
            if not ok:
                print("Rejected:", msg)
                continue
            chain_data["pending_txs"].append(tx)
            save_pos_chain(chain_data, POS_CHAIN_FILE)
            print(f"Transfer queued! TX ID: {tx['id']}")

        elif choice == "4":
            name = input("Account name to stake: ").strip()
            amount = int(input("Amount to stake: ").strip())
            acc = get_account(name)
            if not acc:
                print("Error: Account not found")
                continue
            utxo_set = build_utxo_set(chain_data["blocks"])
            refs, total = collect_utxos(acc["public_key"], utxo_set, unlocked_only=True)
            if total < amount:
                print(f"Error: Not enough available coins ({total} < {amount})")
                continue
            selected = []
            acc_sum = 0
            for r in refs:
                selected.append({"tx_id": r["tx_id"], "output_index": r["output_index"]})
                acc_sum += r["amount"]
                if acc_sum >= amount:
                    break
            outputs = [{"receiver": acc["public_key"], "amount": amount, "locked": True}]
            change = acc_sum - amount
            if change > 0:
                outputs.append({"receiver": acc["public_key"], "amount": change, "locked": False})
            tx = create_signed_tx("stake", acc["public_key"], acc["private_key"], selected, outputs, "Stake coins")
            ok, msg = validate_transaction(tx, utxo_set, chain_data["pending_txs"])
            if not ok:
                print("Rejected:", msg)
                continue
            chain_data["pending_txs"].append(tx)
            save_pos_chain(chain_data, POS_CHAIN_FILE)
            print(f"Stake queued! TX ID: {tx['id']}")

        elif choice == "5":
            name = input("Account name to unstake: ").strip()
            amount = int(input("Amount to unstake: ").strip())
            acc = get_account(name)
            if not acc:
                print("Error: Account not found")
                continue
            utxo_set = build_utxo_set(chain_data["blocks"])
            refs, total = collect_utxos(acc["public_key"], utxo_set, locked_only=True)
            if total < amount:
                print(f"Error: Not enough locked coins ({total} < {amount})")
                continue
            selected = []
            acc_sum = 0
            for r in refs:
                selected.append({"tx_id": r["tx_id"], "output_index": r["output_index"]})
                acc_sum += r["amount"]
                if acc_sum >= amount:
                    break
            outputs = [{"receiver": acc["public_key"], "amount": amount, "locked": False}]
            change = acc_sum - amount
            if change > 0:
                outputs.append({"receiver": acc["public_key"], "amount": change, "locked": True})
            tx = create_signed_tx("unstake", acc["public_key"], acc["private_key"], selected, outputs, "Unstake coins")
            ok, msg = validate_transaction(tx, utxo_set, chain_data["pending_txs"])
            if not ok:
                print("Rejected:", msg)
                continue
            chain_data["pending_txs"].append(tx)
            save_pos_chain(chain_data, POS_CHAIN_FILE)
            print(f"Unstake queued! TX ID: {tx['id']}")

        elif choice == "6":
            utxo_set = build_utxo_set(chain_data["blocks"])
            stakes = get_stakes(utxo_set)
            last_block = chain_data["blocks"][-1]
            chosen_addr = select_validator(last_block["hash"], last_block["header"]["index"] + 1, stakes)
            chosen_name = get_name_by_address(chosen_addr)
            if not chosen_name:
                print(f"Error: Chosen validator {chosen_addr[:12]}... not in local wallet")
                continue
            acc = get_account(chosen_name)
            block = create_pos_block(chain_data, acc["public_key"], acc["private_key"], POS_CHAIN_FILE)
            print(f"Created block #{block['header']['index']} by {show_label(chosen_addr)} | hash: {block['hash'][:16]}...")

        elif choice == "7":
            ok, msg = verify_pos_chain(chain_data["blocks"])
            print(f"Verification: {ok} — {msg}")

        elif choice == "8":
            tx_id = input("Enter TX ID (or prefix): ").strip()
            found = False
            for block in chain_data["blocks"]:
                for tx in block["transactions"]:
                    if tx["id"].startswith(tx_id):
                        print(f"\nFound in Block #{block['header']['index']}:")
                        print(f"  ID: {tx['id']}")
                        print(f"  Type: {tx['type']}")
                        print(f"  Note: {tx.get('note', '')}")
                        for out in tx["outputs"]:
                            state = "locked" if out.get("locked") else "available"
                            print(f"  -> {show_label(out['receiver'])}: {out['amount']} ({state})")
                        found = True
            if not found:
                print("Transaction not found.")

        elif choice == "9":
            for b in chain_data["blocks"]:
                h = b["header"]
                print(f"Block #{h['index']} | Validator: {show_label(h['validator'])} | Txs: {len(b['transactions'])} | Hash: {b['hash'][:16]}...")

        elif choice == "10":
            run_pos_experiment(100)


if __name__ == "__main__":
    main()