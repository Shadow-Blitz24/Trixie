"""The app's screens: sign-in, Home, Wardrobe, Add, Looks, Ask Trixie and Profile."""
from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

from urllib.parse import quote

from nicegui import app, run, ui

from trixie.brain.colors import COLOR_NAMES
from trixie.brain.engine import missing_for, named_pieces, not_found, partial_look, recommend
from trixie.brain.models import Category, Request, Weather
from trixie.brain.rules import OCCASIONS
from trixie.data import db
from trixie.data.seed import ensure_demo_user
from trixie.services import ai, weather

from .glyphs import drawing
from .theme import app_page, html, icon, orb, setup_page, toast

UPLOADS = Path(__file__).resolve().parents[2] / "uploads"

KINDS = ai.KINDS
ETHNIC_KINDS = {"kurta", "churidar", "pyjama", "juttis", "mojaris", "nehru jacket"}
CATEGORY_LABELS = {"top": "Tops", "bottom": "Bottoms", "shoes": "Shoes", "layer": "Layers", "accessory": "Accessories"}
FORMALITY_LABELS = {1: "Gym / lounge", 2: "Casual", 3: "Smart casual", 4: "Formal", 5: "Festive / wedding"}


# ---------- signed-in user ----------

def current_user() -> dict | None:
    uid = app.storage.user.get("uid")
    return db.get_user(uid) if uid else None


def signed_in_or_redirect() -> dict | None:
    user = current_user()
    if user is None:
        ui.navigate.to("/signin")
    return user


def first_name(user: dict) -> str:
    return (user.get("name") or "there").split()[0]


def greeting() -> str:
    h = datetime.now().hour
    return "Morning" if 5 <= h < 12 else "Afternoon" if h < 17 else "Evening"


# ---------- small pieces ----------

def item_tile(item, size: int = 84, height: int = 112) -> None:
    """The user's photo if there is one, else a drawing in the item's colour."""
    if item.photo and (UPLOADS / item.photo).exists():
        html(f'<div class="tile" style="height:{height}px;overflow:hidden"><img src="/uploads/{item.photo}" alt="" '
             f'style="width:100%;height:100%;object-fit:cover"></div>').classes("tile-wrap")
    else:
        html(f'<div class="tile" style="height:{height}px">{drawing(item.kind, item.category.value, item.color, size)}</div>').classes("tile-wrap")


def look_card(look, on_wear, on_next, index: int, total: int) -> None:
    clothes = [i for i in look.items if i.category != Category.ACCESSORY]
    extras = [i for i in look.items if i.category == Category.ACCESSORY]
    with ui.element("section").classes("glass").style("width:100%;box-sizing:border-box;padding:16px;display:flex;flex-direction:column;gap:14px"):
        with ui.row().classes("items-center justify-between w-full no-wrap"):
            ui.label("Today's look").classes("display").style("font-size:22px;font-weight:600")
            ui.label(f"{index + 1} of {total}").classes("muted").style("font-size:13px")
        with ui.element("div").style(f"display:grid;grid-template-columns:repeat({min(len(clothes), 4)},1fr);gap:8px"):
            for it in clothes:
                with ui.column().style("gap:4px;min-width:0;width:100%"):
                    item_tile(it, 64, 96)
                    ui.label(it.name).style("font-size:12px;font-weight:500;line-height:1.25")
        if extras:
            ui.label("With " + ", ".join(i.name.lower() for i in extras)).classes("muted").style("font-size:13px")
        if look.reasons:
            with ui.row().style("gap:6px"):
                for r in look.reasons[:3]:
                    ui.label(r).classes("tx-tag")
        with ui.row().classes("w-full no-wrap").style("gap:10px"):
            nxt = ui.button("Another look" if total > 1 else "Only look for now", on_click=on_next).props(
                "flat no-caps unelevated color=dark").classes("tx-btn tx-ghost").style("flex:1")
            if total == 1:
                nxt.disable()
                nxt.classes("disabled").tooltip("Add more clothes for this occasion to get more looks")
            ui.button("Wear this", on_click=on_wear).props("flat no-caps unelevated color=white").classes("tx-btn tx-primary").style("flex:1.4")


