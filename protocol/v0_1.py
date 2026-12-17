"""Small, deterministic Protocol v0.1 implementation.

This module intentionally implements only the account, wallet, address, and
serialization milestone. It is not a network node or a consensus engine.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

NETWORK_ID = "phi-local-v0.1"
VERSION = 1
MAX_UINT64 = (1 << 64) - 1
CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
CHARSET_REV = {character: index for index, character in enumerate(CHARSET)}
BECH32M_CONST = 0x2BC830A3


class ProtocolError(ValueError):
    """Raised when a v0.1 object violates a protocol rule."""


def _reject_non_integer(value: Any, path: str = "value") -> None:
    if isinstance(value, float):
        raise ProtocolError(f"floating-point value is not allowed at {path}")
    if isinstance(value, dict):
        for key, item in value.items():
            _reject_non_integer(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_non_integer(item, f"{path}[{index}]")


def canonical_json(value: Any) -> bytes:
    """Encode an object using the v0.1 canonical JSON rules."""
    _reject_non_integer(value)
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise ProtocolError(f"object is not canonically serializable: {error}") from error


def _polymod(values: list[int]) -> int:
    generators = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    checksum = 1
    for value in values:
        top = checksum >> 25
        checksum = ((checksum & 0x1FFFFFF) << 5) ^ value
        for bit, generator in enumerate(generators):
            if (top >> bit) & 1:
                checksum ^= generator
    return checksum


def _expand_hrp(hrp: str) -> list[int]:
    return [ord(character) >> 5 for character in hrp] + [0] + [ord(character) & 31 for character in hrp]


def _convert_bits(values: list[int] | bytes, from_bits: int, to_bits: int) -> bytes:
    accumulator = 0
    bits = 0
    output: list[int] = []
    max_value = (1 << to_bits) - 1
    for value in values:
        if value < 0 or value >> from_bits:
            raise ProtocolError("invalid Bech32 bit group")
        accumulator = (accumulator << from_bits) | value
        bits += from_bits
        while bits >= to_bits:
            bits -= to_bits
            output.append((accumulator >> bits) & max_value)
    if bits >= from_bits or ((accumulator << (to_bits - bits)) & max_value):
        raise ProtocolError("non-zero Bech32 padding")
    return bytes(output)


def _encode_bech32m(hrp: str, payload: bytes) -> str:
    data = []
    accumulator = 0
    bits = 0
    for value in payload:
        accumulator = (accumulator << 8) | value
        bits += 8
        while bits >= 5:
            bits -= 5
            data.append((accumulator >> bits) & 31)
    if bits:
        data.append((accumulator << (5 - bits)) & 31)
    values = _expand_hrp(hrp) + data + [0] * 6
    checksum_value = _polymod(values) ^ BECH32M_CONST
    checksum = [(checksum_value >> (5 * (5 - index))) & 31 for index in range(6)]
    return hrp + "1" + "".join(CHARSET[value] for value in data + checksum)


def _decode_bech32m(address: str) -> tuple[str, bytes]:
    if not address or (address.lower() != address and address.upper() != address):
        raise ProtocolError("address must not use mixed case")
    normalized = address.lower()
    separator = normalized.rfind("1")
    if separator < 1 or separator + 7 > len(normalized):
        raise ProtocolError("invalid address separator")
    hrp = normalized[:separator]
    try:
        data = [CHARSET_REV[character] for character in normalized[separator + 1 :]]
    except KeyError as error:
        raise ProtocolError("address contains an invalid character") from error
    if _polymod(_expand_hrp(hrp) + data) != BECH32M_CONST:
        raise ProtocolError("invalid Bech32m checksum")
    return hrp, _convert_bits(data[:-6], 5, 8)


def address_from_public_key(public_key: bytes) -> str:
    """Derive the canonical v0.1 local-network address from an Ed25519 key."""
    if len(public_key) != 32:
        raise ProtocolError("Ed25519 public keys must be 32 bytes")
    account_id = hashlib.sha256(b"phi-chain/address/v0.1\x00" + public_key).digest()
    return _encode_bech32m("phi0", account_id)


def validate_address(address: str) -> bytes:
    """Validate a v0.1 address and return its 32-byte account identifier."""
    hrp, payload = _decode_bech32m(address)
    if hrp != "phi0":
        raise ProtocolError("address uses the wrong v0.1 network prefix")
    if len(payload) != 32:
        raise ProtocolError("v0.1 account identifiers must be 32 bytes")
    return payload


def _transaction_without_signature(transaction: dict[str, Any]) -> dict[str, Any]:
    unsigned = dict(transaction)
    unsigned.pop("signature", None)
    return unsigned


def transaction_signing_preimage(transaction: dict[str, Any]) -> bytes:
    return b"phi-chain/transaction/v0.1\x00" + canonical_json(_transaction_without_signature(transaction))


def transaction_id(transaction: dict[str, Any]) -> str:
    return hashlib.sha256(b"phi-chain/transaction-id/v0.1\x00" + canonical_json(transaction)).hexdigest()


def _validate_hex(value: Any, length: int, field: str) -> bytes:
    if not isinstance(value, str) or len(value) != length * 2 or value.lower() != value:
        raise ProtocolError(f"{field} must be {length} lowercase bytes encoded as hex")
    try:
        return bytes.fromhex(value)
    except ValueError as error:
        raise ProtocolError(f"{field} is not valid hexadecimal") from error


def validate_transaction_shape(transaction: dict[str, Any]) -> None:
    required = {"fee", "from", "network_id", "nonce", "public_key", "signature", "to", "value", "version"}
    if not isinstance(transaction, dict) or set(transaction) != required:
        raise ProtocolError("transaction fields do not match the v0.1 schema")
    if transaction["version"] != VERSION or transaction["network_id"] != NETWORK_ID:
        raise ProtocolError("transaction uses the wrong v0.1 version or network")
    for field in ("fee", "nonce", "value"):
        value = transaction[field]
        if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= MAX_UINT64:
            raise ProtocolError(f"{field} must be an unsigned integer in the uint64 range")
    if not isinstance(transaction["from"], str) or not isinstance(transaction["to"], str):
        raise ProtocolError("transaction addresses must be strings")
    _validate_hex(transaction["public_key"], 32, "public_key")
    _validate_hex(transaction["signature"], 64, "signature")
    validate_address(transaction["from"])
    validate_address(transaction["to"])


def verify_transaction_signature(transaction: dict[str, Any]) -> bool:
    validate_transaction_shape(transaction)
    public_key = _validate_hex(transaction["public_key"], 32, "public_key")
    signature = _validate_hex(transaction["signature"], 64, "signature")
    if address_from_public_key(public_key) != transaction["from"]:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(public_key).verify(signature, transaction_signing_preimage(transaction))
    except InvalidSignature:
        return False
    return True


@dataclass(frozen=True)
class Account:
    balance: int = 0
    nonce: int = 0


class AccountLedger:
    """Small in-memory account state transition engine for Protocol v0.1."""

    def __init__(self, initial_balances: dict[str, int] | None = None):
        self._accounts: dict[str, Account] = {}
        for address, balance in (initial_balances or {}).items():
            validate_address(address)
            if not isinstance(balance, int) or isinstance(balance, bool) or balance < 0:
                raise ProtocolError("initial balances must be unsigned integers")
            self._accounts[address] = Account(balance=balance)

    def account(self, address: str) -> Account:
        validate_address(address)
        return self._accounts.get(address, Account())

    def apply(self, transaction: dict[str, Any]) -> str:
        """Verify and apply one transaction atomically, returning its ID."""
        validate_transaction_shape(transaction)
        if transaction["fee"] < 1:
            raise ProtocolError("fee must be at least one atomic unit")
        if not verify_transaction_signature(transaction):
            raise ProtocolError("invalid transaction signature or sender address")

        sender = self.account(transaction["from"])
        recipient = self.account(transaction["to"])
        if transaction["nonce"] != sender.nonce:
            raise ProtocolError("transaction nonce does not match account nonce")
        debit = transaction["value"] + transaction["fee"]
        if sender.balance < debit:
            raise ProtocolError("insufficient account balance")
        if recipient.balance > MAX_UINT64 - transaction["value"]:
            raise ProtocolError("recipient balance would overflow")

        if transaction["from"] == transaction["to"]:
            self._accounts[transaction["from"]] = Account(sender.balance - transaction["fee"], sender.nonce + 1)
        else:
            self._accounts[transaction["from"]] = Account(sender.balance - debit, sender.nonce + 1)
            self._accounts[transaction["to"]] = Account(recipient.balance + transaction["value"], recipient.nonce)
        return transaction_id(transaction)


class Wallet:
    """Ed25519 wallet that signs v0.1 transactions without exporting its key."""

    def __init__(self, private_key: Ed25519PrivateKey):
        self._private_key = private_key

    @classmethod
    def generate(cls) -> Wallet:
        return cls(Ed25519PrivateKey.generate())

    @classmethod
    def from_seed(cls, seed: bytes) -> Wallet:
        if len(seed) != 32:
            raise ProtocolError("Ed25519 seeds must be 32 bytes")
        return cls(Ed25519PrivateKey.from_private_bytes(seed))

    @property
    def public_key_hex(self) -> str:
        public_key = self._private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        return public_key.hex()

    @property
    def address(self) -> str:
        return address_from_public_key(bytes.fromhex(self.public_key_hex))

    def sign_transaction(self, recipient: str, value: int, fee: int, nonce: int) -> dict[str, Any]:
        validate_address(recipient)
        transaction = {
            "fee": fee,
            "from": self.address,
            "network_id": NETWORK_ID,
            "nonce": nonce,
            "public_key": self.public_key_hex,
            "signature": "00" * 64,
            "to": recipient,
            "value": value,
            "version": VERSION,
        }
        transaction["signature"] = self._private_key.sign(transaction_signing_preimage(transaction)).hex()
        return transaction
