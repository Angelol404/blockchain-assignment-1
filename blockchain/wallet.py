import json
import os
from crypto.rsa import generate_keys
from hash_module.sha256 import sha256

WALLET_FILE = "wallet.json"


def key_to_str(key):
    return f"{key[0]}:{key[1]}"


def str_to_key(key_str):
    a, b = key_str.split(":")
    return (int(a), int(b))


def short_address(pub_key_str):
    h = sha256(pub_key_str)
    return f"{h[:4]}...{h[-4:]}"


def load_wallet(filepath=WALLET_FILE):
    if not os.path.exists(filepath):
        return {}
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_wallet(wallet, filepath=WALLET_FILE):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(wallet, f, indent=2)


def create_account(name, filepath=WALLET_FILE, bits=512):
    wallet = load_wallet(filepath)
    if name in wallet:
        raise ValueError(f"Account '{name}' already exists in wallet")

    pub_key, priv_key = generate_keys(bits)
    pub_str = key_to_str(pub_key)
    priv_str = key_to_str(priv_key)

    wallet[name] = {
        "name": name,
        "public_key": pub_str,
        "private_key": priv_str
    }
    save_wallet(wallet, filepath)
    return wallet[name]


def get_account(name, filepath=WALLET_FILE):
    wallet = load_wallet(filepath)
    return wallet.get(name)


def get_name_by_address(address, filepath=WALLET_FILE):
    wallet = load_wallet(filepath)
    for name, data in wallet.items():
        if data["public_key"] == address:
            return name
    return None


def format_account(name, address):
    return f"{name} ({short_address(address)})"


def get_balance_from_utxo(address, utxo_set):
    available = 0
    locked = 0
    for out in utxo_set.values():
        if out["receiver"] == address:
            if out.get("locked", False):
                locked += out["amount"]
            else:
                available += out["amount"]
    return available, locked