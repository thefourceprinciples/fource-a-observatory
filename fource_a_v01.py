import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Tuple


def sha256_provenance_tag(payload: dict) -> str:
  """Generates a canonical 64-character SHA-256 provenance tag for any state or ledger record."""
  canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
  digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
  return f"sha256:{digest}"


# ==============================================================================
# 1. CORE FOURCE-A v0.1 KERNEL (Compose -> Constrain -> Stabilize)
# ==============================================================================


@dataclass
class FourceState:
  """State in X = R x Z_n with explicit parenthesized execution lineage."""

  v: float
  r: int
  modulus: int = 6
  tree: str = ""
  history: List[str] = field(default_factory=list)

  def __post_init__(self):
    self.r = self.r % self.modulus
    if not self.tree:
      self.tree = f"({self.v:.2f}, {self.r} mod {self.modulus})"


class ConstraintRegime:
  """Defines feasible subset F(K), projection Pi_K, and basin stabilization R."""

  def __init__(
      self,
      v_bounds: Tuple[float, float] = (0.0, 10.0),
      allowed_residues: Tuple[int, ...] = (0, 2, 4),
      modulus: int = 6,
      v_target: float = 5.0,
      damping_alpha: float = 0.5,
      decay_rate: float = 0.1,
  ):
    self.v_min, self.v_max = v_bounds
    self.allowed_residues = set(allowed_residues)
    self.modulus = modulus
    self.v_target = v_target
    self.alpha = damping_alpha
    self.decay_rate = decay_rate

  def is_feasible(self, state: FourceState) -> bool:
    return (self.v_min <= state.v <= self.v_max) and (
        state.r in self.allowed_residues
    )

  def coherence(self, state: FourceState) -> float:
    if not self.is_feasible(state):
      return 0.0
    return math.exp(-self.decay_rate * abs(state.v - self.v_target))

  def distortion(self, state: FourceState, eps: float = 0.01) -> float:
    return -math.log(self.coherence(state) + eps)

  def align_coherence(self, x: FourceState, y: FourceState) -> float:
    if not (self.is_feasible(x) and self.is_feasible(y)):
      return 0.0
    dv = abs(x.v - y.v)
    dr = min(abs(x.r - y.r), self.modulus - abs(x.r - y.r))
    return math.exp(-self.decay_rate * (dv + dr))

  def is_compatible(
      self, x: FourceState, y: FourceState, tau: float = 0.70
  ) -> bool:
    return self.align_coherence(x, y) >= tau

  def couple(self, x: FourceState, y: FourceState) -> FourceState:
    v_raw = x.v + y.v
    r_raw = (x.r + y.r) % self.modulus
    tree_str = f"({x.tree} * {y.tree})"
    return FourceState(
        v=v_raw,
        r=r_raw,
        modulus=self.modulus,
        tree=tree_str,
        history=x.history + y.history + [f"Couple -> ({v_raw:.2f}, {r_raw})"],
    )

  def project(self, raw: FourceState) -> FourceState:
    v_proj = max(self.v_min, min(self.v_max, raw.v))
    r_proj = min(
        self.allowed_residues,
        key=lambda cand: min(
            abs(cand - raw.r), self.modulus - abs(cand - raw.r)
        ),
    )
    return FourceState(
        v=v_proj,
        r=r_proj,
        modulus=self.modulus,
        tree=raw.tree,
        history=raw.history + [f"Constrain(Pi_K) -> ({v_proj:.2f}, {r_proj})"],
    )

  def stabilize(self, proj: FourceState) -> FourceState:
    v_stable = proj.v - self.alpha * (proj.v - self.v_target)
    return FourceState(
        v=v_stable,
        r=proj.r,
        modulus=self.modulus,
        tree=proj.tree,
        history=proj.history
        + [f"Stabilize(R) -> ({v_stable:.2f}, {proj.r})"],
    )

  def star(self, x: FourceState, y: FourceState) -> FourceState:
    return self.stabilize(self.project(self.couple(x, y)))

  def ledger_record(self, state: FourceState) -> dict:
    payload = {
        "spec": "fource-a-v0.1",
        "tree": state.tree,
        "v": round(state.v, 6),
        "r": state.r,
        "modulus": state.modulus,
        "coherence_C": round(self.coherence(state), 6),
        "distortion_E": round(self.distortion(state), 6),
    }
    payload["provenance_tag"] = sha256_provenance_tag(payload)
    return payload


# ==============================================================================
# 2. LOCAL-GLOBAL COHERENCE CARD (LGC v0.1)
# ==============================================================================


