# ADR 005 · Independent cutoff and two locked choices

**Accepted for 0.8.0.** Reuse the normalized capture verifier, detached replay,
pricing kernel and workspace access boundary. The cutoff comes from the
operator or a fixed clock rule. No option-derived event selects the first
choice. The first reply contains only price information and a case ID. Freeze
the arm and choice atomically before disclosing evidence. Require a second
commitment before returning later observations. Evaluate the original and
revised price on the same contract using the same coverage rule.

Do not reinterpret the older flip-selected scorecards. Personal decisions
use a separate versioned JSON envelope. Install new records without replacing
earlier commitments, keep the capture local, and bind evaluation to the
implementation and environment. On an interrupted reveal, recover the final
choice from its lock and finish scoring. Replay verifies the numerical record.
Local disk access is trusted and a hash is not a participant signature.
