"""Start Trixie: python -m trixie.main"""
import os
import secrets

from dotenv import load_dotenv
from nicegui import app, ui

from trixie.data.db import init_db
from trixie.data.seed import ensure_demo_user

load_dotenv()


def main() -> None:
    init_db()
    ensure_demo_user()
    from trixie.ui import pages  # noqa: F401  (registers the screens)

    pages.UPLOADS.mkdir(exist_ok=True)
    app.add_media_files("/uploads", pages.UPLOADS)  # your clothing photos, served only by this app on your PC

    secret = os.getenv("STORAGE_SECRET", "")
    if not secret or secret == "change-me":
        secret = secrets.token_hex(32)  # fine for local use; set your own in .env to stay signed in across restarts
    try:
        ui.run(title="Trixie", port=int(os.getenv("PORT", "8080")), storage_secret=secret,
               reload=False, show=False, favicon="🔮")
    except KeyboardInterrupt:  # Ctrl + C: stop quietly instead of printing a long traceback
        print("\nTrixie stopped.")


if __name__ in {"__main__", "__mp_main__"}:
    main()