def empty_state(title: str, text: str, cta: str, href: str) -> None:
    with ui.column().classes("items-center w-full").style("text-align:center;gap:12px;padding:40px 8px"):
        orb(72)
        ui.label(title).classes("display").style("font-size:26px;font-weight:600;line-height:1.2")
        ui.label(text).classes("muted").style("font-size:15px;max-width:32ch;line-height:1.5")
        ui.link(cta, href).classes("tx-btn tx-primary").style("margin-top:6px")


# ---------- sign-in ----------

@ui.page("/signin")
def signin_page() -> None:
    if current_user():
        ui.navigate.to("/")
        return
    setup_page("Sign in · Trixie")
    mode = {"value": "signin"}

    with ui.element("main").classes("tx-page").style("min-height:100vh;justify-content:center;padding-bottom:28px;max-width:420px"):
        with ui.column().classes("items-center w-full").style("gap:10px;text-align:center"):
            orb(88)
            ui.label("Trixie").classes("display").style("font-size:40px;font-weight:600;line-height:1.1")
            ui.label("Your personal stylist").classes("muted").style("font-size:16px")

        with ui.element("section").classes("glass w-full").style("padding:20px;display:flex;flex-direction:column;gap:12px"):
            name = ui.input("Your name").props("outlined").classes("tx-field w-full")
            email = ui.input("Email").props('outlined type=email autocomplete=email').classes("tx-field w-full")
            password = ui.input("Password", password=True, password_toggle_button=True).props("outlined").classes("tx-field w-full")
            error = ui.label("").style("color:#B91C1C;font-size:13px;font-weight:500;min-height:0")
            submit = ui.button("Sign in").props("flat no-caps unelevated color=white").classes("tx-btn tx-primary w-full")
            switch = ui.button("New here? Create an account").props("flat no-caps color=primary").classes("tx-link").style("font-weight:600")

        with ui.row().classes("items-center w-full no-wrap").style("gap:12px"):
            ui.element("div").style("flex:1;height:1px;background:var(--line)")
            ui.label("or").classes("muted").style("font-size:13px")
            ui.element("div").style("flex:1;height:1px;background:var(--line)")
        demo = ui.button("Try the demo wardrobe").props("flat no-caps unelevated color=dark").classes("tx-btn tx-ghost w-full")

    def render_mode() -> None:
        new = mode["value"] == "signup"
        name.set_visibility(new)
        submit.set_text("Create account" if new else "Sign in")
        switch.set_text("Already have an account? Sign in" if new else "New here? Create an account")
        password.props(f'autocomplete={"new-password" if new else "current-password"}')
        error.set_text("")

    def flip() -> None:
        mode["value"] = "signin" if mode["value"] == "signup" else "signup"
        render_mode()

    def go(uid: int) -> None:
        app.storage.user["uid"] = uid
        ui.navigate.to("/")

    def do_submit() -> None:
        e, p = (email.value or "").strip(), password.value or ""
        if "@" not in e or "." not in e.split("@")[-1]:
            error.set_text("Enter a valid email")
            return
        if mode["value"] == "signup":
            if not (name.value or "").strip():
                error.set_text("Tell Trixie your name")
                return
            try:
                go(db.create_user(e, name.value, p))
            except ValueError as ex:
                error.set_text(str(ex))
        else:
            user = db.check_login(e, p)
            if user:
                go(user["id"])
            else:
                error.set_text("Email or password is wrong")

    submit.on_click(do_submit)
    password.on("keydown.enter", do_submit)
    switch.on_click(flip)
    demo.on_click(lambda: go(ensure_demo_user()))
    render_mode()


# ---------- home ----------

