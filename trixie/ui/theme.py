"""Trixie's look: the glossy Pearl background, glass cards, buttons, the black bar and the orb."""
from __future__ import annotations

from contextlib import contextmanager

from nicegui import ui

FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600'
    '&family=Inter:wght@400;500;600;700&display=swap">'
)

IRI = ("radial-gradient(circle at 34% 28%,#FFFFFF 0%,rgba(255,255,255,0.85) 9%,rgba(255,255,255,0) 26%),"
       "radial-gradient(circle at 72% 30%,#7DD3FC 0%,rgba(125,211,252,0) 46%),"
       "radial-gradient(circle at 28% 78%,#F9A8D4 0%,rgba(249,168,212,0) 52%),"
       "radial-gradient(circle at 78% 80%,#C084FC 0%,rgba(192,132,252,0) 55%),"
       "linear-gradient(135deg,#E9D5FF,#A78BFA 55%,#F0ABFC)")

CSS = """
:root{--text:#1A1523;--muted:#6B6478;--line:rgba(26,21,35,0.10);--soft:rgba(126,34,206,0.07);
--acText:#6B21A8;--a1:#7E22CE;--a2:#DB2777;--tile:#FFFFFF}
html,body{margin:0;background:#F7F3FA;color:var(--text);font-family:Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased}
*{scrollbar-width:none}*::-webkit-scrollbar{display:none}
.nicegui-content{padding:0!important}
.display{font-family:Fraunces,Georgia,serif;letter-spacing:-0.01em}
.tx-bg{position:fixed;inset:0;z-index:0;overflow:hidden;pointer-events:none;
 background:linear-gradient(160deg,#FBF8FD 0%,#F4EEFA 45%,#FBEFF4 100%)}
.tx-bg i{position:absolute;border-radius:50%;filter:blur(60px);opacity:.7}
.tx-bg i:nth-child(1){width:420px;height:420px;left:-120px;top:-120px;background:#E9D5FF}
.tx-bg i:nth-child(2){width:380px;height:380px;right:-140px;top:30%;background:#FBCFE8}
.tx-bg i:nth-child(3){width:360px;height:360px;left:10%;bottom:-160px;background:#FDE7C8}
.tx-bg::after{content:"";position:absolute;inset:-20% -10% auto -10%;height:60%;
 background:radial-gradient(ellipse at 50% 0%,rgba(255,255,255,0.9),rgba(255,255,255,0) 70%)}
.tx-page{position:relative;z-index:1;width:100%;max-width:560px;margin:0 auto;padding:28px 20px 130px;
 box-sizing:border-box;display:flex;flex-direction:column;gap:18px}
.glass{background:linear-gradient(160deg,rgba(255,255,255,0.82),rgba(255,255,255,0.55));
 backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);border:1px solid rgba(255,255,255,0.7);
 box-shadow:0 10px 30px rgba(60,30,90,0.08),inset 0 1px 0 rgba(255,255,255,0.9);border-radius:24px}
.muted{color:var(--muted)}
.tx-btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:0 20px;
 border-radius:16px;border:0;font:600 15px Inter,system-ui,sans-serif;cursor:pointer;text-decoration:none;
 transition:transform .08s,filter .15s,background .15s,opacity .15s;box-sizing:border-box}
.tx-btn:active{transform:scale(0.96)}.tx-btn:focus-visible{outline:2px solid var(--acText);outline-offset:2px}
.tx-btn[disabled],.tx-btn.disabled{opacity:.4;pointer-events:none}
.tx-btn.q-btn{text-transform:none}
.tx-primary,.tx-primary.q-btn{color:#fff!important}
.tx-query {
  background: #16121F; color: #fff; padding: 10px 14px; border-radius: 18px 18px 4px 18px;
  font-size: 15px; line-height: 1.4; word-break: break-word;
}
.tx-ghost.q-btn,.tx-chip.q-btn{color:var(--text)!important}
.tx-chip.on.q-btn{color:#fff!important}
.tx-link.q-btn{color:var(--acText)!important}
.tile-wrap{width:100%}
.tx-dialog{background:#fff!important;border-radius:24px!important;box-shadow:0 24px 60px rgba(30,15,50,0.25)!important}
.tx-upload{width:100%;border-radius:16px!important;box-shadow:none!important;border:1.5px dashed rgba(126,34,206,0.35)!important;background:rgba(255,255,255,0.6)!important}
.tx-upload .q-uploader__header{background:transparent!important;color:var(--acText)!important}
.tx-primary{background:linear-gradient(135deg,var(--a1),var(--a2));color:#fff;box-shadow:0 8px 20px rgba(126,34,206,0.25)}
.tx-primary:hover{filter:brightness(1.07)}
.tx-ghost{background:rgba(255,255,255,0.6);color:var(--text);border:1px solid var(--line)}
.tx-ghost:hover{background:#fff}
.tx-chip{display:inline-flex;align-items:center;min-height:38px;padding:0 14px;border-radius:999px;border:1px solid var(--line);
 background:rgba(255,255,255,0.6);color:var(--text);font:500 14px Inter,system-ui,sans-serif;cursor:pointer;white-space:nowrap;
 transition:background .15s,transform .08s}
.tx-chip:hover{background:#fff}.tx-chip:active{transform:scale(0.96)}
.tx-chip.on{background:#121015;color:#fff;border-color:#121015}
.tx-tag{display:inline-flex;align-items:center;gap:4px;min-height:26px;padding:0 10px;border-radius:999px;
 background:var(--soft);color:var(--acText);font-size:12px;font-weight:600}
.tile{background:var(--tile);border-radius:18px;display:flex;align-items:center;justify-content:center;
 box-shadow:inset 0 0 0 1px rgba(0,0,0,0.05)}
.orb{display:inline-block;flex:0 0 auto;border-radius:50%;background:""" + IRI + """;
 box-shadow:0 0 18px rgba(196,132,252,0.5),inset 0 -4px 8px rgba(76,29,149,0.3),inset 0 2px 3px rgba(255,255,255,0.7);
 animation:orbglow 4s ease-in-out infinite}
@keyframes orbglow{0%,100%{filter:hue-rotate(0deg)}50%{filter:hue-rotate(-18deg) saturate(1.15)}}
.tx-dock{position:fixed;left:0;right:0;bottom:0;z-index:20;padding:24px 14px 14px;pointer-events:none;
 background:linear-gradient(180deg,rgba(247,243,250,0),rgba(247,243,250,0.85) 45%)}
.bnav{pointer-events:auto;display:flex;align-items:center;justify-content:space-around;height:64px;max-width:420px;margin:0 auto;
 padding:0 6px;border-radius:32px;background:#121015;box-shadow:0 14px 34px rgba(10,5,20,0.35),inset 0 1px 0 rgba(255,255,255,0.08)}
.bn-item{width:48px;height:48px;border-radius:24px;display:flex;align-items:center;justify-content:center;
 color:rgba(255,255,255,0.6);text-decoration:none;transition:background .18s,color .18s,transform .08s}
.bn-item:hover{color:#fff;background:rgba(255,255,255,0.08)}.bn-item:active,.bn-orb:active{transform:scale(0.92)}
.bn-item[aria-current=page]{background:#fff;color:#121015}
.bn-item:focus-visible,.bn-orb:focus-visible{outline:2px solid #fff;outline-offset:2px}
.bn-av{width:30px;height:30px;border-radius:15px;display:flex;align-items:center;justify-content:center;
 background:linear-gradient(135deg,var(--a1),var(--a2));color:#fff;font:600 13px Inter,sans-serif;box-shadow:0 0 0 2px rgba(255,255,255,0.18)}
.bn-item.me[aria-current=page]{background:transparent}.bn-item.me[aria-current=page] .bn-av{box-shadow:0 0 0 2px #121015,0 0 0 4px #fff}
.bn-orb{width:58px;height:58px;display:flex;align-items:center;justify-content:center;border-radius:50%;text-decoration:none}
.tx-field .q-field__control{border-radius:14px!important;background:rgba(255,255,255,0.85)!important}
.tx-field .q-field__label{font-weight:500}
.q-notifications__list--bottom{bottom:92px!important}
.q-notification{border-radius:14px!important;font-family:Inter,system-ui,sans-serif}
@media (prefers-reduced-motion: reduce){.orb{animation:none}.tx-btn,.tx-chip{transition:none}}
"""

