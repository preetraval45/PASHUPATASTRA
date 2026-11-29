# Model card — Kushmanda v2 (`sati-kushmanda-v2`)

Format follows Mitchell et al. (2019). The generated table
[kushmanda.md](../kushmanda.md) is the source of truth. The numbers below are
a snapshot of the Kaggle GPU run of 26 October 2026, at commit `74cc4ee`.

## Model details

- **What it does:** answers a security question **from the passages it is
  given**, cites the passage it used (`[2]`), and says "The context does not
  answer this" when none holds the answer. Model 4 of the nine
  ([adr/Navadurga](../../../adr/Navadurga.md)), Sati's own language model.
- **Type:** a decoder-only transformer written from scratch in PyTorch,
  trained from random initialisation, with 16.9M parameters:
  - architecture: 6 layers, width 384, 6 heads, context 640, dropout 0.1;
    RMSNorm, rotary positions, SwiGLU, fused causal attention and tied
    embeddings;
  - tokenizer: its own byte-level BPE with 16,384 tokens.
- **Training:**
  - **pretraining:** 4,000 steps over 32.2M tokens (about 5.1 passes) with
    AdamW, warmup plus cosine decay and gradient clipping;
  - **instruction tuning:** 3,000 steps of grounded tuning, with loss on the
    answer only.

  The best checkpoint is chosen on held-out loss.
- **Built by:** an AI assistant (Claude), under the owner's direction.
- **Weights:** 68 MB, stored as a **private** Kaggle Model
  (`preetraval4518071604/sati-kushmanda`, PyTorch instance `v2`: weights,
  tokenizer and results), not in git. Every source permits release
  ([datasheets.md](../../datasheets.md)), so they are Apache-2.0 eligible.
  Making them public is the owner's decision.
- **Serving without PyTorch:** `sati.lm.infer` runs the same forward pass in
  numpy with a key/value cache, from int8 weights (about 17 MB). CI checks it
  against PyTorch: logits and greedy output are identical unquantised, and
  quantised logits correlate above 0.99.

## Intended use

- **For:** composing an answer from evidence Sati has already retrieved
  (Brahmacharini's passages), with a citation a verifier can check (rule 1).
- **Out of scope:**
  - answering from memory;
  - returning an exact identifier unchecked. On ID questions, simple word
    overlap beats it (see below), so an ID it produces must be checked
    against the cited passage before it is shown;
  - anything outside the security knowledge it was trained on.

## Data

| Source | Documents |
|---|---:|
| NVD CVE descriptions (new in v2) | 375,380 |
| ATT&CK procedure examples | 14,431 |
| ATT&CK techniques | 3,652 |
| CISA KEV | 1,696 |
| CAPEC | 1,207 |
| CWE | 872 |
| This repository's docs | 378 |

After cleaning and MinHash deduplication: 397,616 documents, of which 19,973
are held out by document. Instruction pairs number 22,582 for training and
1,462 for testing, held out **by entity**: every test question is about a
technique, CVE or CWE that never appears in tuning.

## Metrics

**Language modelling (held-out documents):** loss 2.1126, perplexity 8.27,
0.7544 bits per byte. Held-out loss was still falling at the last step. The
corpus and held-out set differ from v1's, so the two perplexities are not
comparable.

**Answering from given passages (1,200 held-out questions).** These are the
numbers of the retrain on 2 November 2026 (Kaggle run 41469038163), on a corpus
that grew with the NVD feed. The earlier run's numbers are in git history; the
retrain lowered declining on unanswerable questions and identifier lookup, and is
what this card describes.

| Question | Measure | Kushmanda v2 | Word-overlap baseline | Chance |
|---|---|---:|---:|---:|
| Define a technique, CWE or CVE | ROUGE-L | **0.740** | 0.714 | 0.319 |
| What to do about a CVE | ROUGE-L | **0.933** | 0.361 | 0.222 |
| Mitigations for a technique | ROUGE-L | **0.937** | 0.613 | 0.264 |
| No passage holds the answer | declined | **0.194** | 0.000 | 0.000 |
| Technique ID by name | exact match | 0.434 | **0.962** | 0.396 |
| Behaviour → technique (3 candidates) | exact match | 0.463 | **0.690** | 0.305 |

## What the numbers say

- **v2 does the job v1 could not.** v1 scored 0.000 on the same kind of
  held-out entities, because it was asked to recall facts with no context.
  Answering from passages is a task a 17M-parameter model can learn.
- **It writes answers well and copies identifiers badly.** On free-text
  answers it beats the baseline on all three kinds, narrowly on definitions.
  On questions whose answer is one ID, it is worse than simple word overlap.
  A model this small does not reliably copy a 9-character string. So in Sati,
  an ID must be verified against the cited passage, or taken from retrieval
  directly.
- **It rarely declines.** It declines on 0.194 of unanswerable questions;
  most of the rest are fabricated answers, and citation checking must catch
  them. The earlier run declined far more often; the retrain lost that.
- **Constraining fixes the form, not the choice** ([kushmanda-constrained.md](../kushmanda-constrained.md)).
  Measured on the earlier v2 weights: when decoding may only write an
  identifier from the passages, every output is valid (1.000, against 0.993
  free), and lookup exact match rises from 0.528 to 0.604, still far below word
  overlap's 0.962. Behaviour → technique barely moves (0.423 to 0.432). The
  remaining errors are in choosing which identifier, so in serving the
  identifier comes from retrieval.
- **v3 is now ahead on almost everything** ([kushmanda-v3.md](../kushmanda-v3.md)).
  v3 has 34.1M parameters and a corpus that adds GitHub Security Advisories.
  It scores lookup exact match 0.717, behaviour → technique 0.567, definitions
  0.827, mitigations 0.946 and required actions 0.896, and declines on 0.417 of
  unanswerable questions. v2 stayed served because it declined more often; after
  its retrain it declines less often than v3, so that reason no longer holds.
  v2 leads only on required actions. Which model to serve is the owner's
  decision. The two were scored on held-out questions that differ slightly,
  because the corpus changed between runs.

## Known limitations

- The questions are templated from structured sources, so real users'
  phrasing will be harder.
- No safety tuning beyond grounding: harmful-request refusal stays in Sati's
  serving layer (`providers/sati.py`).
- Greedy decoding is used for evaluation; sampling is not evaluated.

## Ethical considerations

The data is public security text under permissive terms; no personal data is
included. Generation is defensive: definitions, required actions and
mitigations.