@ui.page("/")
def home_page(occasion: str = "casual", note: str = "", include: str = "", exclude: str = "", q: str = "", miss: str = "") -> None:
    user = signed_in_or_redirect()
    if not user:
        return
    state = {"occasion": occasion if occasion in OCCASIONS else "casual", "index": 0,
             "weather": Weather(temp_c=26, raining=False),
             "include": [int(x) for x in include.split(",") if x.strip().isdigit()][:4],
             "exclude": [int(x) for x in exclude.split(",") if x.strip().isdigit()][:10],
             "query": " ".join(q.split())[:160],
             "miss": [m.strip() for m in miss.split("|") if m.strip()][:4]}
    city = (user.get("city") or "").split(",")[0]

    with app_page("", user["name"], "Trixie"):
        ui.label(f"{greeting()}, {first_name(user)}").classes("display").style("font-size:32px;font-weight:600;line-height:1.15")
        with ui.row().classes("items-center").style("gap:6px;margin-top:-12px"):
            weather_lbl = ui.label("Checking the weather…" if user.get("lat") is not None else "").classes("muted")
            if user.get("lat") is None:
                ui.link("Add your city for live weather", "/profile").style("color:var(--acText);font-weight:600;text-decoration:none")
        if note:
            with ui.row().classes("items-start no-wrap").style("gap:10px"):
                orb(26)
                ui.label(note[:200]).style("font-size:16px;line-height:1.45")

        ui.label("Dress me for").style("font-size:14px;font-weight:600;color:var(--muted);margin-bottom:-8px")
        chips_row = ui.row().style("gap:8px;flex-wrap:nowrap;overflow-x:auto;margin:0 -20px;padding:0 20px")
        body = ui.column().classes("w-full").style("gap:14px;align-items:stretch;width:100%")

    def wardrobe():
        return db.list_items(user["id"])

    def render() -> None:
        chips_row.clear()
        with chips_row:
            for key, occ in OCCASIONS.items():
                on = key == state["occasion"]
                ui.button(occ.label, on_click=lambda k=key: pick(k)).props(
                    f'flat no-caps color={"white" if on else "dark"}').classes("tx-chip" + (" on" if on else ""))
        ui.run_javascript("document.querySelector('.tx-chip.on')?.scrollIntoView({inline:'center',block:'nearest'})")
        body.clear()
        items = wardrobe()
        with body:
            if state["query"]:  # what the user typed in Ask Trixie, shown like a sent message
                with ui.column().style("align-self:flex-end;align-items:flex-end;gap:4px;max-width:85%"):
                    ui.label("You asked").classes("muted").style("font-size:12px;font-weight:600")
                    ui.label(state["query"]).classes("tx-query")
            if state["miss"]:
                said = " or ".join(state["miss"]) if len(state["miss"]) == 2 else ", ".join(state["miss"])
                ui.label(f"There's no {said} in your wardrobe yet, so Trixie worked around it.").classes(
                    "muted").style("font-size:13px")
            if not items:
                empty_state("Let's fill your wardrobe", "Add a few pieces you own and Trixie will start putting outfits together.",
                            "Add your first piece", "/add")
                return
            request = Request(occasion=state["occasion"], weather=state["weather"])
            looks = recommend(items, request, include=state["include"], exclude=state["exclude"])
            left_out = [it.name for it in items if it.id in state["exclude"]]
            if left_out:
                ui.label(f"Leaving out your {', '.join(left_out)}.").classes("muted").style("font-size:13px")
            if not looks and left_out:
                with ui.element("section").classes("glass").style("width:100%;box-sizing:border-box;padding:16px;display:flex;flex-direction:column;gap:10px"):
                    ui.label("Nothing fits without those").classes("display").style("font-size:22px;font-weight:600")
                    ui.label(f"Without your {', '.join(left_out)}, nothing in your wardrobe suits {OCCASIONS[state['occasion']].label.lower()}.").classes("muted")
                    ui.button("Show looks with them", on_click=lambda: (state.update(exclude=[], index=0), render())).props(
                        "flat no-caps color=white").classes("tx-btn tx-primary").style("align-self:flex-start")
                return
            if not looks:
                gaps = missing_for(items, request) or ["Nothing in your wardrobe fits this yet"]
                nearly = partial_look(items, request)
                with ui.element("section").classes("glass").style("width:100%;box-sizing:border-box;padding:16px;display:flex;flex-direction:column;gap:12px"):
                    if nearly:
                        ui.label("Nearly there").classes("display").style("font-size:22px;font-weight:600")
                        with ui.element("div").style("display:grid;grid-template-columns:repeat(3,1fr);gap:8px"):
                            for it in nearly.items:
                                with ui.column().style("gap:4px;min-width:0;width:100%"):
                                    item_tile(it, 64, 96)
                                    ui.label(it.name).style("font-size:12px;font-weight:500;line-height:1.25")
                            html('<div class="tile-wrap"><div style="height:96px;border-radius:18px;border:2px dashed rgba(126,34,206,0.3);'
                                 'display:flex;align-items:center;justify-content:center;color:var(--acText);font-size:13px;font-weight:600">+ Shoes</div></div>')
                    else:
                        ui.label(f"Nothing fits {OCCASIONS[state['occasion']].label.lower()} yet").classes("display").style("font-size:22px;font-weight:600")
                    for gap in gaps:
                        ui.label(gap).classes("muted")
                    ui.link("Add shoes to finish this look" if nearly and any("shoes" in g for g in gaps) else "Add a piece", "/add").classes(
                        "tx-btn tx-primary").style("align-self:flex-start")
                return
            i = state["index"] % len(looks)
            look = looks[i]
            wanted = {it.id: it.name for it in items if it.id in state["include"]}
            missing = [n for k, n in wanted.items() if k not in {x.id for x in look.items}]
            if missing:
                ui.label(f"{', '.join(missing).capitalize()} didn't fit {OCCASIONS[state['occasion']].label.lower()}, so here's the closest look.").classes(
                    "muted").style("font-size:13px")

            def wear() -> None:
                db.mark_worn(user["id"], [it.id for it in look.items])
                toast("Nice choice. Trixie will mix it up next time.")
                state["index"] = 0
                render()

            def next_look() -> None:
                state["index"] += 1
                render()

            look_card(look, wear, next_look, i, len(looks))

    def pick(key: str) -> None:
        state["occasion"], state["index"], state["include"], state["exclude"], state["query"], state["miss"] = key, 0, [], [], "", []
        render()

    async def load_weather() -> None:
        if user.get("lat") is None:
            return
        w = await run.io_bound(weather.current, user["lat"], user["lon"])
        if weather_lbl.is_deleted:
            return
        if w is None:
            weather_lbl.set_text(f"Couldn't get the weather for {city}")
            return
        state["weather"] = w
        weather_lbl.set_text(f"{w.temp_c:.0f}° in {city} · {'rain likely' if w.raining else 'no rain expected'}")
        render()

    render()
    ui.timer(0.1, load_weather, once=True)


