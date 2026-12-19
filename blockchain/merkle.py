from hash_module.sha256 import sha256


def merkle_root(records: list[str]) -> str:
    if not records:
        return sha256("")

    level = [sha256(r) for r in records]

    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])

        next_level = []
        for i in range(0, len(level), 2):
            combined = level[i] + level[i + 1]
            next_level.append(sha256(combined))

        level = next_level

    return level[0]


def get_merkle_proof(records: list[str], index: int) -> list[dict]:
    if not records or index < 0 or index >= len(records):
        raise ValueError("Invalid record index")

    level = [sha256(r) for r in records]
    proof = []
    idx = index

    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])

        if idx % 2 == 0:
            sibling_hash = level[idx + 1]
            position = "right"
        else:
            sibling_hash = level[idx - 1]
            position = "left"

        proof.append({"hash": sibling_hash, "position": position})

        next_level = []
        for i in range(0, len(level), 2):
            next_level.append(sha256(level[i] + level[i + 1]))

        level = next_level
        idx //= 2

    return proof


def verify_merkle_proof(record: str, proof: list[dict], expected_root: str) -> bool:
    current_hash = sha256(record)

    for step in proof:
        if step["position"] == "left":
            current_hash = sha256(step["hash"] + current_hash)
        else:
            current_hash = sha256(current_hash + step["hash"])

    return current_hash == expected_root


if __name__ == "__main__":
    print("a, b:   ", merkle_root(["a", "b"]))
    print("a, b, c:", merkle_root(["a", "b", "c"]))

    sample = ["a", "b", "c"]
    root = merkle_root(sample)
    proof_b = get_merkle_proof(sample, 1)
    print("proof valid:", verify_merkle_proof("b", proof_b, root))
    print("proof fake: ", verify_merkle_proof("x", proof_b, root))