ICONS = {
    "home": '<path d="M4 11 L12 4 L20 11 L20 20 L14 20 L14 14 L10 14 L10 20 L4 20 Z"></path>',
    "heart": '<path d="M12 20 C12 20 4 14.6 4 9.2 C4 6.3 6.2 4.5 8.5 4.5 C10.1 4.5 11.3 5.4 12 6.6 C12.7 5.4 13.9 4.5 15.5 4.5 C17.8 4.5 20 6.3 20 9.2 C20 14.6 12 20 12 20 Z"></path>',
    "hanger": '<path d="M12 7 A2 2 0 1 1 14 5 M12 7 L12 9 L3 16 L21 16 L12 9"></path>',
    "plus": '<path d="M12 5 L12 19 M5 12 L19 12"></path>',
    "search": '<circle cx="11" cy="11" r="6"></circle><path d="M16 16 L20 20"></path>',
    "camera": '<path d="M4 8 L8 8 L9.5 5.5 L14.5 5.5 L16 8 L20 8 L20 19 L4 19 Z"></path><circle cx="12" cy="13" r="3.5"></circle>',
    "back": '<path d="M15 5 L8 12 L15 19"></path>',
}


def icon(name: str, size: int = 22) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def html(markup: str):
    """Our own trusted markup (icons, drawings). Never pass text typed by a user here."""
    return ui.html(markup, sanitize=False)


