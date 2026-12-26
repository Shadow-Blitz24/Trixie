# Trixie V2: plan

V2 will be built live with Claude Code. Each item below is also a GitHub Issue.

## 1. Photo tagging that works
Upload a photo and Trixie fills in the type, colour and dressiness.
- The code is already in `trixie/services/ai.py` (`tag_photo`), switched off by default.
- V1 finding: on NVIDIA's free tier, Nemotron 3 Nano Omni's photo route timed out and `nemotron-nano-12b-v2-vl` returned HTTP 410 (retired). `python scripts/check_ai.py vision` tests a model.
- Options: another NVIDIA vision model, or OpenRouter as a fallback provider.
- Done when: a real clothing photo is tagged in under 15 seconds, and a failure falls back to manual entry.

## 2. Looks tab: planned, saved and worn
The heart in the bar currently says "Coming in the next version".
- Saved: heart a look on Home to keep it.
- Worn: "Wear this" already records worn pieces; show them as a history.
- Planned: pick a look for a date (a wedding on Saturday).
- Done when: all three tabs work, with empty states.

## 3. "Should I buy this?"
Before buying a piece, check how many new outfits it creates with what you already own and whether you have something similar.
- Reuse the outfit brain: count valid outfits with and without the new piece.
- Done when: the check gives a clear verdict with reasons, and no prices are shown (as in the design).
