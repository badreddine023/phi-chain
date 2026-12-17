import copy
import io
import unittest
from contextlib import redirect_stdout

from protocol import AccountLedger, ProtocolError, Wallet
from protocol.v0_1 import NETWORK_ID, verify_transaction_signature


class ProtocolV01ImplementationTests(unittest.TestCase):
    def setUp(self):
        self.sender = Wallet.from_seed(bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"))
        self.recipient = Wallet.generate()
        self.transaction = self.sender.sign_transaction(self.recipient.address, 10, 1, 0)

    def test_rfc_wallet_address_and_signature(self):
        self.assertEqual(self.sender.public_key_hex, "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
        self.assertTrue(verify_transaction_signature(self.transaction))
        self.assertNotIn("9d61b19d", repr(self.transaction))

    def test_account_apply_and_nonce_replay_rejection(self):
        ledger = AccountLedger({self.sender.address: 100})
        transaction_id = ledger.apply(self.transaction)
        self.assertEqual(len(transaction_id), 64)
        self.assertEqual(ledger.account(self.sender.address).balance, 89)
        self.assertEqual(ledger.account(self.sender.address).nonce, 1)
        self.assertEqual(ledger.account(self.recipient.address).balance, 10)
        with self.assertRaisesRegex(ProtocolError, "nonce"):
            ledger.apply(self.transaction)

    def test_tampering_is_rejected(self):
        tampered = copy.deepcopy(self.transaction)
        tampered["value"] = 11
        self.assertFalse(verify_transaction_signature(tampered))
        with self.assertRaisesRegex(ProtocolError, "signature"):
            AccountLedger({self.sender.address: 100}).apply(tampered)

    def test_wrong_network_is_rejected(self):
        wrong_network = copy.deepcopy(self.transaction)
        wrong_network["network_id"] = "phi-mainnet-v0.1"
        with self.assertRaisesRegex(ProtocolError, "network"):
            verify_transaction_signature(wrong_network)

    def test_insufficient_balance_is_rejected(self):
        with self.assertRaisesRegex(ProtocolError, "insufficient"):
            AccountLedger({self.sender.address: 10}).apply(self.transaction)

    def test_negative_and_overflow_values_are_rejected(self):
        negative = copy.deepcopy(self.transaction)
        negative["value"] = -1
        with self.assertRaisesRegex(ProtocolError, "unsigned"):
            verify_transaction_signature(negative)

        overflow = copy.deepcopy(self.transaction)
        overflow["value"] = (1 << 64)
        with self.assertRaisesRegex(ProtocolError, "range"):
            verify_transaction_signature(overflow)

    def test_private_key_is_not_serialized_or_printed(self):
        output = io.StringIO()
        with redirect_stdout(output):
            print(self.transaction)
        self.assertNotIn("9d61b19deffd5a60", output.getvalue())
        self.assertNotIn("_private_key", repr(self.sender))
        self.assertNotIn("private", repr(self.transaction).lower())

    def test_transaction_network_constant_is_fixed(self):
        self.assertEqual(self.transaction["network_id"], NETWORK_ID)


if __name__ == "__main__":
    unittest.main()