# ---------- wardrobe ----------

@ui.page("/wardrobe")
def wardrobe_page() -> None:
    user = signed_in_or_redirect()
    if not user:
        return
    state = {"cat": "all", "q": ""}

    with app_page("wardrobe", user["name"], "Wardrobe · Trixie"):
        with ui.row().classes("items-center justify-between w-full no-wrap"):
            with ui.column().style("gap:0"):
                ui.label("Wardrobe").classes("display").style("font-size:32px;font-weight:600;line-height:1.1")
                count = ui.label("").classes("muted").style("font-size:14px")
            html(f'<a href="/add" class="tx-btn" aria-label="Add a piece" style="width:44px;min-height:44px;padding:0;border-radius:22px;background:#121015;color:#fff">{icon("plus")}</a>')
        search = ui.input(placeholder="Search your wardrobe").props("outlined dense clearable").classes("tx-field w-full")
        chips_row = ui.row().style("gap:8px;flex-wrap:nowrap;overflow-x:auto;margin:0 -20px;padding:0 20px")
        grid = ui.element("div").classes("w-full")

    def render() -> None:
        items = db.list_items(user["id"])
        count.set_text(f"{len(items)} piece{'s' if len(items) != 1 else ''}")
        chips_row.clear()
        with chips_row:
            for key, label in [("all", "All")] + list(CATEGORY_LABELS.items()):
                n = len(items) if key == "all" else sum(1 for i in items if i.category.value == key)
                if key != "all" and n == 0:
                    continue
                on = key == state["cat"]
                ui.button(f"{label} {n}", on_click=lambda k=key: set_cat(k)).props(
                    f'flat no-caps color={"white" if on else "dark"}').classes("tx-chip" + (" on" if on else ""))
        shown = [i for i in items if (state["cat"] == "all" or i.category.value == state["cat"])
                 and state["q"].lower() in f"{i.name} {i.kind} {i.color_name}".lower()]
        grid.clear()
        with grid:
            if not items:
                empty_state("Your wardrobe is empty", "Add the clothes you own. Trixie only suggests things you actually have.",
                            "Add your first piece", "/add")
                return
            if not shown:
                with ui.column().classes("items-center w-full").style("text-align:center;gap:10px;padding:32px 8px"):
                    ui.label("Nothing matches").classes("display").style("font-size:22px;font-weight:600")
                    ui.label("Check the spelling, or add it if you own one.").classes("muted")
                    ui.button("Clear search", on_click=clear).props("flat no-caps color=dark").classes("tx-btn tx-ghost")
                return
            with ui.element("div").style("display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px"):
                for it in shown:
                    with ui.column().style("gap:6px;cursor:pointer;width:100%").on("click", lambda it=it: details(it)):
                        item_tile(it, 84, 150)
                        ui.label(it.name).style("font-size:14px;font-weight:600;line-height:1.25")
                        ui.label(f"Worn {it.times_worn} time{'s' if it.times_worn != 1 else ''}").classes("muted").style("font-size:12px;margin-top:-4px")

    def set_cat(k: str) -> None:
        state["cat"] = k
        render()

    def on_search(e) -> None:
        state["q"] = e.value or ""
        render()

    def clear() -> None:
        state["q"], state["cat"] = "", "all"
        search.set_value("")
        render()

    def details(it) -> None:
        with ui.dialog() as dlg, ui.card().classes("tx-dialog").style("width:min(420px,92vw);padding:20px;gap:12px"):
            item_tile(it, 110, 180)
            ui.label(it.name).classes("display").style("font-size:24px;font-weight:600")
            ui.label(f"{it.kind.capitalize()} · {it.color_name or 'colour'} · {FORMALITY_LABELS[it.formality].lower()}").classes("muted")
            ui.label(f"Worn {it.times_worn} times" + (f" · last {it.days_since_worn} days ago" if it.days_since_worn is not None else "")).classes("muted").style("font-size:14px")
            with ui.row().classes("w-full no-wrap").style("gap:10px"):
                ui.button("Close", on_click=dlg.close).props("flat no-caps color=dark").classes("tx-btn tx-ghost").style("flex:1")
                ui.button("Remove", on_click=lambda: confirm_remove(it, dlg)).props("flat no-caps color=red-8").classes("tx-btn").style("flex:1;background:#FEE2E2;color:#B91C1C")
        dlg.open()

    def confirm_remove(it, parent) -> None:
        with ui.dialog() as dlg, ui.card().classes("tx-dialog").style("width:min(360px,90vw);padding:22px;gap:10px"):
            ui.label(f"Remove {it.name}?").classes("display").style("font-size:22px;font-weight:600")
            ui.label("Trixie will stop using it in outfits. This can't be undone.").classes("muted")
            with ui.row().classes("w-full no-wrap").style("gap:10px;margin-top:6px"):
                ui.button("Keep it", on_click=dlg.close).props("flat no-caps color=dark").classes("tx-btn tx-ghost").style("flex:1")

                def do() -> None:
                    db.delete_item(user["id"], it.id)
                    dlg.close()
                    parent.close()
                    toast(f"{it.name} removed")
                    render()
                ui.button("Remove", on_click=do).props("flat no-caps color=white").classes("tx-btn").style("flex:1;background:#DC2626;color:#fff")
        dlg.open()

    search.on_value_change(on_search)
    render()


