"""Deterministic seed resolution and soft temperature-weighted sampling."""

import os
import random
from typing import Optional, Sequence, Tuple, TypeVar

T = TypeVar("T")


def clamp(val: float, lo: float, hi: float) -> float:
    """Clamp numeric value to [lo, hi]."""
    if lo > hi:
        lo, hi = hi, lo
    return max(lo, min(hi, float(val)))


def fnv1a_32(text: str, basis: int = 2166136261) -> int:
    """Compute a deterministic 32-bit FNV-1a hash (never zero)."""
    h = basis & 0xFFFFFFFF
    for byte in text.encode("utf-8", errors="replace"):
        h ^= byte
        h = (h * 16777619) & 0xFFFFFFFF
    return h or 1


def resolve_seed(seed_arg: Optional[str] = None) -> Tuple[int, str]:
    """Resolve CLI seed (None, hex, int, or string) into (seed_int, hex_label)."""
    if seed_arg is None or str(seed_arg).strip() == "":
        raw = int.from_bytes(os.urandom(4), "big") or 1
        return raw, f"0x{raw:08X}"

    raw_str = str(seed_arg).strip()
    if raw_str.lower().startswith("0x"):
        try:
            val = (int(raw_str, 16) & 0xFFFFFFFF) or 1
            return val, f"0x{val:08X}"
        except ValueError:
            pass

    if raw_str.lstrip("+-").isdigit():
        val = (int(raw_str, 10) & 0xFFFFFFFF) or 1
        return val, f"0x{val:08X}"

    val = fnv1a_32(raw_str)
    return val, f"0x{val:08X}"


def derive_rng(seed_int: int, salt: str = "") -> random.Random:
    """Create an isolated deterministic random.Random stream for a sub-channel."""
    derived = fnv1a_32(salt, seed_int or 1)
    return random.Random(derived)


def _scaled_weights(weights: Sequence[float], temperature: float) -> list:
    temp = max(float(temperature), 0.12)
    exponent = 1.0 / temp
    scaled = [pow(max(float(w), 1e-6), exponent) for w in weights]
    total = sum(scaled)
    if total <= 0.0:
        return [1.0 for _ in weights]
    return scaled


def soft_weighted_choice(
    rng: random.Random,
    items: Sequence[T],
    weights: Sequence[float],
    temperature: float = 1.0,
) -> T:
    """Sample one item using continuous temperature-scaled weights (no hard cutoffs)."""
    if not items:
        raise ValueError("Cannot draw from an empty sequence.")
    if len(items) != len(weights):
        raise ValueError("items and weights must have equal length.")
    scaled = _scaled_weights(weights, temperature)
    return rng.choices(list(items), weights=scaled, k=1)[0]


def soft_weighted_sample(
    rng: random.Random,
    items: Sequence[T],
    weights: Sequence[float],
    k: int,
    temperature: float = 1.0,
) -> list:
    """Sample up to k distinct items without replacement via temperature-scaled weights."""
    if k <= 0 or not items:
        return []
    if len(items) != len(weights):
        raise ValueError("items and weights must have equal length.")

    pool_items = list(items)
    pool_weights = _scaled_weights(weights, temperature)
    count = min(k, len(pool_items))
    chosen = []
    for _ in range(count):
        total = sum(pool_weights)
        if total <= 0.0:
            idx = rng.randrange(len(pool_items))
        else:
            pick = rng.random() * total
            acc = 0.0
            idx = len(pool_items) - 1
            for j, w in enumerate(pool_weights):
                acc += w
                if pick <= acc:
                    idx = j
                    break
        chosen.append(pool_items.pop(idx))
        pool_weights.pop(idx)
    return chosen