@dataclass
class LocalGlobalCoherenceCard:
  card_id: str
  object_name: str
  scores: Dict[str, float]

  def global_product(self) -> float:
    prod = 1.0
    for val in self.scores.values():
      prod *= val
    return prod

  def distortion_energy(self, eps: float = 0.01) -> float:
    return -math.log(self.global_product() + eps)

  def export_stamped_card(self) -> dict:
    payload = {
        "spec": "fource-a-v0.1",
        "card_id": self.card_id,
        "object_name": self.object_name,
        "scores": self.scores,
        "global_product_C_F": round(self.global_product(), 6),
        "distortion_E_F": round(self.distortion_energy(), 6),
    }
    payload["provenance_tag"] = sha256_provenance_tag(payload)
    return payload


# ==============================================================================
# 3. APOPHATIC SENSOR AUDIT & RESIDUAL SUBTRACTION (DSP Layer)
# ==============================================================================


def run_apophatic_sensor_audit(
    n_samples: int = 120, inject_orthogonal_signal: bool = False, seed: int = 42
) -> dict:
  rng = random.Random(seed)
  vib_floor = 0.15
  breath_floor = 0.15

  valid_residuals = []
  rejected_artifacts = 0

  for t in range(n_samples):
    vib = abs(rng.gauss(0.05, 0.04))
    breath = abs(rng.gauss(0.06, 0.04))
    if t % 45 == 22:
      vib += 0.25

    if vib > vib_floor or breath > breath_floor:
      rejected_artifacts += 1
      continue

    true_coupling = (
        0.08 * math.sin(2 * math.pi * t / 20.0)
        if inject_orthogonal_signal
        else 0.0
    )
    observed = (
        (1.8 * vib) + (1.4 * breath) + rng.gauss(0.0, 0.015) + true_coupling
    )
    residual = observed - (1.8 * vib + 1.4 * breath)
    valid_residuals.append(abs(residual))

  mean_residual = sum(valid_residuals) / max(1, len(valid_residuals))
  tau_floor = 0.035
  coherence_score = (
      min(1.0, mean_residual / 0.10) if mean_residual > tau_floor else 0.0
  )

  result = {
      "spec": "fource-a-v0.1",
      "valid_samples": len(valid_residuals),
      "rejected_artifacts": rejected_artifacts,
      "mean_apophatic_residual": round(mean_residual, 5),
      "tau_threshold": tau_floor,
      "residual_coherence_C": round(coherence_score, 4),
      "verdict": (
          "Tier 5 Candidate Residual"
          if mean_residual > tau_floor
          else "Cleared (Ordinary Noise)"
      ),
  }
  result["provenance_tag"] = sha256_provenance_tag(result)
  return result


# ==============================================================================
# 4. HISTORICAL DIVINATION AS FOURCE-A STATE MACHINES
# ==============================================================================


def simulate_urim_thummim(is_covenant_aligned: bool, seed: int = 7) -> dict:
  if not is_covenant_aligned:
    out = {
        "oracle": "Urim & Thummim",
        "outcome": "SILENCE (No Answer)",
        "coherence": 0.0,
        "note": "Boundary Constraint K violated (cf. 1 Sam 28:6)",
    }
    out["provenance_tag"] = sha256_provenance_tag(out)
    return out
  rng = random.Random(seed)
  draw = rng.choice([0, 1])
  out = {
      "oracle": "Urim & Thummim",
      "binary_Z2": draw,
      "outcome": (
          "THUMMIM (1 / Blameless / Yes)" if draw == 1 else "URIM (0 / Cursed / No)"
      ),
      "coherence": 1.0,
  }
  out["provenance_tag"] = sha256_provenance_tag(out)
  return out


def simulate_iching_hexagram(seed: int = 108) -> dict:
  rng = random.Random(seed)
  lines = [sum(rng.choice([2, 3]) for _ in range(3)) for _ in range(6)]
  primary_bits = [1 if l in (7, 9) else 0 for l in lines]
  relating_bits = [
      (1 - b) if l in (6, 9) else b for l, b in zip(lines, primary_bits)
  ]
  out = {
      "oracle": "I Ching (Z_2)^6",
      "raw_line_sums": lines,
      "primary_binary": "".join(map(str, primary_bits)),
      "primary_index_0_63": sum(
          bit * (2**i) for i, bit in enumerate(primary_bits)
      ),
      "relating_binary": "".join(map(str, relating_bits)),
      "relating_index_0_63": sum(
          bit * (2**i) for i, bit in enumerate(relating_bits)
      ),
      "moving_lines": sum(1 for l in lines if l in (6, 9)),
  }
  out["provenance_tag"] = sha256_provenance_tag(out)
  return out


if __name__ == "__main__":
  K = ConstraintRegime()
  a, b, c = FourceState(8.0, 0), FourceState(6.0, 2), FourceState(-4.0, 4)
  left = K.star(K.star(a, b), c)
  right = K.star(a, K.star(b, c))
  print("Left-Grouped Record:", json.dumps(K.ledger_record(left), indent=2))
  print("Right-Grouped Record:", json.dumps(K.ledger_record(right), indent=2))
