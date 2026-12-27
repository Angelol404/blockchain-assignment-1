import json
import time
from hash_module.sha256 import sha256
from crypto.signature import sign, verify
from blockchain.wallet import str_to_key


def compute_tx_id(tx_type, inputs, outputs, note, timestamp):
    clean_inputs = [
        {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
        for inp in inputs
    ]
    payload = {
        "type": tx_type,
        "inputs": clean_inputs,
        "outputs": outputs,
        "note": note,
        "timestamp": timestamp,
    }
    return sha256(json.dumps(payload, sort_keys=True))


def tx_signing_message(tx_type, inputs, outputs, note):
    clean_inputs = [
        {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
        for inp in inputs
    ]
    payload = {
        "type": tx_type,
        "inputs": clean_inputs,
        "outputs": outputs,
        "note": note,
    }
    return json.dumps(payload, sort_keys=True)


def create_special_tx(tx_type, receiver_address, amount, note="", locked=False):
    timestamp = time.time()
    outputs = [{"receiver": receiver_address, "amount": amount, "locked": locked}]
    tx_id = compute_tx_id(tx_type, [], outputs, note, timestamp)
    return {
        "id": tx_id,
        "type": tx_type,
        "inputs": [],
        "outputs": outputs,
        "note": note,
        "timestamp": timestamp,
    }


def create_signed_tx(tx_type, sender_address, sender_priv_key_str, input_refs, outputs, note=""):
    timestamp = time.time()
    priv_key = str_to_key(sender_priv_key_str)
    msg = tx_signing_message(tx_type, input_refs, outputs, note)
    sig = sign(msg, priv_key)

    signed_inputs = [
        {
            "tx_id": ref["tx_id"],
            "output_index": ref["output_index"],
            "signature": sig,
        }
        for ref in input_refs
    ]
    tx_id = compute_tx_id(tx_type, signed_inputs, outputs, note, timestamp)
    return {
        "id": tx_id,
        "type": tx_type,
        "inputs": signed_inputs,
        "outputs": outputs,
        "note": note,
        "timestamp": timestamp,
    }


def utxo_key(tx_id, output_index):
    return f"{tx_id}:{output_index}"


def get_total_locked_stake(utxo_set):
    return sum(
        out["amount"]
        for out in utxo_set.values()
        if out.get("locked", False)
    )


def validate_transaction(tx, utxo_set, pending_txs=None):
    tx_type = tx.get("type")
    inputs = tx.get("inputs", [])
    outputs = tx.get("outputs", [])
    note = tx.get("note", "")

    for out in outputs:
        amount = out.get("amount")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            return False, "Amount must be a positive whole number"

    if tx_type in ("genesis", "faucet", "reward"):
        return True, "OK"

    if not inputs:
        return False, "Transaction has no inputs"

    pending_spent = set()
    if pending_txs:
        for ptx in pending_txs:
            for pinp in ptx.get("inputs", []):
                pending_spent.add(utxo_key(pinp["tx_id"], pinp["output_index"]))

    seen_in_tx = set()
    input_sum = 0
    unlocked_input_locked_sum = 0
    msg = tx_signing_message(tx_type, inputs, outputs, note)
    expected_sender = None

    for inp in inputs:
        key = utxo_key(inp["tx_id"], inp["output_index"])

        if key in seen_in_tx or key in pending_spent:
            return False, f"Double spend detected for output {key}"
        seen_in_tx.add(key)

        if key not in utxo_set:
            return False, f"Input {key} does not exist or is already spent"

        prev_out = utxo_set[key]
        owner = prev_out["receiver"]

        if expected_sender is None:
            expected_sender = owner
        elif owner != expected_sender:
            return False, "Input does not belong to the sender"

        pub_key = str_to_key(owner)
        sig = inp.get("signature")
        if sig is None or not verify(msg, sig, pub_key):
            return False, "Invalid transaction signature"

        if tx_type in ("transfer", "stake") and prev_out.get("locked", False):
            return False, "Cannot spend a locked (staked) output"

        if prev_out.get("locked", False):
            unlocked_input_locked_sum += prev_out["amount"]

        input_sum += prev_out["amount"]

    output_sum = sum(out["amount"] for out in outputs)
    if input_sum != output_sum:
        return False, f"Input sum ({input_sum}) does not equal output sum ({output_sum})"

    if tx_type == "unstake":
        new_locked = sum(out["amount"] for out in outputs if out.get("locked", False))
        remaining_locked = get_total_locked_stake(utxo_set) - unlocked_input_locked_sum + new_locked
        if remaining_locked <= 0:
            return False, "Unstake would leave no locked stake in the system"

    return True, "OK"