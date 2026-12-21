"""
NBA Challenge Calculator – NiceGUI frontend.

Run:
    python -m src.ui          (from project root)
    python src/ui.py          (also works)
"""

from pathlib import Path
import asyncio
import sys
import html
import httpx

# Ensure project root is on sys.path so `src.*` imports work
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from nicegui import background_tasks, ui

API_URL = "http://localhost:8000"

# UI-only key for the OT button; OT is sent to the API as period 4.
OT_KEY = 5
OT_SECONDS = 300

CHALLENGE_TYPES = [
    "oob_challenge",
    "nofoul2_keepBall",
    "nofoul2_jumpBall",
    "nofoul2_loseBall",
    "nofoul3_keepBall",
    "nofoul3_jumpBall",
    "nofoul3_loseBall",
    "nogoaltend",
    "noand1",
]

# Display-only labels for the dropdown. The value sent to the API is still the
# raw key from CHALLENGE_TYPES.
CHALLENGE_LABELS = {
    "oob_challenge": "Out of Bounds",
    "nofoul2_keepBall": "No Foul (2PT) · Keep Ball",
    "nofoul2_jumpBall": "No Foul (2PT) · Jump Ball",
    "nofoul2_loseBall": "No Foul (2PT) · Lose Ball",
    "nofoul3_keepBall": "No Foul (3PT) · Keep Ball",
    "nofoul3_jumpBall": "No Foul (3PT) · Jump Ball",
    "nofoul3_loseBall": "No Foul (3PT) · Lose Ball",
    "nogoaltend": "No Goaltend",
    "noand1": "No And-One",
}

# ── Custom CSS: hardwood-at-night theme, orange accents ─────────────────────────
CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Barlow+Condensed:wght@500;600;700;800&display=swap');

:root {
    --bg: #140d08;
    --panel: rgba(38, 25, 17, 0.72);
    --panel-solid: #24170f;
    --field: #1c120b;
    --line: rgba(255, 170, 110, 0.12);
    --line-strong: rgba(255, 170, 110, 0.22);
    --text: #f7ede2;
    --muted: #b8977a;
    --dim: #7d6352;
    --orange: #f26a1b;
    --orange-2: #ff9f1c;
    --red: #f87171;
    --display: 'Barlow Condensed', 'Inter', system-ui, sans-serif;
}

*, *::before, *::after { box-sizing: border-box; }

body {
    font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
    line-height: 1.55;
    color-scheme: dark;
    color: var(--text);
    background-color: var(--bg) !important;
    background-image:
        radial-gradient(1200px 600px at 15% -10%, rgba(242,106,27,0.16), transparent 60%),
        radial-gradient(900px 500px at 110% 110%, rgba(255,159,28,0.10), transparent 60%),
        repeating-linear-gradient(90deg, rgba(255,255,255,0.012) 0 2px, transparent 2px 64px) !important;
    background-attachment: fixed !important;
    min-height: 100vh;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}

/* Faint half-court outline behind everything */
body::before {
    content: '';
    position: fixed;
    left: 50%;
    bottom: -38vmin;
    width: 76vmin;
    height: 76vmin;
    transform: translateX(-50%);
    border: 2px solid rgba(255,170,110,0.05);
    border-radius: 50%;
    pointer-events: none;
    z-index: 0;
}
body::after {
    content: '';
    position: fixed;
    left: 0; right: 0;
    bottom: 0;
    height: 2px;
    background: rgba(255,170,110,0.05);
    pointer-events: none;
    z-index: 0;
}

/* NiceGUI resets */
.nicegui-content { padding: 0 !important; position: relative; z-index: 1; }
.q-page { background: transparent !important; min-height: auto !important; }

/* ── Page wrapper ── */
.page {
    width: 100%;
    max-width: 1360px;
    min-height: 100vh;
    margin: 0 auto;
    padding: clamp(0.9rem, 3vh, 2.5rem) clamp(1rem, 2.5vw, 2rem) clamp(0.6rem, 2vh, 1.5rem);
    display: flex;
    flex-direction: column;
    /* Top-aligned so the header and tabs stay put when switching tabs of different heights. */
    justify-content: flex-start;
    gap: clamp(0.8rem, 2.6vh, 2rem);
}

/* ── Hero ── */
.hero { text-align: center; }
.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.3rem 0.8rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--orange-2);
    background: rgba(242,106,27,0.10);
    border: 1px solid rgba(242,106,27,0.28);
}
.hero-badge .dot {
    width: 6px; height: 6px; border-radius: 50%;
    background: var(--orange-2);
    box-shadow: 0 0 10px var(--orange-2);
}
.hero h1 {
    margin: clamp(0.35rem, 1.2vh, 0.9rem) 0 clamp(0.15rem, 0.6vh, 0.4rem) !important;
    font-family: var(--display);
    font-size: clamp(2rem, min(6vw, 6.2vh), 4rem) !important;
    font-weight: 800 !important;
    line-height: 1 !important;
    letter-spacing: 0.01em;
    text-transform: uppercase;
    background: linear-gradient(180deg, #fff7ef 0%, #f3d3b5 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}
.hero h1 span {
    background: linear-gradient(90deg, var(--orange), var(--orange-2));
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}
.hero p {
    margin: 0 auto;
    max-width: 640px;
    color: var(--muted);
    font-size: clamp(0.85rem, 1.9vh, 0.98rem);
}

/* ── Layout ── */
/* Wide: three columns side by side, sized to fit the window height.
   Medium: two input cards side by side, results underneath.
   Narrow: everything stacked. */
.layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1.15fr);
    gap: clamp(0.9rem, 1.6vw, 1.5rem);
    align-items: stretch;
}
@media (max-width: 1099px) {
    .layout { grid-template-columns: 1fr 1fr; }
    .layout > .right-panel { grid-column: 1 / -1; }
}
@media (max-width: 720px) {
    .layout { grid-template-columns: 1fr; }
}

