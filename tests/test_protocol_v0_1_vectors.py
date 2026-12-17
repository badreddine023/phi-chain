import hashlib
import json
import unittest
from pathlib import Path

from protocol import address_from_public_key, canonical_json, validate_address
from protocol.v0_1 import transaction_id, transaction_signing_preimage

VECTOR_DIR = Path(__file__).parent / "vectors" / "protocol_v0_1"


def load_vector(name):
    return json.loads((VECTOR_DIR / name).read_text(encoding="utf-8"))


class ProtocolV01VectorTests(unittest.TestCase):
    def test_transaction_serialization_and_id(self):
        vector = load_vector("transaction.json")
        encoded = canonical_json(vector["object"])
        self.assertEqual(encoded.decode("utf-8"), vector["canonical_json"])
        self.assertEqual(encoded.hex(), vector["canonical_bytes_hex"])
        self.assertEqual(transaction_id(vector["object"]), vector["transaction_id"])
        self.assertEqual(transaction_signing_preimage(vector["object"]).hex(), vector["signing_preimage_hex"])

    def test_address_vectors(self):
        vector = load_vector("address.json")
        public_key = bytes.fromhex(vector["public_key_hex"])
        self.assertEqual(address_from_public_key(public_key), vector["address"])
        for address in vector["valid_variants"]:
            self.assertEqual(validate_address(address), bytes.fromhex(vector["account_id_hex"]))

        for address in vector["invalid_variants"]:
            with self.subTest(address=address), self.assertRaises(ValueError):
                validate_address(address)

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
