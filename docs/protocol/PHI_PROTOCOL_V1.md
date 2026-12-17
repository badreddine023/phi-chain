# Φ-Chain protocol v1 — proposed specification

**Status:** Proposed. Not implemented by the current local MVP.

**Scope:** This document defines the protocol boundary that an independent client must follow to interoperate with a Φ-Chain v1 network. It is separate from Python modules, deployment scripts, and experimental research documents.

The current repository remains a single-process, in-memory prototype. A node is not v1-compatible until it implements the rules in this document and passes the conformance tests described below.

## 1. Canonical implementation boundary

Φ-Chain v1 has one protocol implementation and one protocol specification. Older implementations remain historical material until they are migrated or archived.

The v1 node is divided into these layers:

1. **Wire layer:** canonical encoding, message framing, and transport.
2. **Cryptographic layer:** hashes, signatures, addresses, and key handling.
3. **Ledger layer:** transactions, account state, blocks, and Merkle commitments.
4. **Consensus layer:** proof of work, validation, fork choice, reorganization, and finality.
5. **Storage layer:** durable blocks, state, indexes, recovery, and migrations.
6. **Network layer:** peer discovery, synchronization, propagation, and abuse controls.

A module is not part of v1 because its name contains `consensus`, `harmony`, `coherence`, `quantum`, or `superposition`. It must provide executable behavior, tests, and a written security analysis.

## 2. Protocol identifiers and versioning

| Parameter | v1 value |
| --- | --- |
| Protocol name | `phi-chain` |
| Protocol version | `1` |
| Mainnet network identifier | `phi-mainnet-v1` |
| Testnet network identifier | `phi-testnet-v1` |
| Hash function | SHA-256 |
| Signature scheme | Ed25519 |
| Canonical object encoding | Deterministic CBOR as defined by RFC 8949 |
| Monetary unit | `PHI` |
| Atomic unit | `1e-8 PHI` |
| Target block interval | 600 seconds |
| Difficulty adjustment interval | 2,016 blocks |

Every signed or hashed object includes a domain tag containing the protocol name, network identifier, object type, and protocol version. A v1 client must reject an object with an unknown network identifier or protocol version.

Protocol parameters are not inferred from Fibonacci values. A parameter changes only through the versioned activation process defined in Section 12.

## 3. Canonical encoding and hashing

All hashes operate on deterministic CBOR bytes. Map keys are sorted by deterministic CBOR order. Floating-point values are forbidden in consensus objects. Integer values use the smallest valid integer representation.

The hash of an object is:

```text
SHA256(domain_tag || 0x00 || deterministic_cbor(object_without_hash))
```

The `domain_tag` is an ASCII string such as:

```text
phi-chain/phi-mainnet-v1/transaction/1
```

A client must reject duplicate map keys, non-canonical encodings, unknown required fields, invalid integer ranges, and trailing bytes.

## 4. Account model

V1 uses an account model because the current project already exposes balances and because account state gives a smaller first implementation than a UTXO migration.

Each account has:

```text
address:        32-byte account identifier
balance:        unsigned 64-bit atomic units
nonce:          unsigned 64-bit sequence number
code_hash:      32-byte hash, zero for a normal account
storage_root:   32-byte hash, zero for a normal account
```

The initial v1 release supports normal accounts only. Smart-contract accounts are reserved for a later protocol version.

A transaction is valid only when:

- the sender address is derived from the signing public key;
- the signature is valid for the exact canonical transaction bytes;
- the transaction nonce equals the sender account nonce;
- the sender can pay both value and fee;
- the recipient address is valid;
- the value and fee are non-negative integers;
- the transaction does not overflow account balances;
- the transaction uses the active network identifier and protocol version.

A transaction increments the sender nonce exactly once. Failed transactions do not change state and are not included in a valid block.

## 5. Keys, signatures, and addresses

### 5.1 Key pairs

V1 uses Ed25519 key pairs:

- private key: 32 bytes;
- public key: 32 bytes;
- signature: 64 bytes.