# ---------- add a piece ----------

@ui.page("/add")
def add_page() -> None:
    user = signed_in_or_redirect()
    if not user:
        return
    photo = {"path": None}

    with app_page("add", user["name"], "Add a piece · Trixie"):
        with ui.row().classes("items-center w-full no-wrap").style("gap:6px"):
            html(f'<a href="/wardrobe" class="tx-btn" aria-label="Back" style="width:40px;min-height:40px;padding:0;margin-left:-10px;color:var(--text)">{icon("back")}</a>')
            ui.label("Add a piece").classes("display").style("font-size:28px;font-weight:600")

        with ui.element("section").classes("glass").style("padding:16px;display:flex;flex-direction:column;gap:8px"):
            ui.label("Photo (optional)").style("font-size:14px;font-weight:600")
            ui.label("Lay one item flat in good light." + (" Trixie will fill in the details from it." if ai.photos_enabled() else "")).classes("muted").style("font-size:13px")
            preview = ui.image().style("max-height:220px;border-radius:16px;display:none")
            with ui.row().classes("items-center no-wrap").style("gap:10px") as reading:
                ui.spinner(size="20px", color="purple")
                ui.label("Reading colour, fabric and fit… you can fill in the details yourself meanwhile.").classes("muted").style("font-size:14px")
            reading.set_visibility(False)
            unsure_lbl = ui.label("").style("font-size:13px;font-weight:500;color:#92400E;background:#FEF3C7;padding:8px 12px;border-radius:12px")
            unsure_lbl.set_visibility(False)

            async def on_upload(e) -> None:
                ctype = e.file.content_type or ""
                if ctype not in {"image/jpeg", "image/png", "image/webp"}:
                    toast("Use a JPG, PNG or WebP photo", ok=False)
                    return
                data = await e.file.read()
                ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[ctype]
                rel = f"{user['id']}/{uuid.uuid4().hex}{ext}"   # random name, never the original file name
                dest = UPLOADS / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                photo["path"] = rel
                preview.set_source(f"/uploads/{rel}")
                preview.style("display:block")
                uploader.reset()
                if not ai.photos_enabled():
                    toast("Photo added")
                    return
                reading.set_visibility(True)
                tags = await run.io_bound(ai.tag_photo, data)
                if uploader.is_deleted:  # the user left the page while Trixie was reading
                    return
                reading.set_visibility(False)
                if not tags:
                    toast("Couldn't read the photo. Fill in the details yourself.", ok=False)
                    refresh()
                    return
                if (name.value or "").strip():  # the user already typed: don't overwrite their work
                    toast("Trixie read the photo, but kept what you typed.")
                    return
                name.set_value(tags["name"])
                category.set_value(tags["category"])
                kind.set_options(KINDS[tags["category"]], value=tags["kind"])
                guess = (tags["color_name"] or "").lower()
                color_name.set_value(guess if guess in COLOR_NAMES else None)
                formality.set_value(tags["formality"])
                warm.set_value(tags["warmth"])
                rain.set_value(tags["rain_ok"])
                if tags["unsure"]:
                    unsure_lbl.set_text("Trixie isn't sure about: " + ", ".join(tags["unsure"]).replace("_", " ") + ". Please check.")
                    unsure_lbl.set_visibility(True)
                refresh()
                toast("Trixie filled in the details. Check them before saving.")

            uploader = ui.upload(on_upload=on_upload, auto_upload=True, max_file_size=8_000_000,
                      on_rejected=lambda: toast("Photo is too big (max 8 MB)", ok=False)).props(
                'accept="image/jpeg,image/png,image/webp" flat label="Choose a photo"').classes("tx-upload")

        with ui.element("section").classes("glass").style("padding:16px;display:flex;flex-direction:column;gap:12px"):
            name = ui.input("Name", placeholder="e.g. Navy chinos").props("outlined").classes("tx-field w-full")
            category = ui.select({k: v[:-1] if v.endswith("s") else v for k, v in CATEGORY_LABELS.items()}, label="Category", value="top").props("outlined").classes("tx-field w-full")
            kind = ui.select(KINDS["top"], label="Type", value="shirt").props("outlined").classes("tx-field w-full")
            color_name = ui.select({n: n.capitalize() for n in COLOR_NAMES}, label="Colour", value=None, with_input=True).props(
                "outlined clearable").classes("tx-field w-full")
            swatch = html('<div></div>')
            ui.label("How dressy is it?").style("font-size:14px;font-weight:600;margin-bottom:-6px")
            formality_lbl = ui.label(FORMALITY_LABELS[3]).classes("muted").style("font-size:13px")
            formality = ui.slider(min=1, max=5, step=1, value=3).props("markers color=purple")
            warm = ui.toggle({1: "Light", 2: "Medium", 3: "Warm"}, value=1).props("no-caps rounded unelevated toggle-color=purple")
            rain = ui.switch("OK to wear in the rain", value=True).props("color=purple")
            save = ui.button("Save to wardrobe").props("flat no-caps unelevated color=white").classes("tx-btn tx-primary w-full")

    def on_category(e) -> None:
        kind.set_options(KINDS[e.value], value=KINDS[e.value][0])

    def refresh() -> None:
        formality_lbl.set_text(FORMALITY_LABELS[int(formality.value)])
        hexv = COLOR_NAMES.get(color_name.value or "")
        swatch.set_content(f'<div style="display:flex;align-items:center;gap:8px;margin-top:-4px"><span style="width:22px;height:22px;border-radius:11px;'
                           f'background:{hexv};box-shadow:inset 0 0 0 1px rgba(0,0,0,0.15)"></span><span class="muted" style="font-size:13px">'
                           f'{(color_name.value or "").capitalize()}</span></div>' if hexv else
                           '<div class="muted" style="font-size:13px;margin-top:-4px">Pick the closest colour</div>')
        ok = bool((name.value or "").strip()) and bool(hexv)
        save.set_enabled(ok)
        save.classes(remove="disabled") if ok else save.classes("disabled")

    def do_save() -> None:
        try:
            db.add_item(user["id"], dict(
                name=name.value.strip(), category=category.value, kind=kind.value,
                color=COLOR_NAMES[color_name.value], color_name=color_name.value,
                style="ethnic" if kind.value in ETHNIC_KINDS else "western",
                formality=int(formality.value), warmth=int(warm.value), rain_ok=bool(rain.value),
                photo=photo["path"]))
        except ValueError:
            toast("Couldn't save. Check the details and try again.", ok=False)
            return
        toast(f"{name.value.strip()} added to your wardrobe")
        ui.navigate.to("/wardrobe")

    category.on_value_change(on_category)
    for el in (name, color_name, formality):
        el.on_value_change(lambda _: refresh())
    save.on_click(do_save)
    refresh()


