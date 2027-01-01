/* The way between reading a paper and checking it: nobody has to find a thing again. Used by the page that shows a paper and by the page that checks it.
   An address of a place: #part=references&item=exa005-ref-0007&at=8:0.350   part: a tab ("all": every part); item: what is chosen; only: just the things of one page are listed (a number, or "here": the page one sees); at: page 8 stands with this share of it above the edge of the pane; &fix: the answer is opened to be corrected.
   WAY.write(place) -> "#..."    WAY.read("#...") -> place, or null if it is an older kind of address
   WAY.height(pane)  -> "8:0.350"    WAY.go(pane, "8:0.350")    pane: what scrolls; its pages are .sheet, in order, with data-page */
const WAY = (() => {
  const SHAPE = /^#?part=([a-z]+)(?:&item=([a-z]{2,8}\d{2,5}-[a-z]{2,5}-\d{3,5}))?(?:&only=(here|\d{1,4}))?(?:&at=(\d{1,4}:\d\.\d{3}))?(&fix)?$/;
  const write = p => `#part=${p.part}${p.item ? `&item=${p.item}` : ""}${p.only ? `&only=${p.only}` : ""}${p.at ? `&at=${p.at}` : ""}${p.fix ? "&fix" : ""}`;
  function read(h) { const m = SHAPE.exec(h || ""); return m && (m[2] || m[3] || m[4]) ? { part: m[1], item: m[2] || null, only: m[3] === "here" ? "here" : Number(m[3]) || null, at: m[4] || null, fix: !!m[5] } : null; }
  const sheets = pane => [...pane.querySelectorAll(".sheet")], number = s => Number(s.dataset.page || s.id.replace(/\D/g, ""));
  function height(pane) {
    const top = pane.getBoundingClientRect().top; for (const s of sheets(pane)) { const b = s.getBoundingClientRect(); if (b.height && b.bottom > top + 1) return `${number(s)}:${Math.max(0, Math.min(.999, (top - b.top) / b.height)).toFixed(3)}`; } return null;
  }
  function go(pane, at) { const [page, part] = (at || "").split(":").map(Number), s = page && sheets(pane).find(s => number(s) === page); if (!s) return false; const b = s.getBoundingClientRect(); pane.scrollTo({ top: pane.scrollTop + b.top + part * b.height - pane.getBoundingClientRect().top, behavior: "instant" }); return true; }
  return { write, read, height, go };
})();
if (typeof module !== "undefined") module.exports = WAY;