Private keys are generated with a cryptographically secure operating-system random source. Private keys never appear in logs, API responses, transaction payloads, genesis files, or crash reports.

### 5.2 Signature preimage

A transaction signature covers:

```text
phi-chain/phi-mainnet-v1/transaction/1 || 0x00 || canonical_transaction_without_signature
```

The signature field is excluded from its own preimage. Public keys and signatures are fixed-length byte strings. Alternative encodings are rejected.

### 5.3 Address derivation

The account identifier is:

```text
account_id = SHA256("phi-chain/account/1" || public_key)
```

The human-readable address uses Bech32m:

```text
mainnet: phi1...
testnet: tphi1...
```

The payload contains the full 32-byte account identifier. A client must reject a valid checksum with the wrong network prefix.

### 5.4 Replay protection

Replay protection uses three independent fields:

1. network identifier;
2. protocol version and domain tag;
3. account nonce.

A transaction valid on testnet is invalid on mainnet. A transaction already accepted at nonce `n` cannot be accepted again for that account at nonce `n`.

## 6. Transaction schema

The v1 transaction object is:

```text
{
  version:     1,
  network_id:  text,
  sender:      bytes(32),
  recipient:   bytes(32),
  nonce:       uint64,
  value:       uint64,
  fee:         uint64,
  public_key:  bytes(32),
  signature:   bytes(64)
}
```

`value` and `fee` are atomic units. Transactions have no implicit decimal conversion. A transaction with an unknown version, wrong network, invalid signature, wrong nonce, insufficient balance, or arithmetic overflow is invalid.

The minimum fee is a consensus parameter. For v1 it is `1` atomic unit. A block proposer may include higher-fee transactions first, but it may not include a transaction below the minimum fee.

## 7. Block schema

The v1 block header is:

```text
{
  version:             1,
  network_id:          text,
  height:              uint64,
  previous_block_hash: bytes(32),
  merkle_root:         bytes(32),
  state_root:          bytes(32),
  timestamp:           uint64,
  target:              uint256,
  nonce:               uint64
}
```

The block body is:

```text
{
  transactions: array of Transaction,
  proposer:      bytes(32),
  reward:        uint64,
  fees:          uint64
}
```

The block identifier is the SHA-256 hash of the canonical header. The block reward and fees must equal the values derived from the monetary policy and the included transactions. A proposer identity is not an authorization to mint additional units.

## 8. Merkle trees and state commitments

Transactions are leaves in a binary Merkle tree. Leaves are domain-separated:

```text
leaf_hash = SHA256("phi-chain/tx-leaf/1" || 0x00 || tx_hash)
```

Internal nodes are:

```text
node_hash = SHA256("phi-chain/merkle-node/1" || 0x00 || left || right)
```

When a level contains an odd number of nodes, the final node is duplicated. The empty transaction list has a defined zero root. Proofs contain the sibling hashes and the left/right direction for each level.

The state root commits to the canonical account-state tree. The tree format and proof encoding must be published before v1 activation. A node must verify both the transaction root and the state root before accepting a block.

## 9. Genesis block

The genesis block is identified by the network identifier and a published genesis hash. It has:

- height `0`;
- previous block hash of 32 zero bytes;
- no transactions;
- no block reward;
- zero initial account allocation in the default public network;
- the v1 parameter set embedded in canonical form.

A private or test deployment may define allocations in a separate signed genesis manifest. Those allocations must list the destination address and exact atomic amount. Genesis allocations count toward the maximum supply.

## 10. Monetary policy

### 10.1 Supply

The maximum supply is **21,000,000 PHI**, or `2,100,000,000,000,000` atomic units.

No transaction, fee, reward, or migration may increase total supply above this limit.

### 10.2 Block subsidy

The initial block subsidy is **100 PHI**. The subsidy is reduced by half every 210,000 blocks:

```text
subsidy(height) = floor(100 PHI / 2^(height // 210000))
```

When the subsidy is less than one atomic unit, it becomes zero. With a 600-second target interval and no genesis allocation, the geometric emission sums to 21,000,000 PHI before rounding is applied.