# ---------- looks (V2) and ask Trixie ----------

@ui.page("/looks")
def looks_page() -> None:
    user = signed_in_or_redirect()
    if not user:
        return
    with app_page("looks", user["name"], "Looks · Trixie"):
        ui.label("Looks").classes("display").style("font-size:32px;font-weight:600")
        empty_state("Coming in the next version", "Planned outfits for your events, saved looks and what you wore.",
                    "Get today's look", "/")


@ui.page("/ask")
def ask_page() -> None:
    user = signed_in_or_redirect()
    if not user:
        return
    setup_page("Ask Trixie")
    with ui.element("main").classes("tx-page").style("min-height:100vh;padding-bottom:24px"):
        with ui.row().classes("w-full justify-end"):
            html('<a href="/" class="tx-btn" aria-label="Close" style="width:40px;min-height:40px;padding:0;color:var(--text)">'
                 '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M6 6 L18 18 M18 6 L6 18"></path></svg></a>')
        with ui.column().classes("items-center w-full").style("gap:14px;text-align:center;margin-top:12px"):
            orb(110)
            ui.label(f"Hi {first_name(user)}. What do you need?").classes("display").style("font-size:28px;font-weight:600;line-height:1.2")
            hint = ui.label("Try “Dress me for Rahul's wedding” or “job interview tomorrow”.").classes("muted")
        with ui.row().classes("w-full no-wrap items-center glass").style("gap:6px;padding:4px 6px 4px 16px;border-radius:28px;margin-top:8px"):
            box = ui.input(placeholder="Type to Trixie…").props("borderless dense").classes("w-full").style("font-size:16px")
            send = ui.button(icon="arrow_upward").props("round unelevated color=primary").style("min-width:44px;min-height:44px")
        with ui.row().classes("items-center no-wrap").style("gap:10px") as thinking:
            ui.spinner(size="20px", color="purple")
            ui.label("Trixie is thinking…").classes("muted")
        thinking.set_visibility(False)
        if not ai.enabled():
            ui.label("Offline mode: Trixie matches keywords. Add an NVIDIA API key to .env for the full AI.").classes("muted").style("font-size:12px;text-align:center")
        with ui.element("div").style("display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:8px"):
            for href, ic, title, sub in [("/add", "camera", "Add a piece", "Snap something you own"),
                                         ("/?occasion=office", "hanger", "Office look", "For a work day"),
                                         ("/?occasion=wedding", "heart", "Wedding look", "Ethnic and festive"),
                                         ("/wardrobe", "search", "My wardrobe", "Everything you own")]:
                html(f'<a href="{href}" class="glass" style="display:flex;flex-direction:column;gap:8px;padding:14px;text-decoration:none;color:var(--text);border-radius:20px">'
                     f'<span style="width:40px;height:40px;border-radius:13px;background:var(--soft);color:var(--acText);display:flex;align-items:center;justify-content:center">{icon(ic, 20)}</span>'
                     f'<b style="font-size:15px">{title}</b><span class="muted" style="font-size:12px;margin-top:-4px">{sub}</span></a>')

    async def ask() -> None:
        text = (box.value or "").strip()
        if not text:
            hint.set_text("Type what you're dressing for first.")
            return
        send.disable()
        thinking.set_visibility(True)
        result = await run.io_bound(ai.parse_request, text)
        if send.is_deleted:
            return
        occ = result["occasion"]
        reply = result["reply"] or f"Here's what I'd wear for {OCCASIONS[occ].label.lower()}."
        clothes = db.list_items(user["id"])
        want, avoid = named_pieces(clothes, text)
        gone = "|".join(not_found(clothes, text))
        ui.navigate.to(f"/?occasion={occ}&note={quote(reply)}&include={','.join(map(str, want))}&exclude={','.join(map(str, avoid))}&q={quote(text[:160])}&miss={quote(gone)}")

    send.on_click(ask)
    box.on("keydown.enter", ask)


