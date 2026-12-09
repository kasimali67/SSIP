"""Audit and screenshot docs/design/mockup.html (direction A).

Usage (from repo root): backend/.venv/Scripts/python docs/design/check_mockup.py . --big
Checks text contrast (WCAG AA), horizontal overflow and clipping inside the 390px phones,
tap targets under 48px, font loading and icon rendering; writes PNGs to docs/screenshots/mockup/.
"""
import json, sys, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(sys.argv[1]).resolve()
OUT = ROOT / "docs" / "screenshots" / "mockup"
OUT.mkdir(parents=True, exist_ok=True)
URL = (ROOT / "docs" / "design" / "mockup.html").as_uri()
NAMES = ["1-language", "2-landing", "3-upload-camera", "4-chat-answer", "5-checklist"]

AUDIT_JS = r"""
() => {
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
  const lum = ({r,g,b}) => { const f = v => { v/=255; return v<=0.03928? v/12.92 : Math.pow((v+0.055)/1.055,2.4); }; return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b); };
  const blend = (top, under) => ({ r: top.r*top.a+under.r*(1-top.a), g: top.g*top.a+under.g*(1-top.a), b: top.b*top.a+under.b*(1-top.a), a: 1 });
  const bgOf = el => { const stack = []; for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const c = parse(getComputedStyle(n).backgroundColor); if (c && c.a > 0) { stack.push(c); if (c.a >= 1) break; } } let base = {r:255,g:255,b:255,a:1}; for (let i = stack.length-1; i >= 0; i--) base = blend(stack[i], base); return base; };
  const ratio = (a,b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05); };
  const fails = []; const seen = new Set();
  document.querySelectorAll(".phone *, .desk *").forEach(el => {
    if (el.closest("svg") || el.closest('[aria-hidden="true"]')) return;
    const txt = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join("");
    if (!txt) return;
    const cs = getComputedStyle(el); const fg = parse(cs.color); const bg = bgOf(el);
    const size = parseFloat(cs.fontSize), weight = parseInt(cs.fontWeight);
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const r = ratio(blend(fg, bg), bg); const need = large ? 3 : 4.5;
    const key = txt.slice(0,30) + cs.color;
    if (r < need && !seen.has(key)) { seen.add(key); fails.push({text: txt.slice(0,40), ratio: +r.toFixed(2), need, color: cs.color}); }
  });
  let minRatio = 99; document.querySelectorAll(".phone *, .desk *").forEach(el => { if (el.closest("svg") || el.closest('[aria-hidden="true"]')) return; const t=[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join(""); if(!t) return; const cs=getComputedStyle(el); const bg=bgOf(el); const r=ratio(blend(parse(cs.color),bg),bg); if (r<minRatio) minRatio=r; });

  const overflow = [];
  document.querySelectorAll(".phone").forEach((ph, i) => {
    const pr = ph.getBoundingClientRect();
    const c = ph.querySelector(".content"); if (c && c.scrollWidth > c.clientWidth + 1) overflow.push({phone: i+1, what: "content scrollWidth", sw: c.scrollWidth, cw: c.clientWidth});
    ph.querySelectorAll("*").forEach(el => { const r = el.getBoundingClientRect(); if (r.width === 0) return; if (r.right > pr.right + 0.5 || r.left < pr.left - 0.5) overflow.push({phone: i+1, el: el.tagName + "." + el.className, text: (el.textContent||"").trim().slice(0,30), over: Math.round(r.right - pr.right)}); });
    ph.querySelectorAll("*").forEach(el => { const cs = getComputedStyle(el); if (cs.whiteSpace === "nowrap" && el.scrollWidth > el.clientWidth + 1) overflow.push({phone: i+1, clipped: (el.textContent||"").trim().slice(0,30)}); });
  });

  const small = [];
  document.querySelectorAll(".phone button").forEach(b => { const r = b.getBoundingClientRect(); if (r.height < 48 || r.width < 48) small.push({text: (b.textContent||b.getAttribute("aria-label")||"").trim().slice(0,24), w: Math.round(r.width), h: Math.round(r.height)}); });

  const guFont = document.fonts.check('18px "Mukta Vaani"', "ગુજરાતી");
  const hiFont = document.fonts.check('18px "Mukta"', "हिन्दी");
  const faces = [...document.fonts].filter(f => f.status === "loaded").map(f => f.family + " " + f.weight);
  const iconsLeft = document.querySelectorAll("i[data-lucide]").length;
  const icons = document.querySelectorAll("svg.lucide").length;
  return {dir: document.body.dataset.dir, size: document.documentElement.dataset.size, contrastFails: fails, minContrast: +minRatio.toFixed(2), overflow, smallTargets: small, guFont, hiFont, loadedFaces: [...new Set(faces)].length, iconsRendered: icons, iconsUnrendered: iconsLeft};
}
"""

results = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for d in ["A"]:
        ctx = b.new_context(viewport={"width": 2280, "height": 1000}, device_scale_factor=1, reduced_motion="reduce")
        pg = ctx.new_page()
        pg.goto(f"{URL}?dir={d}", wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(400)
        results[d] = pg.evaluate(AUDIT_JS)
        pg.screenshot(path=str(OUT / f"mockup-{d}-overview.png"), full_page=True)
        ctx.close()

        ctx = b.new_context(viewport={"width": 2280, "height": 1000}, device_scale_factor=2, reduced_motion="reduce")
        pg = ctx.new_page()
        pg.goto(f"{URL}?dir={d}", wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(400)
        pg.add_style_tag(content=".toolbar{position:static}")
        for i, ph in enumerate(pg.query_selector_all(".row .phone")):
            ph.screenshot(path=str(OUT / f"mockup-{d}-phone-{NAMES[i]}-390.png"))
        pg.query_selector(".desk").screenshot(path=str(OUT / f"mockup-{d}-desktop-landing-1440.png"))
        ctx.close()
    # largest text size, direction A, to catch layout breaks
    ctx = b.new_context(viewport={"width": 2280, "height": 1000}, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.goto(f"{URL}?dir=A&size=2", wait_until="networkidle")
    pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
    results["A-size2"] = pg.evaluate(AUDIT_JS)
    if "--big" in sys.argv:
        pg.screenshot(path=str(OUT / "mockup-A-textsize-A++-overview.png"), full_page=True)
    b.close()
print(json.dumps(results, ensure_ascii=False, indent=1))