A block may claim only:

```text
block_reward = subsidy(height) + sum(included_transaction.fee)
```

### 10.3 Fees

Fees are paid by the sender and transferred to the block proposer. Fees are not newly issued. A transaction with a fee below one atomic unit is invalid.

### 10.4 Arithmetic

All monetary arithmetic uses unsigned integers in atomic units. Addition must check overflow before committing state. No floating-point operation is allowed in consensus or wallet signing code. Division rounds down unless a future protocol version specifies another rule.

### 10.5 Supply accounting

A node maintains a supply invariant:

```text
circulating_supply <= maximum_supply
```

The node must be able to reconstruct supply from genesis allocations, valid issuance, burned units if later introduced, and account balances. A failed invariant check stops block acceptance.

### 10.6 Policy changes and bug migration

The monetary policy is immutable within v1. A supply or emission change requires a new protocol version, a new network identifier, a migration design, and explicit activation rules. Emergency migration cannot silently mint units or rewrite balances.

## 11. Proof of work and block validation

V1 uses SHA-256 proof of work as its initial consensus mechanism. A valid block hash interpreted as an unsigned 256-bit integer must be less than or equal to the target in the header.

Independent validation performs these checks in order:

1. decode canonical bytes;
2. verify network and protocol version;
3. verify height and previous hash;
4. verify timestamp bounds;
5. verify target and proof of work;
6. verify transaction signatures and account nonces;
7. verify transaction ordering and duplicate prevention;
8. verify Merkle root;
9. execute transactions against the parent state;
10. verify state root, fee total, subsidy, and supply invariant.

Difficulty is adjusted every 2,016 blocks. The next target is derived from the observed time for the interval and the 600-second target. The adjustment is bounded to a factor of four in either direction. The genesis target is fixed in the network manifest.

## 12. Fork choice, reorganization, and finality

The canonical chain is the valid chain with the greatest cumulative work. Height alone is not a fork-choice rule.

A node may reorganize to a higher-work chain when:

- every new block validates independently;
- the common ancestor is known;
- transactions are disconnected from the old branch and re-executed against the new parent state;
- invalid or conflicting transactions are returned to the mempool only if they remain valid;
- state and indexes are updated atomically.

Orphan blocks are stored temporarily by hash when their parent is unknown. Orphans expire after a bounded time and are rechecked when the parent arrives.

V1 has probabilistic finality. A local policy may display a transaction as confirmed after six valid blocks, but this is not an absolute finality guarantee. A checkpoint is a signed network parameter containing height, block hash, cumulative work, and activation version. Nodes reject a reorganization below the last trusted checkpoint unless an explicitly activated recovery procedure is used.

Checkpoint signatures and activation rules are published with each network manifest. A checkpoint must never be used to hide an invalid block.

Protocol parameter activation uses a versioned deployment record with an activation height and network identifier. Nodes do not activate a parameter merely because a peer advertises it.

## 13. P2P networking

V1 peers use authenticated encrypted transport. The minimum transport is TLS 1.3 with a node identity certificate or an equivalent authenticated channel. Plaintext peer connections are not part of the mainnet protocol.

The handshake exchanges:

```text
network_id, protocol_version, node_id, software_version,
services, best_height, best_block_hash, timestamp, nonce
```

A node rejects mismatched network identifiers and unsupported versions.

Required P2P behaviors:

- peer discovery through configured seeds, DNS seeds, and persisted peers;
- bounded inbound and outbound peer counts;
- connection timeouts and exponential backoff;
- rate limits for messages, headers, blocks, transactions, and inventory;
- temporary bans for protocol violations and repeated invalid data;
- inventory announcements using object hashes;
- `getheaders` and header-first synchronization;
- `getdata` and bounded block/transaction responses;
- validation before relay;
- deterministic local multi-node test networks.

The node must limit peer diversity by network prefix and avoid selecting all peers from one address range. It must rotate outbound peers and reserve connections for block synchronization to reduce eclipse risk. Transaction and block relay must use bounded queues to limit denial-of-service impact.

