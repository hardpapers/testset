/* A line between two panes that can be dragged: mouse, finger, arrow keys (Home or a double click: the usual width). One copy for all pages.
   box is a grid whose columns use var(--split), the share of the left pane, for example
     grid-template-columns: minmax(320px, calc((100% - 10px) * var(--split, .55))) 10px minmax(320px, 1fr); gap: 0
   more: {usual: .55, narrow: "(max-width: 820px)", stacked: false, scroller: element whose place is kept while its width changes, after: function}
   stacked: on a narrow window the panes stand one under the other and var(--splitv) is the share of the upper one; without it the line is not there. */
function divider(box, left, right, key, more = {}) {
  const { usual = .55, usualv = .32, narrow = "(max-width: 820px)", stacked = false, scroller = null, after = () => {} } = more, low = matchMedia(narrow);
  if (!document.getElementById("divider-style")) { const s = document.createElement("style"); s.id = "divider-style"; s.textContent = `
.divider { position: relative; align-self: stretch; cursor: col-resize; touch-action: none; background: linear-gradient(90deg, transparent 4px, var(--line) 4px 6px, transparent 6px); }
.divider::before { content: ""; position: absolute; left: 1px; top: calc(50% - 24px); width: 8px; height: 48px; border-radius: 4px; background: var(--soft); }
.divider::after { content: ""; position: absolute; left: 4px; top: calc(50% - 12px); width: 2px; height: 24px; background: repeating-linear-gradient(var(--card, var(--panel)) 0 2px, transparent 2px 5.500px); }
.divider:hover::before, .divider:focus-visible::before, .divider.on::before { background: var(--main, var(--go)); } .divider:hover, .divider.on { background: linear-gradient(90deg, transparent 4px, var(--main, var(--go)) 4px 6px, transparent 6px); } .divider:focus-visible { outline: 2px solid var(--main, var(--go)); outline-offset: -1px; }
.divider.flat { cursor: row-resize; flex: 0 0 18px; background: linear-gradient(transparent 8px, var(--line) 8px 10px, transparent 10px); } .divider.flat::before { left: calc(50% - 24px); top: 5px; width: 48px; height: 8px; } .divider.flat::after { left: calc(50% - 12px); top: 8px; width: 24px; height: 2px; background: repeating-linear-gradient(90deg, var(--card, var(--panel)) 0 2px, transparent 2px 5.500px); }
.pulling { user-select: none; cursor: col-resize; }`; document.head.append(s); }
  const bar = document.createElement("div"); bar.className = "divider"; bar.tabIndex = 0;
  for (const [k, v] of [["role", "separator"], ["aria-label", T("Share of the two sides. Arrow keys move it, Home puts it back")], ["title", T("Drag to change the width. Double click: the usual width")], ["aria-valuemin", 10], ["aria-valuemax", 90]]) bar.setAttribute(k, v);
  left.after(bar);
  let at = {}; try { const old = JSON.parse(localStorage.getItem(key)); for (const k of ["w", "h"]) if (old && old[k] > .05 && old[k] < .95) at[k] = old[k]; } catch { /* the usual width */ }
  const name = () => low.matches ? "h" : "w", area = () => { const a = left.getBoundingClientRect(), b = right.getBoundingClientRect(); return low.matches ? [a.top, b.bottom] : [a.left, b.right]; };
  const show = () => { const flat = low.matches; bar.hidden = flat && !stacked; bar.classList.toggle("flat", flat); for (const [k, v] of [["w", "--split"], ["h", "--splitv"]]) if (at[k]) box.style.setProperty(v, at[k]); else box.style.removeProperty(v); bar.setAttribute("aria-orientation", flat ? "horizontal" : "vertical"); bar.setAttribute("aria-valuenow", Math.round(100 * (at[name()] || (flat ? usualv : usual)))); };
  const put = v => { const [a, b] = area(), least = Math.min(.45, (low.matches ? 120 : 320) / (b - a)); at[name()] = Math.round(1000 * Math.max(least, Math.min(1 - least, v))) / 1000; show(); }, back = () => { delete at[name()]; show(); };
  const save = () => { try { if (Object.keys(at).length) localStorage.setItem(key, JSON.stringify(at)); else localStorage.removeItem(key); } catch { /* for this page only */ } after(); };
  let held = null; const keep = f => { if (!scroller) return f(); const x = held ?? scroller.scrollTop / (scroller.scrollHeight || 1); f(); scroller.scrollTop = x * scroller.scrollHeight; };
  bar.addEventListener("pointerdown", e => { if (e.button) return; e.preventDefault(); bar.setPointerCapture(e.pointerId); bar.classList.add("on"); document.body.classList.add("pulling"); if (scroller) held = scroller.scrollTop / (scroller.scrollHeight || 1); });
  bar.addEventListener("pointermove", e => { if (!bar.classList.contains("on")) return; const [a, b] = area(); keep(() => put(((low.matches ? e.clientY : e.clientX) - a) / (b - a))); });
  const end = () => { if (!bar.classList.contains("on")) return; bar.classList.remove("on"); document.body.classList.remove("pulling"); held = null; save(); };
  bar.addEventListener("pointerup", end); bar.addEventListener("pointercancel", end); bar.addEventListener("dblclick", () => { keep(back); save(); });
  bar.addEventListener("keydown", e => { const d = { ArrowLeft: -.02, ArrowUp: -.02, ArrowRight: .02, ArrowDown: .02 }[e.key]; if (!d && e.key !== "Home") return; e.preventDefault(); e.stopPropagation(); keep(() => d ? put((at[name()] || (low.matches ? usualv : usual)) + d) : back()); save(); });
  low.addEventListener("change", show); show(); return bar;
}
