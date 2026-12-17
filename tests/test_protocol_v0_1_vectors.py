import hashlib
import json
import unittest
from pathlib import Path


VECTOR_DIR = Path(__file__).parent / "vectors" / "protocol_v0_1"
CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
CHARSET_REV = {character: index for index, character in enumerate(CHARSET)}
BECH32M_CONST = 0x2BC830A3


def canonical_json(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def polymod(values):
    generator = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    checksum = 1
    for value in values:
        top = checksum >> 25
        checksum = ((checksum & 0x1FFFFFF) << 5) ^ value
        for bit, item in enumerate(generator):
            if (top >> bit) & 1:
                checksum ^= item
    return checksum


def expand_hrp(hrp):
    return [ord(character) >> 5 for character in hrp] + [0] + [ord(character) & 31 for character in hrp]


def convert_bits(values, from_bits, to_bits):
    accumulator = 0
    bits = 0
    output = []
    max_value = (1 << to_bits) - 1
    for value in values:
        if value < 0 or value >> from_bits:
            raise ValueError("invalid bit group")
        accumulator = (accumulator << from_bits) | value
        bits += from_bits
        while bits >= to_bits:
            bits -= to_bits
            output.append((accumulator >> bits) & max_value)
    if bits >= from_bits or ((accumulator << (to_bits - bits)) & max_value):
        raise ValueError("non-zero padding")
    return bytes(output)


def decode_bech32m(address):
    if not address or address.lower() != address and address.upper() != address:
        raise ValueError("mixed-case address")
    address = address.lower()
    separator = address.rfind("1")
    if separator < 1 or separator + 7 > len(address):
        raise ValueError("invalid separator")
    hrp = address[:separator]
    try:
        data = [CHARSET_REV[character] for character in address[separator + 1 :]]
    except KeyError as error:
        raise ValueError("invalid character") from error
    if polymod(expand_hrp(hrp) + data) != BECH32M_CONST:
        raise ValueError("invalid checksum")
    return hrp, convert_bits(data[:-6], 5, 8)


def load_vector(name):
    return json.loads((VECTOR_DIR / name).read_text(encoding="utf-8"))


class ProtocolV01VectorTests(unittest.TestCase):
    def test_transaction_serialization_and_id(self):
        vector = load_vector("transaction.json")
        encoded = canonical_json(vector["object"])
        self.assertEqual(encoded.decode("utf-8"), vector["canonical_json"])
        self.assertEqual(encoded.hex(), vector["canonical_bytes_hex"])
        transaction_id = hashlib.sha256(b"phi-chain/transaction-id/v0.1\x00" + encoded).hexdigest()
        self.assertEqual(transaction_id, vector["transaction_id"])

        signing_object = dict(vector["object"])
        signing_object.pop("signature")
        signing_preimage = b"phi-chain/transaction/v0.1\x00" + canonical_json(signing_object)
        self.assertEqual(signing_preimage.hex(), vector["signing_preimage_hex"])

    def test_address_vectors(self):
        vector = load_vector("address.json")
        valid = vector["valid_variants"]
        self.assertEqual(valid[0], vector["address"])
        self.assertEqual(valid[1], vector["address"].upper())
        for address in valid:
            hrp, payload = decode_bech32m(address)
            self.assertEqual(hrp, "phi0")
            self.assertEqual(bytes(payload), bytes.fromhex(vector["account_id_hex"]))

        for address in vector["invalid_variants"]:
            with self.subTest(address=address):
                with self.assertRaises(ValueError):
                    decode_bech32m(address)

    def test_genesis_is_deterministic(self):
        vector = load_vector("genesis.json")
        encoded = canonical_json(vector["object"])
        self.assertEqual(encoded.decode("utf-8"), vector["canonical_json"])
        self.assertEqual(encoded.hex(), vector["canonical_bytes_hex"])
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), vector["genesis_hash"])
        self.assertEqual(vector["object"]["genesis_timestamp"], 0)
        self.assertEqual(vector["object"]["network_id"], "phi-local-v0.1")

    def test_fibonacci_is_not_in_genesis_consensus_object(self):
        vector = load_vector("genesis.json")
        encoded = vector["canonical_json"].lower()
        self.assertNotIn("fibonacci", encoded)
        self.assertNotIn("golden", encoded)
        self.assertNotIn("phi_ratio", encoded)


if __name__ == "__main__":
    unittest.main()