Bloom or compact-block protocols are optional. They may be added only after the basic inventory and header-first protocol is tested.

## 14. Persistent and crash-safe storage

The node must use a durable database rather than an in-memory chain list. The storage interface contains separate logical stores for:

- block headers and bodies indexed by hash and height;
- transaction records indexed by transaction hash;
- account state and state-root metadata;
- canonical-chain and checkpoint metadata;
- peer records and protocol state;
- schema and migration versions.

Block acceptance uses a write-ahead journal or equivalent atomic transaction. A crash may leave an incomplete journal record, but it must not leave a committed block with an uncommitted state root.

Recovery performs:

1. database integrity checks;
2. journal replay or rollback;
3. canonical-chain verification from the last durable checkpoint;
4. state-root verification;
5. index rebuild when needed;
6. a clear operator-visible recovery result.

The node supports controlled reindexing from stored blocks. Pruning removes data only when the checkpoint and state-recovery policy permits it. Every stored object includes a content hash or checksum. Database migrations have monotonic versions, dry-run support, rollback guidance, and tests against a copy of production data.

## 15. Security engineering requirements

Before v1 mainnet release, the project must publish a threat model covering:

- malicious transaction authors;
- dishonest block proposers;
- majority hash-power attacks;
- eclipse and Sybil attacks;
- replay and signature malleability;
- malformed network messages;
- storage corruption and crash recovery;
- compromised keys and operator accounts;
- dependency and build compromise;
- denial of service.

The release gate requires:

- independent cryptography review;
- property-based tests for serialization, signatures, state transitions, and monetary invariants;
- fuzz tests for every network decoder and block/transaction parser;
- adversarial network and consensus tests;
- isolated seed and private-key handling;
- reproducible build instructions and locked dependencies;
- static analysis, dependency auditing, secret scanning, and dynamic tests;
- wallet and genesis-process review;
- no private-key material in console output, API responses, logs, or crash reports;
- a responsible disclosure policy and security contact;
- a bug bounty only after scope, eligibility, and reward rules are published.

## 16. Conformance levels

| Level | Meaning |
| --- | --- |
| L0 | Local prototype. In-memory, single-process behavior. This is the current MVP level. |
| L1 | Deterministic serialization, accounts, Ed25519 signatures, nonces, and monetary accounting. |
| L2 | Durable storage, independent block validation, PoW, difficulty, fork choice, and recovery. |
| L3 | Interoperable P2P networking, synchronization, adversarial tests, and authenticated transport. |
| L4 | Independent security review, reproducible builds, public disclosure process, and release evidence. |

Only L3 or higher may be described as a network node. Only L4 may be described as a security-reviewed mainnet implementation.

## 17. Implementation order

1. Freeze this specification and publish test vectors.
2. Select one canonical node package and archive or label competing implementations.
3. Implement canonical CBOR, SHA-256 domains, Ed25519 accounts, addresses, and nonces.
4. Implement the monetary state transition and supply invariants.
5. Implement block validation, PoW, difficulty, fork choice, reorganization, and checkpoints.
6. Add durable storage, journal recovery, reindexing, and migrations.
7. Add authenticated P2P transport, synchronization, relay, peer scoring, and bans.
8. Run property, fuzz, adversarial, and failure-recovery tests.
9. Complete independent review before any production-network claim.

The Fibonacci and Golden Ratio concepts may remain research parameters or application-level experiments. They do not change signatures, address derivation, monetary issuance, consensus safety, or network interoperability unless a future specification proves and activates such a change.

## 18. Production implementation language

Python remains useful for the L0 reference prototype, test vectors, documentation tools, and conformance tests. It is not the target language for a production node.

The production node should use Rust or Go after a language evaluation against the protocol requirements. The selected implementation must provide:

- compiled binaries with reproducible build instructions;
- race-safe peer, mempool, storage, and consensus code;
- strict limits for memory, CPU, message size, queue depth, and open connections;
- deterministic CBOR encoding and decoding with no floating-point consensus behavior;
- efficient batch-capable Ed25519 verification;
- explicit cancellation and timeout handling for every network operation;
- large-scale testnet benchmarks for synchronization, block validation, storage recovery, and peer churn;
- fuzzing and race detection in continuous integration.

The migration is staged:

1. Freeze the Python implementation as a protocol test oracle.
2. Publish canonical serialization, signature, address, transaction, block, and state-transition test vectors.
3. Implement a small compiled validator that passes the vectors before adding networking.
4. Run the Python and compiled implementations against the same generated blocks and state transitions.
5. Add storage and P2P only after cross-implementation agreement is stable.
6. Retire Python from production node and wallet paths after the compiled implementation reaches the required conformance level.

The compiled node must not copy undocumented behavior from the experimental Python modules. Any behavior that affects interoperability belongs in this specification first.

## 19. Testnet before mainnet

The repository is not mainnet-ready. A mainnet release requires this order:

1. unit and property tests;
2. a local multi-process network;
3. a public testnet;
4. at least two independently written node implementations;
5. a long-running adversarial testnet;
6. a reproducible genesis build;
7. independent security and cryptography audits;
8. mainnet release.

The canonical genesis timestamp, genesis schema, hash derivation, and CI artifact verification are launch blockers. They must be deterministic and independently reproduced before a public network is announced.

## 20. Versioned delivery roadmap

Each milestone has one purpose and one release gate. Work from a later milestone must not be presented as evidence that an earlier gate has passed.

| Milestone | Deliverable | Exit gate |
| --- | --- | --- |
| M0 — Protocol freeze | Freeze v1 schemas, domains, parameters, and test vectors | Two independent parsers agree on all published vectors |
| M1 — Account model | Implement accounts, nonces, balance rules, and supply invariants | State-transition vectors pass, including overflow and replay rejection |
| M2 — Signatures and wallet | Implement Ed25519 keys, addresses, signing, verification, and secure key storage | Address and signature vectors pass without key material in logs or APIs |
| M3 — Persistent node database | Implement indexed blocks, durable state, atomic writes, rollback, recovery, and migrations | Crash and reindex tests restore the same state root |
| M4 — P2P protocol | Implement authenticated transport, discovery, handshake, inventory, propagation, and synchronization | Deterministic multi-process network passes timeout, ban, and sync tests |
| M5 — Independent consensus | Implement validation, PoW, difficulty, fork choice, orphan handling, checkpoints, and reorganization | Independent implementation agrees on valid and invalid chain fixtures |
| M6 — Testnet | Run a local network followed by a public testnet | Testnet runs for the defined observation period without unresolved consensus faults |
| M7 — Security audits | Complete cryptography, wallet, genesis, network, storage, and dependency reviews | Findings are resolved or explicitly accepted by maintainers |
| M8 — Mainnet | Reproduce genesis and publish the release artifacts | All launch gates pass and the mainnet change record is approved |

## 21. Required CI gates

The CI pipeline must enforce these checks before a milestone can advance:

- every supported test suite, with legacy suites either repaired or explicitly isolated;
- Markdown and documentation consistency;
- deterministic genesis generation and hash verification;
- address encoding and validation vectors;
- transaction encoding and state-transition vectors;
- Ed25519 signature generation and verification vectors;
- Merkle root and proof vectors;
- canonical block serialization vectors;
- fork choice and chain reorganization fixtures;
- orphan block and checkpoint behavior;
- multi-process P2P synchronization and timeout tests;
- crash recovery, reindexing, migration, and corruption-detection tests;
- dependency lock, reproducible build, static analysis, secret scan, and dynamic analysis;
- CI artifact checksum and provenance verification.

The repository currently has active documentation validation, focused MVP tests, Python compilation, formatting, static analysis, dependency-audit, CodeQL, and immutable-action checks. The genesis, address, transaction, signature, Merkle, block-serialization, reorganization, P2P, and storage gates become mandatory as their corresponding milestones are implemented. They must not be represented as passing before their vectors and fixtures exist.
