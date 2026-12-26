"""Simple line drawings of clothes, coloured with each item's own colour."""
INK = "#16211E"
MUT = "#52605B"

def _draw(k, c, s=96):
  st=f'stroke="{INK}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"'
  f=f'fill="{c}" {st}'; n=f'fill="none" {st}'
  P={
  'shirt':f'<path d="M36 16 L20 24 L8 54 L21 60 L28 44 L28 88 L72 88 L72 44 L79 60 L92 54 L80 24 L64 16 L50 24 Z" {f}></path><path d="M36 16 L42 34 L50 24 L58 34 L64 16 M50 24 L50 88" {n}></path>',
  'tee':f'<path d="M36 18 L18 26 L9 46 L24 53 L29 44 L29 86 L71 86 L71 44 L76 53 L91 46 L82 26 L64 18 Q50 32 36 18 Z" {f}></path>',
  'kurta':f'<path d="M40 8 L26 14 L14 52 L25 56 L32 38 L27 94 L73 94 L68 38 L75 56 L86 52 L74 14 L60 8 Z" {f}></path><path d="M40 8 L41 14 L59 14 L60 8 M50 14 L50 42 M46 42 L54 42 M31 70 L29 94 M69 70 L71 94" {n}></path>',
  'trouser':f'<path d="M31 8 L69 8 L75 93 L56 93 L50 36 L44 93 L25 93 Z" {f}></path><path d="M30 17 L70 17 M50 17 L50 36" {n}></path>',
  'churidar':f'<path d="M30 8 L70 8 L72 40 L63 93 L53 93 L50 42 L47 93 L37 93 L28 40 Z" {f}></path><path d="M38 80 L47 80 M37.500 86 L47 86 M53 80 L62 80 M53 86 L62.500 86" {n}></path>',
  'jacket':f'<path d="M40 10 L26 16 L31 42 L27 88 L73 88 L69 42 L74 16 L60 10 Z" {f}></path><path d="M40 10 L42 17 L58 17 L60 10 M50 17 L50 88 M57 36 L65 36 M33 66 L42 66 M58 66 L67 66" {n}></path>',
  'sneaker':f'<path d="M12 40 L12 66 L90 66 Q90 54 74 51 L56 42 L46 30 L34 38 Z" {f}></path><path d="M10 66 L91 66 L89 74 L12 74 Z" fill="#FFFFFF" {st}></path><path d="M48 44 L55 37 M55 48 L61 42" {n}></path>',
  'jutti':f'<path d="M10 52 Q22 44 32 50 Q46 60 66 54 Q82 50 88 34 Q95 58 80 68 L14 68 Q8 62 10 52 Z" {f}></path><path d="M12 68 L80 68 L79 73 L13 73 Z" fill="{INK}" {st}></path>',
  'watch':f'<path d="M40 6 L60 6 L62 32 L38 32 Z M38 68 L62 68 L60 94 L40 94 Z" {f}></path><circle cx="50" cy="50" r="22" {f}></circle><circle cx="50" cy="50" r="16" fill="#FFFFFF" {st}></circle><path d="M50 40 L50 50 L57 54" {n}></path>',
  'ring':f'<circle cx="50" cy="56" r="27" fill="none" stroke="{INK}" stroke-width="11"></circle><circle cx="50" cy="56" r="27" fill="none" stroke="{c}" stroke-width="8"></circle><rect x="40" y="20" width="20" height="14" rx="3" {f}></rect>',
  'pendant':f'<path d="M18 10 Q22 52 50 62 Q78 52 82 10" fill="none" stroke="{MUT}" stroke-width="2.500"></path><path d="M50 60 L60 74 L50 90 L40 74 Z" {f}></path>',
  'specs':f'<rect x="8" y="38" width="35" height="27" rx="9" fill="#FFFFFF" stroke="{c}" stroke-width="5"></rect><rect x="57" y="38" width="35" height="27" rx="9" fill="#FFFFFF" stroke="{c}" stroke-width="5"></rect><path d="M43 47 Q50 41 57 47" fill="none" stroke="{c}" stroke-width="5"></path>'}[k]
  return f'<svg width="{s}" height="{s}" viewBox="0 0 100 100" aria-hidden="true">{P}</svg>'


KIND_TO_DRAWING = {
    "shirt": "shirt", "overshirt": "shirt",
    "tee": "tee", "polo": "tee", "t-shirt": "tee",
    "kurta": "kurta",
    "chinos": "trouser", "jeans": "trouser", "trousers": "trouser", "shorts": "trouser",
    "churidar": "churidar", "pyjama": "churidar", "dhoti": "churidar",
    "jacket": "jacket", "nehru jacket": "jacket", "blazer": "jacket",
    "sneakers": "sneaker", "loafers": "sneaker", "derbies": "sneaker", "oxfords": "sneaker", "boots": "sneaker",
    "juttis": "jutti", "mojaris": "jutti", "kolhapuris": "jutti",
    "watch": "watch", "ring": "ring", "pendant": "pendant", "chain": "pendant", "spectacles": "specs",
}
CATEGORY_FALLBACK = {"top": "shirt", "bottom": "trouser", "shoes": "sneaker", "layer": "jacket", "accessory": "watch"}


def drawing(kind: str, category: str, color: str, size: int = 96) -> str:
    """SVG markup for an item, e.g. drawing("chinos", "bottom", "#1F2A44")."""
    key = KIND_TO_DRAWING.get(kind.lower(), CATEGORY_FALLBACK.get(category, "shirt"))
    return _draw(key, color, size)
