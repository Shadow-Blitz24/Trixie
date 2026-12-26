# Trixie

Trixie is an AI personal stylist for men. Tell her where you're going and she picks an outfit from **your own wardrobe**, checking the weather and the occasion. Say "Hey Trixie" or tap the orb to talk to her.

> Status: **Version 1** (in progress). Version 2 will be built live, see [What's next](#whats-next).

## What V1 does

- **Sign in or try the demo:** your own account, or a demo wardrobe with 16 pieces
- **Today's look:** an outfit for the occasion you pick, from the clothes you own
- **Wardrobe:** see, search and add your clothes
- **Add a piece:** add an item with a photo, its colour, type and how dressy it is
- **Live weather:** set your city and outfits adapt to rain and heat (Open-Meteo, no key needed)
- **Ask Trixie:** type "dress me for my cousin's sangeet" and she picks the occasion for you
- **Photos:** each piece can have your own photo. Automatic photo tagging is built but switched off: on NVIDIA's free tier one photo model timed out and another was retired, so it's planned for V2
- **Outfit brain:** plain Python rules decide what goes together. The AI only understands requests and reads photos; it never picks the clothes. Without an API key, the app still works using keywords.

## How it works

```
You ──> App screens (NiceGUI) ──> Outfit brain (Python rules) ──> Your wardrobe (SQLite)
                     │
                     └──> Nemotron AI (optional): chat and reading clothing photos
```

## Tech stack

| Part | Tool | Why |
|---|---|---|
| App | NiceGUI | Python only, real web app, free |
| Outfit brain | Plain Python + Pydantic | Predictable and testable |
| Storage | SQLite | Built into Python, no server |
| AI | Nemotron 3 Nano Omni (NVIDIA API) | Free tier, reads text and images |
| Weather | Open-Meteo | Free, no API key |
| Tests | pytest | Checks the rules, storage and AI fallbacks |

## Run it

You need Python 3.10 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate        # on Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # on Mac/Linux: cp .env.example .env
python -m trixie.main
```

Then open http://localhost:8080 and press **Try the demo wardrobe**. The app works without an API key; add `NVIDIA_API_KEY` to `.env` to turn on chat.

Your account, wardrobe (`trixie.db`) and photos (`uploads/`) stay on your computer and are never uploaded to GitHub.

Run the tests with `pytest`.

## Project layout

```
trixie/
  brain/   outfit rules and scoring
  data/    wardrobe storage
  services/ Nemotron AI and weather, each with a fallback
  ui/      app screens
tests/     pytest tests
docs/      screenshots
```

## What's next

V2 ideas are listed in the GitHub Issues. Lessons from V1:

- NVIDIA's free tier answered text in about a second, but its photo routes timed out (Omni) or were retired (HTTP 410). `scripts/check_ai.py` tests each route separately, which is how this was found.
- Every AI feature has a fallback, so the app keeps working when the AI doesn't.

## Built with Claude

I designed the screens, the user flows and the outfit rules. I built the code with Claude Code: I decided what to build, Claude helped write and review it, and I tested every step.
