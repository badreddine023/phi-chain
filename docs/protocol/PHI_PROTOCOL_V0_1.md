# Φ-Chain Protocol v0.1

**Status:** Implementation target for the local protocol milestone.

**Network:** `phi-local-v0.1`

**Scope:** Deterministic transaction encoding, Ed25519 accounts and wallets, address validation, account-state transitions, and genesis construction. This version is intentionally small. It does not define a production network, peer protocol, monetary issuance, or distributed consensus.

## Source of truth

The v0.1 protocol is defined by this document and the machine-readable fixtures in `tests/vectors/protocol_v0_1/`. Python modules are implementations of the specification, not the specification itself.

A change to a field, encoding rule, hash domain, address prefix, or genesis parameter requires a new protocol version and new vectors.

## Canonical JSON encoding

V0.1 uses canonical JSON for the first interoperable implementation milestone. Canonical JSON is:

- UTF-8 encoded;
- an object with string keys;
- keys sorted lexicographically by Unicode code point;
- no insignificant whitespace, using separators `,` and `:`;
- no ASCII escaping for non-ASCII characters;
- integers only for protocol numeric fields;
- no `NaN`, `Infinity`, negative zero, or floating-point values;
- encoded bytes represented as lowercase hexadecimal strings.

The canonical byte sequence is the UTF-8 encoding of the canonical JSON string. The object hash is SHA-256 over those bytes.

## Transaction schema

A v0.1 transaction has these fields:

```json
{
  "fee": 1,
  "from": "phi0...",
  "network_id": "phi-local-v0.1",
  "nonce": 0,
  "public_key": "<64 lowercase hex characters>",
  "signature": "<128 lowercase hex characters>",
  "to": "phi0...",
  "value": 10,
  "version": 1
}
```

The field names and types are fixed. `value`, `fee`, and `nonce` are unsigned integers. V0.1 validates the transaction shape and deterministic serialization. Signature verification is a subsequent implementation gate; a vector must not be called accepted merely because it serializes correctly.

The transaction signing preimage is the canonical serialization of the same object with the `signature` field removed, prefixed by the ASCII domain:

```text
phi-chain/transaction/v0.1\x00
```

The transaction ID is:

```text
SHA256("phi-chain/transaction-id/v0.1\x00" || canonical_transaction_bytes)
```

The zero-signature transaction in the fixture is a serialization fixture. It is
not an accepted signed transaction. Admission requires a valid Ed25519
signature over the signing preimage and requires that the public key derive the
`from` address.

## Addresses

V0.1 uses an Ed25519 public key as the source of identity. The account payload is:

```text
SHA256("phi-chain/address/v0.1\x00" || public_key)
```

The full 32-byte payload is encoded with Bech32m. The human-readable prefix is:

- `phi0` for the local v0.1 network;
- `tphi0` for a future v0.1 test network.

A validator must reject invalid checksums, mixed case, invalid characters, wrong prefixes, wrong payload length, and non-canonical encodings.

Account state is an in-memory mapping from address to an unsigned 64-bit
balance and unsigned 64-bit nonce. A transaction must pay a fee of at least one
atomic unit. Admission rejects wrong-network transactions, invalid signatures,
nonce reuse, insufficient balances, negative values, and uint64 overflow.

Applying a transaction debits `value + fee`, credits `value` to the recipient,
and increments the sender nonce. State changes are atomic: a rejected
transaction changes no account.

## Genesis object

The v0.1 genesis object is:

```json
{
  "chain_id": "phi-local-v0.1",
  "genesis_timestamp": 0,
  "height": 0,
  "network_id": "phi-local-v0.1",
  "previous_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "transactions": [],
  "version": 1
}
```

The genesis timestamp is the fixed integer `0`. It is not derived from Fibonacci values, wall-clock time, or a deployment machine.

The genesis hash is SHA-256 over the canonical JSON bytes of this object. Every implementation must produce the same bytes and hash.

## Fibonacci role

Fibonacci and Golden Ratio values have no role in v0.1 consensus, serialization, signatures, address derivation, difficulty, timing, fees, supply, or genesis hashing.

They may appear in research documentation or non-consensus presentation metadata. Such metadata is not part of a signed or hashed protocol object. A future protocol version may define a formal use only with a written security and interoperability analysis.

## CI acceptance gates

A v0.1 implementation is ready for the next milestone only when CI passes:

1. canonical transaction serialization vectors;
2. transaction signing-preimage and transaction-ID vectors;
3. valid and invalid address vectors;
4. canonical genesis bytes and genesis-hash vectors;
5. Ed25519 signing and verification, including tamper rejection;
6. account nonce, balance, network, and uint64 overflow rules;
7. rejection of floats, non-canonical hex, wrong prefixes, malformed checksums, and extra required fields;
8. deterministic output across repeated runs;
9. documentation validation and the supported MVP tests.

The fixtures are compatibility contracts. They must not be regenerated automatically during CI. A vector change requires a protocol-version review.
