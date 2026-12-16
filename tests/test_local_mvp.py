import math
import unittest

from core.block import Block
from core.blockchain_optimized import BlockchainOptimized


class TestLocalBlockchainMVP(unittest.TestCase):
    def setUp(self):
        self.chain = BlockchainOptimized()
        self.tx = {
            "from": "alice",
            "to": "bob",
            "amount": 10,
            "timestamp": 1_700_000_000,
        }

    def test_mine_validate_and_update_balances(self):
        self.assertTrue(self.chain.add_transaction(self.tx))
        block = self.chain.mine_pending_transactions("local-validator", difficulty=1)

        self.assertIsNotNone(block)
        self.assertEqual(self.chain.get_chain_length(), 2)
        self.assertTrue(block.hash.startswith("0"))
        self.assertTrue(self.chain.is_chain_valid())
        self.assertEqual(self.chain.get_balance("alice"), -10)
        self.assertEqual(self.chain.get_balance("bob"), 10)
        self.assertTrue(self.chain.get_cache_stats()["cache_valid"])

    def test_rejects_malformed_transactions(self):
        for invalid in (
            None,
            {"from": "alice", "to": "bob", "amount": 0, "timestamp": 1},
            {"from": "", "to": "bob", "amount": 1, "timestamp": 1},
            {"from": "alice", "to": "bob", "amount": math.nan, "timestamp": 1},
            {"from": "alice", "to": "bob", "amount": 1, "timestamp": math.inf},
            {"from": "alice", "to": "bob", "amount": True, "timestamp": 1},
        ):
            self.assertFalse(self.chain.is_valid_transaction(invalid))

    def test_detects_tampered_or_misindexed_blocks(self):
        self.assertTrue(self.chain.add_transaction(self.tx))
        block = self.chain.mine_pending_transactions("local-validator", difficulty=0)
        self.assertTrue(self.chain.is_chain_valid())

        block.data["transactions"][0]["amount"] = 99
        self.assertFalse(self.chain.is_chain_valid())

        block.data["transactions"][0]["amount"] = 10
        block.index = 7
        self.assertFalse(self.chain.is_chain_valid())

    def test_difficulty_is_bounded(self):
        block = Block(1, 1, {}, self.chain.get_latest_block().hash, "validator")
        with self.assertRaises(ValueError):
            block.mine_block(65)
        with self.assertRaises(TypeError):
            block.mine_block(1.5)


if __name__ == "__main__":
    unittest.main()