/* ── Glass card ── */
.card {
    position: relative;
    display: flex;
    flex-direction: column;
    padding: clamp(1rem, 2.6vh, 1.6rem) clamp(1rem, 1.6vw, 1.6rem);
    background: var(--panel);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid var(--line);
    border-radius: 20px;
    box-shadow:
        0 24px 60px -20px rgba(0,0,0,0.7),
        inset 0 1px 0 rgba(255,255,255,0.04);
}
.card::before {
    content: '';
    position: absolute;
    top: 0; left: 1.6rem; right: 1.6rem;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(255,159,28,0.55), transparent);
}
.card-head {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    margin-bottom: clamp(0.7rem, 2.2vh, 1.25rem);
}
.card-icon {
    display: grid;
    place-items: center;
    width: 36px; height: 36px;
    border-radius: 10px;
    color: #fff;
    background: linear-gradient(135deg, var(--orange), var(--orange-2));
    box-shadow: 0 6px 18px -6px rgba(242,106,27,0.8);
}
.card-icon .q-icon { font-size: 20px; }
.card-title {
    font-family: var(--display);
    font-size: 1.35rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--text);
    line-height: 1.1;
}
.card-sub {
    font-size: 0.78rem;
    color: var(--dim);
    line-height: 1.2;
}

/* ── Form ── */
.form-col { display: flex; flex-direction: column; gap: clamp(0.6rem, 1.8vh, 0.95rem); flex: 1; }
.form-col > .submit-btn { margin-top: auto; }
.row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0.85rem; }
.field { display: flex; flex-direction: column; gap: 0.35rem; min-width: 0; }
.field-label {
    font-size: 0.7rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--muted);
}
.divider {
    height: 1px;
    background: var(--line);
    margin: 0.2rem 0;
}

/* Quasar input overrides */
.dark-input { width: 100%; }
.dark-input .q-field__control {
    background: var(--field) !important;
    border: 1px solid var(--line-strong);
    border-radius: 12px;
    color: var(--text) !important;
    height: 44px !important;
    min-height: 44px !important;
    max-height: 44px !important;
    padding: 0 0.9rem !important;
    transition: border-color .15s ease, box-shadow .15s ease, background .15s ease;
}
.dark-input .q-field__control:hover { border-color: rgba(255,159,28,0.4); }
.dark-input .q-field__control:before,
.dark-input .q-field__control:after { border: none !important; }
.dark-input .q-field__native,
.dark-input .q-field__input,
.dark-input .q-select__dropdown-icon { color: var(--text) !important; }
.dark-input .q-field__native,
.dark-input .q-field__input {
    padding: 0 !important;
    min-height: 0 !important;
    font-size: 0.98rem;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
}
.dark-input .q-field__native::placeholder,
.dark-input .q-field__input::placeholder { color: var(--dim) !important; opacity: 1; }
.dark-input .q-field__control:focus-within {
    border-color: var(--orange) !important;
    background: #21150d !important;
    box-shadow: 0 0 0 4px rgba(242,106,27,0.18);
}
.dark-input .q-field__bottom { display: none !important; min-height: 0 !important; padding: 0 !important; }
.dark-input .q-field__label { display: none !important; }
.dark-input .q-field__marginal { color: var(--dim) !important; height: 44px !important; }
.dark-input .q-field__prepend .q-icon { font-size: 18px; color: var(--dim); }
.dark-input .q-field__control:focus-within .q-field__prepend .q-icon { color: var(--orange-2); }
.dark-input .q-field--dense .q-field__control { height: 44px !important; min-height: 44px !important; }

