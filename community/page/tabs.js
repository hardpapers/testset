/* The tabs of a paper, one for each group of parts, and the chips of the parts in a group. Used by the page that shows a paper and by the page that checks it.
   Nothing here knows the state of a page: the page hands over what to show. The colours of the groups are --g-<key> in colours.css; without them the signs take the colour of the words.
   TABS.tabs(box, [{key, name, done, all, over, note, faint, sign, tip}], {now, open})   box: a <nav>; open(key); note: words in place of "3 of 10"; faint: nothing of it in this paper (can: it opens all the same); sign: an element beside the name; count: how many cards it holds
   TABS.chips([{key, name, done, all, over, note}], {now, open, label})                    gives a <nav>
   TABS.address({part, page})  "part=figures&page=7"      TABS.place("#part=figures&page=7")  {part, page}, or null if it is another address */
if (typeof T === "undefined" && typeof require !== "undefined") globalThis.T = require("./say.js"); // for the tests, without a page
const TABS = (() => {
  const GROUPS = [
    { key: "paper", name: T("About the paper"), types: ["metadata", "author", "affiliation"], icon: "M7 3h10a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM8.500 7h7M12 10.700a1.700 1.700 0 1 0 0 3.400 1.700 1.700 0 0 0 0-3.400M8.700 18c.6-2.200 6-2.200 6.600 0" },
    { key: "structure", name: T("Structure"), types: ["heading", "note", "pagelabel"], own: true, icon: "M2 3h1v1H2zM4 3h10v1H4zM4 6h1v1H4zM6 6h8v1H6zM4 9h1v1H4zM6 9h8v1H6zM2 12h1v1H2zM4 12h10v1H4z" },
    { key: "figures", name: T("Figures"), types: ["figure", "caption", "link"], own: true, icon: "M2 3h12v10H2zM3 4v8h10V4zM5 5h2v2H5zM4 11l2-2 1 1 3-3 2 2v2z" },
    { key: "tables", name: T("Tables"), types: ["table-place", "table"], own: true, icon: "M2 3h12v10H2zM3 4v2h3V4zM7 4v2h3V4zM11 4v2h2V4zM3 7v2h3V7zM7 7v2h3V7zM11 7v2h2V7zM3 10v2h3v-2zM7 10v2h3v-2zM11 10v2h2v-2z" },
    { key: "equations", name: T("Equations"), types: ["equation"], own: true, icon: "M4 3h8v3h-1V4H6l3.5 4L6 12h5v-2h1v3H4v-1l3.8-4L4 4z" },
    { key: "references", name: T("References"), types: ["ref", "fields", "citation"], icon: "M9 5h12M9 12h12M9 19h12M3.5 5h1M3.5 12h1M3.5 19h1" }];
  const ALL = { key: "all", name: T("All"), types: [], icon: "M4 4h6.500v6.500H4zM13.500 4H20v6.500h-6.500zM4 13.500h6.500V20H4zM13.500 13.500H20V20h-6.500z" };
  const OWN = new Set(GROUPS.filter(g => g.own).map(g => g.key)); // signs drawn on 16 px and filled
  const icons = Object.fromEntries([ALL, ...GROUPS].map(g => [g.key, g.icon]));
  const svg = (tag, props, ...kids) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [k, v] of Object.entries(props)) e.setAttribute(k, v); e.append(...kids); return e; };
  const html = (tag, props, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (v != null && v !== false) e.setAttribute(k, v === true ? "" : v); e.append(...kids.filter(x => x != null && x !== "")); return e; };
  const words = g => g.note != null ? g.note : T("{1} of {2}", g.done, g.all);
  const icon = key => { const s = svg("svg", { class: "icon", viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { d: icons[key] || "", ...(OWN.has(key) ? { transform: "scale(1.5)", fill: "currentColor", stroke: "none", "fill-rule": "evenodd" } : {}) })); s.style.color = `var(--g-${key}, currentColor)`; return s; };
  const tick = () => svg("svg", { class: "icon tick", viewBox: "0 0 24 24", role: "img", "aria-label": T("All done") }, svg("path", { d: "M4.500 12.500l5 5L19.500 7" }));
  /* How much is done: words, a line that fills under the name, and a tick when all of it is. */
  function tabs(box, list, { now, open }) {
    const at = box.contains(document.activeElement) ? [...box.children].indexOf(document.activeElement) : -1, x = box.scrollLeft;
    box.classList.add("parttabs");
    box.replaceChildren(...list.map(g => {
      const b = html("button", { type: "button", "data-part": g.key, "aria-current": g.key === now ? "true" : null, class: `k-${g.key}${g.faint ? " faint" : ""}`, disabled: !!g.faint && !g.can, title: g.tip },
        icon(g.key), html("span", {}, g.name, g.count ? html("b", { class: "n" }, String(g.count)) : null, g.sign, g.over ? tick() : null, html("small", {}, g.faint && g.note == null ? T("None printed") : words(g))), g.faint || g.all == null ? null : html("i", { class: "fill", style: `width:${g.over ? 100 : g.done ? Math.max(2, Math.min(97, 100 * g.done / g.all)) : 0}%` }));
      b.addEventListener("click", () => open(g.key)); return b;
    }));
    box.scrollLeft = x; if (at >= 0 && box.children[at]) box.children[at].focus({ preventScroll: true });
    const on = box.querySelector("[aria-current]"); if (on && (on.offsetLeft < box.scrollLeft || on.offsetLeft + on.offsetWidth > box.scrollLeft + box.clientWidth)) box.scrollLeft = on.offsetLeft - 8;
  }
  function chips(list, { now, open, label }) {
    return html("nav", { class: "kinds", "aria-label": label }, ...list.map(g => { const b = html("button", { type: "button", "data-part": g.key, "aria-current": g.key === now ? "true" : null }, g.name, html("small", {}, g.over ? "✓" : words(g))); b.addEventListener("click", () => open(g.key)); return b; }));
  }
  const address = ({ part, page }) => `part=${part}` + (page ? `&page=${page}` : "");
  const place = hash => { const m = /^#?part=([a-z]{2,12})(?:&page=(\d{1,4}))?$/.exec(hash || ""); return m && icons[m[1]] ? { part: m[1], page: m[2] ? Number(m[2]) : null } : null; };
  return { GROUPS, ALL, icon, tabs, chips, address, place };
})();