# ---------- profile ----------

@ui.page("/profile")
def profile_page() -> None:
    user = signed_in_or_redirect()
    if not user:
        return
    with app_page("profile", user["name"], "Profile · Trixie"):
        with ui.row().classes("items-center no-wrap").style("gap:16px"):
            ui.label((first_name(user)[:1] or "A").upper()).style(
                "width:72px;height:72px;border-radius:36px;background:linear-gradient(135deg,#7E22CE,#DB2777);color:#fff;"
                "display:flex;align-items:center;justify-content:center;font:600 30px Fraunces,Georgia,serif")
            with ui.column().style("gap:2px"):
                ui.label(user["name"]).classes("display").style("font-size:28px;font-weight:600")
                ui.label(user["email"]).classes("muted")
        items = db.list_items(user["id"])
        with ui.element("div").style("display:grid;grid-template-columns:1fr 1fr;gap:10px"):
            for n, lbl in [(len(items), "pieces"), (sum(i.times_worn for i in items), "times worn")]:
                with ui.column().style("gap:0;padding:12px 14px;border-radius:16px;background:var(--soft)"):
                    ui.label(str(n)).style("font-size:22px;font-weight:700")
                    ui.label(lbl).classes("muted").style("font-size:12px")

        ui.label("Your city").style("font-size:14px;font-weight:600;color:var(--muted);margin-bottom:-8px")
        with ui.element("section").classes("glass").style("padding:14px 16px;display:flex;flex-direction:column;gap:10px"):
            city_lbl = ui.label(user.get("city") or "Not set: add it for live weather").style("font-size:15px;font-weight:500")
            with ui.row().classes("w-full no-wrap items-center").style("gap:8px"):
                city_box = ui.input(placeholder="Search a city, e.g. Bengaluru").props("outlined dense").classes("tx-field").style("flex:1")
                find = ui.button("Find").props("flat no-caps color=white").classes("tx-btn tx-primary").style("min-height:40px")
            results = ui.column().classes("w-full").style("gap:6px")

        async def search_city() -> None:
            find.disable()
            matches = await run.io_bound(weather.find_city, city_box.value or "")
            if find.is_deleted:
                return
            find.enable()
            results.clear()
            with results:
                if not matches:
                    ui.label("No city found. Check the spelling.").classes("muted").style("font-size:13px")
                for m in matches:
                    ui.button(m["label"], on_click=lambda m=m: choose(m)).props("flat no-caps align=left color=dark").classes("tx-btn tx-ghost w-full").style("justify-content:flex-start;min-height:42px")

        def choose(m: dict) -> None:
            db.set_city(user["id"], m["label"], m["lat"], m["lon"])
            city_lbl.set_text(m["label"])
            results.clear()
            city_box.set_value("")
            toast(f"City set to {m['label'].split(',')[0]}. Home now uses live weather.")

        find.on_click(search_city)
        city_box.on("keydown.enter", search_city)

        def sign_out() -> None:
            app.storage.user.clear()
            ui.navigate.to("/signin")

        ui.button("Sign out", on_click=sign_out).props("flat no-caps color=dark").classes("tx-btn tx-ghost").style("align-self:center;min-width:180px")
        ui.label("Trixie 0.1").classes("muted").style("text-align:center;font-size:12px")