def orb(size: int) -> None:
    html(f'<span class="orb" aria-hidden="true" style="width:{size}px;height:{size}px"></span>')


def setup_page(title: str = "Trixie") -> None:
    ui.page_title(title)
    ui.add_head_html(FONTS)
    ui.add_css(CSS)
    ui.colors(primary="#7E22CE", secondary="#DB2777", positive="#16A34A", negative="#DC2626")
    ui.query("body").style("background:#F7F3FA")
    html('<div class="tx-bg" aria-hidden="true"><i></i><i></i><i></i></div>')


def bottom_bar(current: str, initial: str) -> None:
    def item(href: str, label: str, inner: str, extra: str = "") -> str:
        cur = ' aria-current="page"' if href.strip("/") == current else ""
        return f'<a href="/{href}" class="bn-item{extra}" aria-label="{label}"{cur}>{inner}</a>'

    safe_initial = (initial[:1] or "A").upper() if initial[:1].isalpha() else "A"
    html('<div class="tx-dock"><nav class="bnav" aria-label="Main">'
         + item("", "Home", icon("home"))
         + item("looks", "Looks", icon("heart"))
         + '<a href="/ask" class="bn-orb" aria-label="Ask Trixie"><span class="orb" style="width:50px;height:50px"></span></a>'
         + item("wardrobe", "Wardrobe", icon("hanger"))
         + item("profile", "Profile", f'<span class="bn-av">{safe_initial}</span>', " me")
         + "</nav></div>")


@contextmanager
def app_page(current: str, user_name: str, title: str = "Trixie"):
    """Standard page: background, centred column, black bar at the bottom."""
    setup_page(title)
    with ui.element("main").classes("tx-page") as main:
        yield main
    bottom_bar(current, user_name)


def toast(message: str, ok: bool = True) -> None:
    ui.notify(message, type="positive" if ok else "negative", position="bottom", timeout=4000)
