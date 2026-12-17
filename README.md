# Φ-Chain

[![Documentation validation](https://github.com/badreddine023/phi-chain/actions/workflows/documentation.yml/badge.svg?branch=main)](https://github.com/badreddine023/phi-chain/actions/workflows/documentation.yml)

Φ-Chain is a Python prototype for experimenting with a small, single-node blockchain ledger. The supported MVP runs in memory inside one process. It is intended for local development and tests, not for operating a live network or holding real assets.

## Status
## ⚠️ Security Status: NOT PRODUCTION-READY

This is a local MVP / research prototype. It has:
- NO distributed consensus
- NO peer-to-peer networking
- NO authenticated transaction signatures
- NO persistent storage
- NO production security review

Do NOT use as a live blockchain, wallet backend, payment system,
or source of financial truth.

The merged implementation provides a bounded local MVP. The primary path is `core.blockchain_optimized.BlockchainOptimized`, exercised by `tests/test_local_mvp.py`.

The repository also contains experimental modules, research notes, web pages, deployment manifests, and older protocol code. Those files are not evidence that the project currently provides a production network.

The supported scope is frozen in the [M0 local MVP protocol](docs/protocol/M0_LOCAL_MVP.md). The README and that protocol are the reliable description of the working implementation. Other protocol, wallet, P2P, consensus, and deployment documents describe research or future work until their behavior is implemented and covered by tests.

Fibonacci and Golden Ratio values may remain experimental block parameters or future fee research. They do not replace signatures, deterministic validation, distributed consensus, or economic controls.

## Key capabilities

The local MVP can:

- Create a genesis block and maintain an in-memory list of blocks.
- Accept transaction dictionaries with `from`, `to`, `amount`, and `timestamp` fields.
- Reject missing, malformed, non-finite, non-positive, or boolean transaction values.
- Mine pending transactions into a block using SHA-256 hashing and a bounded leading-zero proof of work.
- Link blocks through the previous block hash and enforce sequential block indexes.
- Calculate address balances from committed transactions and cache balance results.
- Validate the chain and detect changed transaction data, hashes, links, or indexes.

The block model includes Fibonacci-derived values for the prototype genesis and slot data. Those values are parameters for the experiment. They are not a security mechanism, consensus rule, or requirement that transaction amounts be Fibonacci numbers.

## Quick start

The focused MVP uses Python's standard library and does not require a service, database, wallet, or network peer.

```bash
git clone https://github.com/badreddine023/phi-chain.git
cd phi-chain
python3 --version
python3 -m unittest tests.test_local_mvp -v
```

Run the small module demonstration:

```bash
python3 -m core.blockchain_optimized
```

Use the implementation directly from a Python process:

```python
from core.blockchain_optimized import BlockchainOptimized

chain = BlockchainOptimized()
chain.add_transaction({
    "from": "alice",
    "to": "bob",
    "amount": 10,
    "timestamp": 1_700_000_000,
})
block = chain.mine_pending_transactions("local-validator", difficulty=1)

assert block is not None
assert chain.is_chain_valid()
assert chain.get_balance("alice") == -10
assert chain.get_balance("bob") == 10
```

`difficulty` must be an integer from `0` through `64`. Mining returns `None` when there are no pending transactions.

## Architecture

The supported local path is deliberately small:

1. `core/block.py` defines `Block` and `GenesisBlock`. A block stores an index, timestamp, data, previous hash, validator identifier, nonce, and SHA-256 hash.
2. `core/blockchain_optimized.py` defines `BlockchainOptimized`. It owns the chain, pending transaction list, balance cache, and validation state.
3. `tests/test_local_mvp.py` checks the main local workflow, input rejection, tamper detection, and proof-of-work bounds.

The rest of the repository is organized around additional experiments:

```text
core/          Block, blockchain, mathematical, and protocol prototypes
crypto/        Hashing, address, key, and proof-of-concept crypto modules
network/       Peer and P2P experiments
consensus/     Consensus-related experiments and specifications
smart_contracts/ Contract and VM prototypes
tests/         Focused MVP tests plus broader experimental tests
docs/          Architecture notes, reports, and protocol drafts
web/           Static demos and visualizations
tools/         Development, audit, and deployment utilities
deployments/   Example deployment artifacts and manifests
```

## Testing and validation

Run the supported focused suite from the repository root:

```bash
python3 -m unittest tests.test_local_mvp -v
```

The suite currently covers four cases: successful mining and balances, malformed transaction rejection, tampered or misindexed block detection, and difficulty type/range checks.

The repository contains additional test files that target experimental components and may require modules or dependencies outside the bounded MVP. Run those tests separately after reviewing their imports and assumptions. A passing experimental test does not expand the supported MVP scope.

## Roadmap

Future work should be treated as separate engineering milestones and specified before implementation:

- Define a stable transaction and block schema with authenticated signatures and replay protection.
- Add durable storage and recovery semantics instead of process-local state.
- Specify and implement a network protocol with peer authentication and message handling.
- Select, specify, and test a distributed consensus protocol with adversarial and failure analysis.
- Add reproducible API behavior, operational telemetry, security review, and deployment documentation.
- Expand automated tests around persistence, malformed input, resource limits, and compatibility.

## Explicit limitations

This MVP is not production-ready. It has no distributed consensus, peer-to-peer synchronization, fork choice, finality, authenticated transaction signatures, key management, persistent storage, database, network API, access control, or production security review. The validator identifier is metadata supplied by the caller; it does not prove validator authority.

Balances are derived from accepted transaction dictionaries. The implementation does not enforce ownership, prevent overspending, validate nonces, or provide a monetary supply model. The in-memory chain is lost when the process exits. Proof of work is a local demonstration and does not provide network security. Fibonacci and golden-ratio values do not provide cryptographic protection.

Do not use this repository as a live blockchain, wallet backend, payment system, or source of financial truth.