/* ── Sliders ── */
.slider-field { gap: 0.15rem; }
.slider-head { display: flex; align-items: baseline; justify-content: space-between; }
.slider-value {
    font-family: var(--display);
    font-size: 1.7rem;
    font-weight: 700;
    line-height: 1;
    font-variant-numeric: tabular-nums;
}
.slider-value.pos  { color: var(--orange-2); }
.slider-value.neg  { color: #7cb4ff; }
.slider-value.zero { color: var(--text); }
.slider-desc { font-size: 0.82rem; color: var(--muted); margin-bottom: 0.1rem; }
.slider-row { display: flex; align-items: center; gap: 0.5rem; }
.slider-row .q-slider { flex: 1; }
.nudge {
    color: var(--muted) !important;
    background: var(--field) !important;
    border: 1px solid var(--line-strong);
    width: 30px; height: 30px; min-height: 30px !important;
}
.nudge:hover { color: var(--orange-2) !important; border-color: rgba(255,159,28,0.45); }
.slider-ends {
    display: flex;
    justify-content: space-between;
    font-size: 0.7rem;
    color: var(--dim);
    padding: 0 0.15rem;
}
.slider-row + .slider-ends { padding: 0 38px; }

/* Center-zero track: blue (your team behind) -> neutral -> orange (your team ahead) */
.signed-slider .q-slider__track {
    background: linear-gradient(90deg, #4f7fc0 0%, rgba(255,255,255,0.10) 50%, var(--orange) 100%) !important;
    position: relative;
}
.signed-slider .q-slider__track::after {
    content: '';
    position: absolute;
    left: 50%; top: -5px; bottom: -5px;
    width: 2px;
    transform: translateX(-50%);
    background: rgba(255,255,255,0.35);
    border-radius: 1px;
}
.signed-slider .q-slider__selection { background: transparent !important; }
.q-slider__thumb { color: #fff3e6 !important; }
.q-slider__thumb-shape path { stroke: var(--orange); stroke-width: 3px; }
.q-slider__focus-ring { background: rgba(255,159,28,0.25) !important; }

/* Clock slider */
.clock-slider .q-slider__track { background: rgba(255,255,255,0.10) !important; }
.clock-slider .q-slider__selection {
    background: linear-gradient(90deg, var(--orange-2), var(--orange)) !important;
}
.clock-slider .q-slider__markers { color: rgba(255,255,255,0.18); }

/* ── Period toggle ── */
.period-toggle {
    background: var(--field) !important;
    border: 1px solid var(--line-strong);
    border-radius: 12px !important;
    padding: 3px;
    gap: 3px;
}
.period-toggle .q-btn {
    border-radius: 9px !important;
    min-height: 36px;
    font-family: var(--display);
    font-size: 1.05rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: var(--muted) !important;
    background: transparent !important;
}
.period-toggle .q-btn.bg-primary {
    color: #fff !important;
    background: linear-gradient(135deg, var(--orange), var(--orange-2)) !important;
    box-shadow: 0 6px 16px -6px rgba(242,106,27,0.9);
}

/* ── Scoreboard clock ── */
.scoreboard {
    display: flex;
    align-items: baseline;
    justify-content: center;
    gap: 0.75rem;
    padding: clamp(0.5rem, 1.6vh, 0.9rem) 1rem;
    border-radius: 14px;
    background:
        radial-gradient(240px 60px at 50% 0%, rgba(255,159,28,0.12), transparent 70%),
        #0f0905;
    border: 1px solid var(--line-strong);
    box-shadow: inset 0 2px 10px rgba(0,0,0,0.6);
}
.sb-period {
    font-family: var(--display);
    font-size: 1.3rem;
    font-weight: 700;
    color: var(--orange-2);
    letter-spacing: 0.05em;
}
.sb-time {
    font-family: var(--display);
    font-size: clamp(2.3rem, 6vh, 3.4rem);
    font-weight: 800;
    line-height: 1;
    color: #ffe3c4;
    text-shadow: 0 0 18px rgba(255,159,28,0.45);
    font-variant-numeric: tabular-nums;
    min-width: 4.2ch;
    text-align: center;
}
.sb-sub { font-size: 0.72rem; color: var(--dim); text-transform: uppercase; letter-spacing: 0.1em; }
.nudges { display: flex; flex-wrap: wrap; gap: 0.4rem; justify-content: center; margin-top: 0.35rem; }
.nudge-chip {
    min-height: 28px !important;
    padding: 0 0.6rem !important;
    border-radius: 8px !important;
    font-size: 0.78rem !important;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: var(--muted) !important;
    background: var(--field) !important;
    border: 1px solid var(--line-strong);
}
.nudge-chip:hover { color: var(--orange-2) !important; border-color: rgba(255,159,28,0.45); }

/* ── Button ── */
.submit-btn {
    margin-top: 0.35rem;
    height: 50px;
    width: 100%;
    background: linear-gradient(135deg, var(--orange) 0%, var(--orange-2) 100%) !important;
    color: #fff !important;
    border-radius: 12px !important;
    font-family: var(--display);
    font-size: 1.15rem !important;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase !important;
    box-shadow: 0 12px 28px -10px rgba(242,106,27,0.85), inset 0 1px 0 rgba(255,255,255,0.25);
    transition: transform .12s ease, box-shadow .12s ease, filter .12s ease;
}
.submit-btn:hover {
    transform: translateY(-1px);
    filter: brightness(1.06);
    box-shadow: 0 16px 34px -10px rgba(242,106,27,0.95), inset 0 1px 0 rgba(255,255,255,0.25);
}
.submit-btn:active { transform: translateY(0); }
.submit-btn .q-btn__content { justify-content: center; gap: 0.5rem; }

/* ── Right panel ── */
.right-panel {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    height: 100%;
}

/* Empty state */
.placeholder {
    flex: 1;
    min-height: 260px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 0.9rem;
    padding: 2rem;
    text-align: center;
    border: 1px dashed var(--line-strong);
    border-radius: 20px;
    background:
        radial-gradient(circle at 50% 42%, rgba(242,106,27,0.08), transparent 55%);
}
.placeholder .ball {
    width: 64px; height: 64px;
    border-radius: 50%;
    background:
        radial-gradient(circle at 35% 30%, #ffb15c, #e2620f 55%, #a6400a 100%);
    box-shadow: 0 10px 30px -8px rgba(242,106,27,0.7), inset -4px -6px 10px rgba(0,0,0,0.25);
    position: relative;
    animation: bounce 2.4s ease-in-out infinite;
}
.placeholder .ball::before,
.placeholder .ball::after {
    content: '';
    position: absolute;
    inset: 0;
    border-radius: 50%;
    border: 2.5px solid rgba(50,15,0,0.8);
}
.placeholder .ball::before { clip-path: inset(0 48% 0 48%); }
.placeholder .ball::after  { clip-path: inset(48% 0 48% 0); }
@keyframes bounce {
    0%, 100% { transform: translateY(0); }
    50%      { transform: translateY(-8px); }
}
.placeholder .ph-title {
    font-family: var(--display);
    font-size: 1.3rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: var(--text);
}
.placeholder .ph-sub { color: var(--dim); font-size: 0.9rem; max-width: 300px; }

/* ── Error ── */
.error-box {
    display: flex;
    gap: 0.7rem;
    align-items: flex-start;
    padding: 1rem 1.1rem;
    background: rgba(220,38,38,0.10);
    border: 1px solid rgba(248,113,113,0.35);
    color: #fecaca;
    border-radius: 14px;
    font-size: 0.88rem;
    word-break: break-word;
}
.error-box strong {
    display: block;
    margin-bottom: 0.25rem;
    font-family: var(--display);
    font-size: 1.25rem;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--red);
}
.error-box .err-icon { font-size: 26px; color: var(--red); margin-top: 2px; }
.error-box .err-hint { margin-top: 0.6rem; color: #fde2e2; font-weight: 500; }
.error-box .err-tech { margin-top: 0.6rem; font-size: 0.72rem; color: rgba(254,202,202,0.55); }
.right-panel > div:has(.error-box) { flex: 0 0 auto; }

/* ── Results ── */
.right-panel > div { flex: 1; display: flex; flex-direction: column; }
.results { flex: 1; display: flex; flex-direction: column; gap: 1rem; animation: rise .35s ease-out; }
.results .tiles { flex: 1; }
@keyframes rise {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}
.hero-stat {
    position: relative;
    overflow: hidden;
    padding: 1.5rem 1.6rem;
    border-radius: 20px;
    background:
        radial-gradient(500px 200px at 100% 0%, rgba(255,159,28,0.22), transparent 60%),
        linear-gradient(135deg, #3a1f0e 0%, #26160c 100%);
    border: 1px solid rgba(255,159,28,0.30);
    box-shadow: 0 24px 60px -24px rgba(242,106,27,0.55);
}
.stat-label {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted);
}
.hero-stat .big {
    font-family: var(--display);
    font-size: clamp(3rem, 8.5vh, 5rem);
    font-weight: 800;
    line-height: 1;
    margin: 0.4rem 0 0.35rem;
    font-variant-numeric: tabular-nums;
    background: linear-gradient(180deg, #fff 0%, #ffc58a 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}
.hero-stat .big small {
    font-size: 2.2rem;
    margin-left: 0.15rem;
    color: transparent;
}
.hero-stat .note { font-size: 0.82rem; color: var(--muted); }
.hero-stat .hs-top {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
}
.hero-stat .chip {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    padding: 0.25rem 0.6rem;
    border-radius: 999px;
    color: var(--orange-2);
    background: rgba(0,0,0,0.25);
    border: 1px solid rgba(255,159,28,0.3);
}

.tiles { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
@media (max-width: 480px) { .tiles { grid-template-columns: 1fr; } }
.tile {
    padding: 1.2rem 1.25rem 1.25rem;
    border-radius: 18px;
    background: var(--panel);
    border: 1px solid var(--line);
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
}
.tile .pips { display: flex; align-items: center; gap: 5px; }
.tile .pips .pips-label { font-size: 0.7rem; color: var(--dim); margin-left: 0.35rem; }
.tile .pip {
    width: 18px; height: 6px; border-radius: 3px;
    background: rgba(255,255,255,0.10);
}
.tile .pip.on { background: linear-gradient(90deg, var(--orange), var(--orange-2)); }
.tile .val {
    font-family: var(--display);
    font-size: 2.6rem;
    font-weight: 700;
    line-height: 1;
    color: var(--text);
    font-variant-numeric: tabular-nums;
}
.tile .val small { font-size: 1.4rem; color: var(--muted); margin-left: 0.1rem; }
.tile .meter {
    height: 8px;
    border-radius: 999px;
    background: rgba(255,255,255,0.07);
    overflow: hidden;
}
.tile .meter > div {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--orange), var(--orange-2));
    box-shadow: 0 0 12px rgba(255,159,28,0.6);
}
.tile .hint { font-size: 0.78rem; color: var(--dim); line-height: 1.35; }
.tile.no-go { border-color: rgba(248,113,113,0.35); background: rgba(127,29,29,0.18); }
.tile.no-go .val {
    font-size: 1.45rem;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--red);
    line-height: 1.1;
}
.tile.no-go .meter > div { background: var(--red); box-shadow: none; }

/* Footer */
.foot { text-align: center; font-size: 0.75rem; color: var(--dim); }

/* Quasar select popup */
.q-menu {
    background: var(--panel-solid) !important;
    border: 1px solid var(--line-strong);
    border-radius: 12px !important;
    box-shadow: 0 20px 50px -10px rgba(0,0,0,0.8) !important;
    padding: 4px;
}
.q-item {
    color: var(--text) !important;
    min-height: 38px !important;
    border-radius: 8px;
    font-size: 0.92rem;
}
.q-item--active { color: var(--orange-2) !important; background: rgba(242,106,27,0.12) !important; }
.q-item:hover { background: rgba(242,106,27,0.16) !important; }

/* ── View tabs (Calculator / Heatmap) ── */
.view-tabs {
    align-self: center;
    width: fit-content;
    background: var(--field);
    border: 1px solid var(--line-strong);
    border-radius: 12px;
    padding: 3px;
}
.view-tabs .q-tabs__content { gap: 3px; }
.view-tabs .q-tab {
    border-radius: 9px;
    min-height: 36px;
    padding: 0 1.1rem;
    color: var(--muted) !important;
    font-family: var(--display);
    letter-spacing: 0.06em;
}
.view-tabs .q-tab__label { font-size: 1.05rem; font-weight: 700; text-transform: uppercase; }
.view-tabs .q-tab__icon { font-size: 18px; }
.view-tabs .q-tab--active {
    color: #fff !important;
    background: linear-gradient(135deg, var(--orange), var(--orange-2));
    box-shadow: 0 6px 16px -6px rgba(242,106,27,0.9);
}
.view-tabs .q-tab__indicator { display: none; }
.view-panels, .view-panels .q-panel, .view-panels .q-tab-panel {
    background: transparent !important;
    padding: 0 !important;
    overflow: visible !important;
}
/* Tab panels are flex columns that shrink children to content width. */
.view-panels .q-tab-panel > * { width: 100%; }

/* ── Heatmap tab ── */
.heat-layout {
    display: grid;
    grid-template-columns: minmax(0, 340px) minmax(0, 1fr);
    gap: clamp(0.9rem, 1.6vw, 1.5rem);
    align-items: stretch;
}
@media (max-width: 899px) {
    .heat-layout { grid-template-columns: 1fr; }
}
.heat-title {
    font-family: var(--display);
    font-size: 1.2rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--text);
}
.heat-chart { width: 100%; height: clamp(380px, 56vh, 560px); }
.heat-note { font-size: 0.78rem; color: var(--dim); line-height: 1.45; }
.heat-note b { color: var(--muted); font-weight: 600; }
"""


def _breakeven_tile(title: str, remaining: int, value) -> str:
    """Render one breakeven-confidence tile. Display only."""
    pips = "".join(
        f'<span class="pip{" on" if i < remaining else ""}"></span>' for i in range(2)
    ) + (
        f'<span class="pips-label">{remaining} challenge{"s" if remaining > 1 else ""} remaining</span>'
    )
    if value > 100:
        return f"""
            <div class="tile no-go">
                <div class="stat-label">{title}</div>
                <div class="pips">{pips}</div>
                <div class="val">NOT WORTH A CHALLENGE</div>
                <div class="meter"><div style="width:100%"></div></div>
                <div class="hint">No level of confidence makes this challenge worth it.</div>
            </div>
        """
    width = max(0, min(100, value))
    return f"""
        <div class="tile">
            <div class="stat-label">{title}</div>
            <div class="pips">{pips}</div>
            <div class="val">{value}<small>%</small></div>
            <div class="meter"><div style="width:{width}%"></div></div>
            <div class="hint">Challenge if you're at least this confident the call gets overturned.</div>
        </div>
    """


def _fmt_spread(v: float) -> str:
    return "PK" if v == 0 else f"{v:+.1f}"


def _describe_spread(v: float) -> str:
    if v == 0:
        return "Pick'em: no favorite"
    return f"Your team favored by {abs(v):g}" if v < 0 else f"Your team underdog by {v:g}"


def _describe_margin(v: float) -> str:
    v = int(v)
    if v == 0:
        return "Tied game"
    pts = "pt" if abs(v) == 1 else "pts"
    return f"Your team leading by {v} {pts}" if v > 0 else f"Your team trailing by {-v} {pts}"


def _signed_slider(title, lo, hi, step, value, *, fmt, describe, left, right, on_change,
                   invert=False):
    """Center-zero slider with live readout, nudge buttons and end captions.

    Orange = good for your team, blue = bad, and the good side is always on the
    right. ``invert`` is for values where negative is good (e.g. a negative
    spread = your team favored): it flips the colors and draws the slider
    reversed so negatives sit on the right.
    """

    def tone(v):
        if v == 0:
            return "zero"
        return "pos" if (v > 0) != invert else "neg"

    with ui.element("div").classes("field slider-field"):
        with ui.element("div").classes("slider-head"):
            _field_label(title)
            value_lbl = ui.label(fmt(value)).classes(f"slider-value {tone(value)}")
        desc_lbl = ui.label(describe(value)).classes("slider-desc")
        with ui.element("div").classes("slider-row"):
            left_btn = ui.button(icon="chevron_left", color=None).props("flat round dense").classes("nudge")
            slider = ui.slider(min=lo, max=hi, step=step, value=value).props(
                "track-size=6px thumb-size=20px color=orange" + (" reverse" if invert else "")
            ).classes("signed-slider")
            right_btn = ui.button(icon="chevron_right", color=None).props("flat round dense").classes("nudge")
        with ui.element("div").classes("slider-ends"):
            ui.label(f"◀ {left}")
            ui.label(f"{right} ▶")

    # Buttons move the thumb in the direction they point.
    left_step = step if invert else -step
    left_btn.on_click(lambda: slider.set_value(max(lo, min(hi, slider.value + left_step))))
    right_btn.on_click(lambda: slider.set_value(max(lo, min(hi, slider.value - left_step))))

    def _changed(e):
        v = e.value
        value_lbl.set_text(fmt(v))
        value_lbl.classes(remove="pos neg zero", add=tone(v))
        desc_lbl.set_text(describe(v))
        on_change(v)

    slider.on_value_change(_changed)
    return slider


def _clock(seconds_left: int) -> str:
    return f"{seconds_left // 60}:{seconds_left % 60:02d}"


# Known gaps in data/wpa_challenge_values_sim.parquet that make the API return
# a 500. Used only to explain the error; nothing here changes what's sent.
# Q1 early-game: (seconds remaining in Q1 down to which a limit applies, max |margin|)
_EARLY_LIMITS = [(676, 0), (631, 5), (586, 10), (541, 15)]


def _explain_no_result(period_v, minute_v, second_v, margin_v, ct, period_label):
    """Pick the most likely reason the model has no value for this state."""
    left = minute_v * 60 + second_v
    when = f"{period_label} {_clock(left)}"

    if period_v == 1:
        for floor, max_margin in _EARLY_LIMITS:
            if left >= floor and abs(margin_v) > max_margin:
                allowed = "a tied game" if max_margin == 0 else f"margins up to ±{max_margin}"
                return (
                    "Score margin too large this early",
                    f"The model only covers realistic early-game scores. At {when} that means "
                    f"{allowed}, but the margin is {margin_v:+d}.",
                    "Lower the score margin, or move the clock later. Any margin "
                    "up to ±20 works from 9:00 left in Q1.",
                )

    if period_v == 4 and left == 0 and abs(margin_v) >= 4:
        return (
            "No time left on the clock",
            f"At {when} with a {abs(margin_v)}-point margin the game is decided, so the "
            "model can't calculate a challenge value.",
            "Add at least a second to the clock.",
        )

    return (
        "No result for this game state",
        "The model doesn't have a usable value for this combination of spread, score "
        "margin, game clock and challenge type.",
        "Nudge the score margin or clock slightly, or try another challenge type.",
    )


def _card_head(icon: str, title: str, sub: str) -> str:
    return f"""
        <div class="card-head">
            <div class="card-icon"><i class="q-icon notranslate material-icons">{icon}</i></div>
            <div>
                <div class="card-title">{title}</div>
                <div class="card-sub">{sub}</div>
            </div>
        </div>
    """


def _field_label(text: str) -> None:
    ui.html(f'<span class="field-label">{text}</span>', sanitize=False)


# ── Heatmap tab ─────────────────────────────────────────────────────────────────
# Bright = low breakeven (challenge freely), dark = high breakeven (hold it).
HEATMAP_COLORS = ["#fff1de", "#ffb15c", "#f26a1b", "#a6400a", "#3a1a0a"]
QUARTER_COLUMNS = 16  # 720s per quarter / 45s per column

HEATMAP_TOOLTIP_JS = (
    "p => `<b>${p.data.clock}</b> · ${p.data.ylab}<br>Breakeven confidence: <b>${"
    "p.data.raw >= 100 ? 'never worth it' : Math.round(p.data.raw) + '%'}</b>`"
)


def _game_clock(gt: float) -> str:
    """Seconds elapsed in regulation -> 'Q3 7:45' (time remaining in the quarter)."""
    gt = int(gt)
    left = 720 - gt % 720
    return f"Q{gt // 720 + 1} {left // 60}:{left % 60:02d}"


def _fmt_margin(v: float) -> str:
    return "0" if v == 0 else f"{int(v):+d}"


def _heatmap_panel() -> None:
    """Breakeven-confidence heatmap: game time on x, score margin or spread on y."""
    state = {"ct": "noand1", "remaining": 1, "y_axis": "margin", "spread": 0, "margin": 0}
    pending = {"n": 0}

    with ui.element("div").classes("heat-layout"):

        # ── Controls ──
        with ui.element("div").classes("card"):
            ui.html(_card_head("tune", "Heatmap Setup",
                               "Everything is from your team's perspective"), sanitize=False)
            with ui.element("div").classes("form-col"):
                with ui.element("div").classes("field"):
                    _field_label("Challenge Type")
                    ct_select = ui.select(
                        options={k: CHALLENGE_LABELS[k] for k in CHALLENGE_TYPES},
                        value=state["ct"],
                        on_change=lambda e: _set(ct=e.value),
                    ).classes("dark-input")
                    with ct_select.add_slot("prepend"):
                        ui.icon("gavel")

                with ui.element("div").classes("field"):
                    _field_label("Challenges Remaining")
                    ui.toggle({1: "1 left", 2: "2 left"}, value=1,
                              on_change=lambda e: _set(remaining=e.value)
                              ).props("spread no-caps unelevated").classes("period-toggle")

                with ui.element("div").classes("field"):
                    _field_label("Y-Axis")
                    ui.toggle({"margin": "Score margin", "spread": "Spread"}, value="margin",
                              on_change=lambda e: _on_axis(e.value)
                              ).props("spread no-caps unelevated").classes("period-toggle")

                ui.element("div").classes("divider")

                # The variable not on the y-axis is held at this value.
                with ui.element("div") as spread_box:
                    _signed_slider(
                        "Pregame Spread", -15, 15, 1, 0,
                        fmt=_fmt_spread, describe=_describe_spread,
                        left="Underdog", right="Favored",
                        on_change=lambda v: _set(spread=v), invert=True,
                    )
                with ui.element("div") as margin_box:
                    _signed_slider(
                        "Score Margin", -20, 20, 1, 0,
                        fmt=_fmt_margin, describe=_describe_margin,
                        left="Trailing", right="Leading",
                        on_change=lambda v: _set(margin=v),
                    )
                margin_box.set_visibility(False)

                ui.html(
                    '<div class="heat-note"><b>How to read it:</b> each cell is the confidence '
                    "you'd need that the call gets overturned before using a challenge. "
                    "Brighter means easier to justify; the darkest cells are never worth it.<br><br>"
                    "<b>Blank cells:</b> states the simulation rarely reached (fewer than 50 games), "
                    "and quarter boundaries, where possession resets.</div>",
                    sanitize=False,
                )

        # ── Chart ──
        with ui.element("div").classes("card"):
            title = ui.label("").classes("heat-title")
            error_box = ui.html("", sanitize=False)
            error_box.set_visibility(False)
            chart = ui.echart({
                "backgroundColor": "transparent",
                "textStyle": {"fontFamily": "Inter, system-ui, sans-serif", "color": "#b8977a"},
                "grid": {"left": 70, "right": 16, "top": 12, "bottom": 96},
                "tooltip": {
                    "backgroundColor": "#24170f",
                    "borderColor": "rgba(255,170,110,0.22)",
                    "textStyle": {"color": "#f7ede2", "fontSize": 13},
                    ":formatter": HEATMAP_TOOLTIP_JS,
                },
                "xAxis": {
                    "type": "category", "data": [],
                    "name": "Game clock", "nameLocation": "middle", "nameGap": 30,
                    "axisTick": {"show": False},
                    "axisLine": {"lineStyle": {"color": "rgba(255,170,110,0.22)"}},
                    "axisLabel": {"color": "#b8977a", "interval": QUARTER_COLUMNS - 1,
                                  ":formatter": "v => v.split(' ')[0]"},
                },
                "yAxis": {
                    "type": "category", "data": [],
                    "nameLocation": "middle", "nameGap": 46,
                    "axisTick": {"show": False},
                    "axisLine": {"show": False},
                    "axisLabel": {"color": "#b8977a", "interval": 4},
                },
                "visualMap": {
                    "min": 0, "max": 100, "calculable": False,
                    "orient": "horizontal", "left": "center", "bottom": 0,
                    "itemWidth": 12, "itemHeight": 240,
                    "text": ["100%+ · hold", "challenge · 0%"],
                    "textStyle": {"color": "#b8977a"},
                    "inRange": {"color": HEATMAP_COLORS},
                },
                "series": [{
                    "type": "heatmap", "data": [], "progressive": 0,
                    "itemStyle": {"borderWidth": 0},
                    "emphasis": {"itemStyle": {"borderColor": "#fff", "borderWidth": 1.5}},
                }],
            }).classes("heat-chart")

    def _set(**changes) -> None:
        state.update(changes)
        background_tasks.create(_refresh())

    def _on_axis(axis: str) -> None:
        # Show the slider for whichever variable is held fixed.
        spread_box.set_visibility(axis == "margin")
        margin_box.set_visibility(axis == "spread")
        _set(y_axis=axis)

    def _show_error(title_text: str, body: str) -> None:
        esc = html.escape
        error_box.set_content(
            '<div class="error-box">'
            '<i class="q-icon notranslate material-icons err-icon">error_outline</i>'
            f"<div><strong>{esc(title_text)}</strong><div>{esc(body)}</div></div></div>"
        )
        error_box.set_visibility(True)
        chart.set_visibility(False)

    async def _refresh() -> None:
        # Debounce: slider drags fire many changes; only the last one fetches.
        pending["n"] += 1
        ticket = pending["n"]
        await asyncio.sleep(0.15)
        if ticket != pending["n"]:
            return

        y_is_margin = state["y_axis"] == "margin"
        params = {
            "challenge_type": state["ct"],
            "challenges_remaining": state["remaining"],
            "y_axis": state["y_axis"],
            "fixed": state["spread"] if y_is_margin else state["margin"],
        }
        try:
            async with httpx.AsyncClient() as client:
                res = await client.get(f"{API_URL}/heatmap", params=params, timeout=15)
                res.raise_for_status()
                data = res.json()
        except httpx.RequestError:
            _show_error("Can't reach the calculator API",
                        "Make sure the API server is running (uvicorn src.main:app --port 8000).")
            return
        except httpx.HTTPStatusError as exc:
            _show_error("Heatmap request failed", f"API returned HTTP {exc.response.status_code}.")
            return
        if ticket != pending["n"]:
            return  # a newer request was started while this one was in flight

        clocks = [_game_clock(g) for g in data["x"]]
        if y_is_margin:
            y_labels = [_fmt_margin(v) for v in data["y"]]
            y_desc = [_describe_margin(v) for v in data["y"]]
            y_name = "Score margin"
            held = f"Spread {_fmt_spread(state['spread'])}"
        else:
            y_labels = ["PK" if v == 0 else f"{v:+d}" for v in data["y"]]
            y_desc = [_describe_spread(v) for v in data["y"]]
            y_name = "Pregame spread"
            held = f"Margin {_fmt_margin(state['margin'])}"

        cap = data["cap"]
        points = [
            {"value": [j, i, min(v, cap)], "raw": v, "clock": clocks[j], "ylab": y_desc[i]}
            for i, row in enumerate(data["z"])
            for j, v in enumerate(row)
            if v is not None
        ]

        opts = chart.options
        opts["xAxis"]["data"] = clocks
        opts["yAxis"]["data"] = y_labels
        opts["yAxis"]["name"] = y_name
        # Good-for-you on top: leading margins, and favored (negative) spreads.
        opts["yAxis"]["inverse"] = not y_is_margin
        opts["series"][0]["data"] = points
        chart.update()

        remaining = state["remaining"]
        title.set_text(
            f"{CHALLENGE_LABELS[state['ct']]} · {remaining} challenge{'s' if remaining > 1 else ''} left · {held}"
        )
        error_box.set_visibility(False)
        chart.set_visibility(True)

    ui.timer(0.1, lambda: background_tasks.create(_refresh()), once=True)


# ── Build the page ──────────────────────────────────────────────────────────────
@ui.page("/")
def index():
    # Inject custom CSS
    ui.add_css(CUSTOM_CSS)
    ui.colors(primary="#f26a1b")

    # Reactive state
    spread = {"value": 0.0}
    period = {"value": 1}
    minute = {"value": 12}
    second = {"value": 0}
    score_margin = {"value": 0}
    challenge_type = {"value": CHALLENGE_TYPES[0]}

    # Containers we'll update
    result_container = None
    error_container = None
    placeholder_container = None

    async def compute():
        nonlocal result_container, error_container, placeholder_container
        # Clear previous
        results_panel.clear()
        submit_btn.props("loading")

        try:
            payload = {
                "spread": float(spread["value"] or 0),
                "period": int(period["value"] or 1),
                "minute": int(minute["value"] or 0),
                "second": int(second['value'] or 0),
                "score_margin": int(score_margin["value"] or 0),
                "challenge_type": challenge_type["value"],
            }

            async with httpx.AsyncClient() as client:
                res = await client.post(f"{API_URL}/challenge", json=payload)
                res.raise_for_status()
                data = res.json()

            label = CHALLENGE_LABELS.get(payload["challenge_type"], payload["challenge_type"])
            with results_panel:
                ui.html(f"""
                    <div class="results">
                        <div class="hero-stat">
                            <div class="hs-top">
                                <div class="stat-label">Value of Successful Challenge</div>
                                <span class="chip">{label}</span>
                            </div>
                            <div class="big">{data["wpa"]}<small>%</small></div>
                            <div class="note">Win probability gained if the call is overturned.</div>
                        </div>
                        <div class="tiles">
                            {_breakeven_tile("Breakeven Confidence", 1, data["breakeven_save1"])}
                            {_breakeven_tile("Breakeven Confidence", 2, data["breakeven_save2"])}
                        </div>
                    </div>
                """, sanitize=False)

        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            if code >= 500:
                title, body, hint = _explain_no_result(
                    int(period["value"] or 1), int(minute["value"] or 0),
                    int(second["value"] or 0), int(score_margin["value"] or 0),
                    challenge_type["value"], clock_period.text,
                )
                _show_error(title, body, hint, f"API returned HTTP {code}")
            elif code == 422:
                try:
                    details = "; ".join(d.get("msg", "") for d in exc.response.json().get("detail", []))
                except Exception:
                    details = exc.response.text
                _show_error(
                    "Invalid game state",
                    "The API rejected one of the inputs.",
                    details or "Check the inputs and try again.",
                    "API returned HTTP 422",
                )
            else:
                _show_error("Request failed", "The API returned an unexpected response.",
                            "Try again in a moment.", f"API returned HTTP {code}")
        except httpx.RequestError:
            _show_error(
                "Can't reach the calculator API",
                f"No response from {API_URL}.",
                "Make sure the API server is running (uvicorn src.main:app --port 8000).",
                None,
            )
        except Exception as exc:
            _show_error("Something went wrong", str(exc), None, None)
        finally:
            submit_btn.props(remove="loading")

    def _show_error(title, body, hint, tech):
        esc = html.escape
        with results_panel:
            ui.html(
                '<div class="error-box">'
                '<i class="q-icon notranslate material-icons err-icon">error_outline</i>'
                '<div>'
                f'<strong>{esc(title)}</strong>'
                f'<div>{esc(body)}</div>'
                + (f'<div class="err-hint">{esc(hint)}</div>' if hint else '')
                + (f'<div class="err-tech">{esc(tech)}</div>' if tech else '')
                + '</div></div>',
                sanitize=False,
            )

    # ── UI tree ──
    with ui.element("div").classes("page"):

        # Header
        ui.html("""
            <div class="hero">
                <span class="hero-badge"><span class="dot"></span>Coach's Challenge Model</span>
                <h1>NBA Challenge <span>Calculator</span></h1>
                <p>See what a successful challenge is worth and how confident you need to be before calling one.</p>
            </div>
        """, sanitize=False)

        # View tabs: the calculator, and heatmaps of breakeven confidence
        with ui.tabs().props("no-caps dense inline-label").classes("view-tabs") as tabs:
            calc_tab = ui.tab("calculator", label="Calculator", icon="bolt")
            heat_tab = ui.tab("heatmap", label="Heatmap", icon="grid_on")

        with ui.tab_panels(tabs, value=calc_tab, animated=False).classes("view-panels"):
            with ui.tab_panel(calc_tab):
                with ui.element("div").classes("layout"):

                    # ── Column 1: situation ──
                    with ui.element("div").classes("card"):
                        ui.html(_card_head("sports_basketball", "Game Situation",
                                           "Everything is from your team's perspective"), sanitize=False)

                        with ui.element("div").classes("form-col"):
                            # Spread
                            _signed_slider(
                                "Pregame Spread", -15, 15, 0.5, 0.0,
                                fmt=_fmt_spread, describe=_describe_spread,
                                left="Underdog", right="Favored",
                                on_change=lambda v: spread.update({"value": v}), invert=True,
                            )

                            # Score margin
                            _signed_slider(
                                "Score Margin", -20, 20, 1, 0,
                                fmt=lambda v: "0" if v == 0 else f"{int(v):+d}", describe=_describe_margin,
                                left="Trailing", right="Leading",
                                on_change=lambda v: score_margin.update({"value": v}),
                            )

                            ui.element("div").classes("divider")

                            # Challenge Type
                            with ui.element("div").classes("field"):
                                _field_label("Challenge Type")
                                challenge_select = ui.select(
                                    options={k: CHALLENGE_LABELS[k] for k in CHALLENGE_TYPES},
                                    value=CHALLENGE_TYPES[0],
                                ).classes("dark-input")
                                with challenge_select.add_slot("prepend"):
                                    ui.icon("gavel")
                                challenge_select.on(
                                    "update:model-value",
                                    lambda e: challenge_type.update({"value": challenge_select.value}),
                                )

                    # ── Column 2: game clock + submit ──
                    with ui.element("div").classes("card"):
                        ui.html(_card_head("timer", "Game Clock", "Quarter and time remaining"),
                                sanitize=False)

                        with ui.element("div").classes("form-col"):
                            period_toggle = ui.toggle(
                                {1: "Q1", 2: "Q2", 3: "Q3", 4: "Q4", OT_KEY: "OT"}, value=1,
                            ).props("spread no-caps unelevated").classes("period-toggle")

                            with ui.element("div").classes("scoreboard"):
                                clock_period = ui.label("Q1").classes("sb-period")
                                clock_time = ui.label("12:00").classes("sb-time")
                                ui.label("remaining").classes("sb-sub")

                            with ui.element("div").classes("field"):
                                clock_slider = ui.slider(min=0, max=720, step=1, value=720).props(
                                    "reverse markers=60 track-size=6px thumb-size=20px color=orange"
                                ).classes("clock-slider")

                                with ui.element("div").classes("slider-ends"):
                                    clock_start_lbl = ui.label("12:00 · start of quarter")
                                    ui.label("0:00 · end of period")

                            with ui.element("div").classes("nudges"):
                                for delta, text in ((-60, "−1:00"), (-10, "−10s"), (-1, "−1s"),
                                                    (1, "+1s"), (10, "+10s"), (60, "+1:00")):
                                    ui.button(
                                        text, color=None,
                                        on_click=lambda d=delta: clock_slider.set_value(
                                            max(0, min(clock_max["value"], int(clock_slider.value) + d))
                                        ),
                                    ).props("flat dense no-caps").classes("nudge-chip")

                            clock_max = {"value": 720}

                            def _on_clock(e):
                                remaining = int(e.value)
                                minute.update({"value": remaining // 60})
                                second.update({"value": remaining % 60})
                                clock_time.set_text(f"{remaining // 60}:{remaining % 60:02d}")

                            def _on_period(e):
                                is_ot = e.value == OT_KEY
                                # OT is sent to the API as the 4th quarter (period 4) with
                                # the same time remaining; it just has a 5:00 clock.
                                period.update({"value": 4 if is_ot else e.value})
                                clock_period.set_text("OT" if is_ot else f"Q{e.value}")
                                new_max = OT_SECONDS if is_ot else 720
                                clock_max["value"] = new_max
                                clock_slider._props["max"] = new_max
                                clock_slider.update()
                                clock_start_lbl.set_text(
                                    "5:00 · start of OT" if is_ot else "12:00 · start of quarter"
                                )
                                if clock_slider.value > new_max:
                                    clock_slider.set_value(new_max)

                            clock_slider.on_value_change(_on_clock)
                            period_toggle.on_value_change(_on_period)

                            # Submit
                            submit_btn = ui.button("Get Challenge Value", icon="bolt", color=None,
                                                   on_click=compute).props("unelevated").classes("submit-btn")

                    # ── Column 3: results ──
                    results_panel = ui.element("div").classes("right-panel")
                    with results_panel:
                        ui.html("""
                            <div class="placeholder">
                                <div class="ball"></div>
                                <div class="ph-title">Awaiting Game State</div>
                                <div class="ph-sub">Set the situation and clock, then hit Get Challenge Value</div>
                            </div>
                        """, sanitize=False)

            with ui.tab_panel(heat_tab):
                _heatmap_panel()

        ui.html('<div class="foot">Values from simulated win-probability model · results are estimates</div>',
                sanitize=False)


# ── Entry point ─────────────────────────────────────────────────────────────────
if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="NBA Challenge Calculator", port=8001)
