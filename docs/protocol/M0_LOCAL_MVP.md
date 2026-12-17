# Φ-Chain M0 local MVP protocol freeze

**Status:** Frozen for the supported local prototype.

**Scope:** One Python process, one in-memory chain, and deterministic local tests. M0 is not a network protocol and is not mainnet functionality.

The repository README is the primary user-facing source for supported behavior. This document gives the current MVP an exact boundary so experimental modules are not mistaken for implementation.

## Supported implementation

The canonical M0 code path is:

- `core/block.py` for blocks and the genesis block;
- `core/blockchain_optimized.py` for the in-memory ledger;
- `tests/test_local_mvp.py` for the supported behavior tests.

Other blockchain, consensus, wallet, P2P, deployment, and mathematical modules are experimental or historical unless they are explicitly included in this list.

## M0 block behavior

A block contains:

```text
index, timestamp, data, previous_hash, validator_id, nonce, hash
```

The block hash is a SHA-256 digest of the sorted JSON representation of the fields below:

```text
index, timestamp, data, previous_hash, validator_id, nonce
```

The genesis block has index `0` and a previous hash of 64 zero characters. The local prototype uses its existing genesis parameters for test repeatability. Those parameters are not a monetary policy, signature scheme, or distributed-consensus rule.

Mining increments `nonce` until the hexadecimal hash begins with the requested number of zero characters. The supported difficulty range is `0` through `64`.

## M0 transaction behavior

A pending transaction is a dictionary with these required fields:

```text
from, to, amount, timestamp
```

M0 accepts non-empty string identities, finite positive numeric amounts, and finite numeric timestamps. It rejects missing fields, empty identities, booleans, non-finite values, and non-positive amounts.

M0 computes balances by adding incoming amounts and subtracting outgoing amounts from the committed transaction list. It does not enforce ownership, signatures, nonces, replay protection, fees, or prevention of overspending.

## M0 validation behavior

A block is accepted locally only when:

- its previous hash equals the current chain tip hash;
- its calculated hash equals its stored hash;
- its index equals the next chain index.

The focused test suite verifies mining, balances, malformed transaction rejection, tamper detection, index detection, and difficulty bounds.

## Explicit exclusions

The following are outside M0:

- public/private keys and signatures;
- deterministic production addresses;
- account ownership enforcement;
- replay protection;
- transaction fees and issuance;
- persistent storage;
- peer-to-peer networking;
- distributed consensus;
- difficulty retargeting;
- fork choice and reorganization;
- orphan blocks and checkpoints;
- production wallet or genesis key management;
- mainnet operation.

No documentation for an excluded feature is evidence that the feature exists in M0.

## Promotion rule

A feature leaves the M0 boundary only after it has:

1. a versioned protocol section;
2. canonical serialization and test vectors;
3. an implementation in the canonical node package;
4. unit, property, and adversarial tests;
5. documentation that states its security assumptions;
6. a CI gate that fails when the behavior regresses.

Until those conditions are met, the feature remains experimental and must not be described as production functionality.
