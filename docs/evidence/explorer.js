const $ = (id) => document.getElementById(id);
const ns = "http://www.w3.org/2000/svg";
const c = (k) => getComputedStyle(document.body).getPropertyValue(k).trim();
function el(tag, attrs, text) {
  const n = document.createElementNS(ns, tag);
  for (const [key, value] of Object.entries(attrs)) n.setAttribute(key, value);
  if (text !== undefined) n.textContent = text;
  return n;
}
function graphic(height) {
  const width = Math.max(245, Math.min(920, $("plot").clientWidth));
  const svg = el("svg", {
    class: "graphic",
    viewBox: `0 0 ${width} ${height}`,
    role: "img",
    "aria-label": $("plot-title").textContent,
  });
  $("plot").replaceChildren(svg);
  return [svg, width];
}
function line(svg, x1, y1, x2, y2, stroke, width = 1, dash = "") {
  svg.append(
    el("line", {
      x1,
      y1,
      x2,
      y2,
      stroke,
      "stroke-width": width,
      "stroke-dasharray": dash,
    }),
  );
}
function label(
  svg,
  x,
  y,
  text,
  anchor = "start",
  color = c("--ink"),
  size = 13,
) {
  svg.append(
    el(
      "text",
      {
        x,
        y,
        "text-anchor": anchor,
        fill: color,
        "font-size": size,
        "font-family": "system-ui,sans-serif",
      },
      text,
    ),
  );
}
function dot(svg, x, y, r, fill) {
  svg.append(el("circle", { cx: x, cy: y, r, fill }));
}
const fixed = (n, d = 2) => Number(n).toFixed(d);
const signed = (n) => (Number(n) > 0 ? "+" + fixed(n) : fixed(n));
function table(heads, rows) {
  const tbl = document.createElement("table");
  const h = tbl.createTHead().insertRow();
  for (const s of heads) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = s;
    h.append(th);
  }
  const b = tbl.createTBody();
  for (const row of rows) {
    const tr = b.insertRow();
    for (const s of row) tr.insertCell().textContent = s;
  }
  $("numbers").replaceChildren(tbl);
}
function parse(text) {
  const [head, ...rest] = text.trim().split(/\r?\n/);
  const ks = head.split(",");
  return rest.map((row) =>
    Object.fromEntries(row.split(",").map((val, i) => [ks[i], val])),
  );
}
function render(rows) {
  const [s, w] = graphic(253),
    left = 48,
    right = w - 24;
  const los = rows.map((r) => +r.lower_gap_pp),
    his = rows.map((r) => +r.upper_gap_pp);
  const mn = Math.floor(Math.min(0, ...los)),
    mx = Math.ceil(Math.max(0, ...his));
  const x = (d) => left + ((d - mn) / (mx - mn)) * (right - left);
  line(s, x(0), 16, x(0), 226, c("--ink"), 1, "3 3");
  rows.forEach((r, i) => {
    let y = 20 + 36 * i;
    label(s, 34, y + 4, "±" + r.share_tolerance_pp, "end");
    line(s, x(los[i]), y, x(his[i]), y, c("--accent"), 4);
    dot(s, x(los[i]), y, 3, c("--accent"));
    dot(s, x(his[i]), y, 3, c("--accent"));
  });
  label(s, left, 247, mn + " pp");
  label(s, right, 247, mx + " pp", "end");
  table(
    ["Tolerance per airline", "Min. gap (pp)", "Max. gap (pp)"],
    rows.map((r) => [
      "±" + r.share_tolerance_pp + " pp",
      signed(r.lower_gap_pp),
      signed(r.upper_gap_pp),
    ]),
  );
  const at = rows.find((r) => r.direction === "depends");
  $("take").textContent = at
    ? `At a 50/50 mix, the first airline’s on-time gap is ${signed(rows[0].lower_gap_pp)} pp. The first tested tolerance that allows the ranking to reverse is ±${at.share_tolerance_pp} pp per airline.`
    : `The second carrier leads throughout the tested range, including independently chosen airport shares from 0% to 100%.`;
}
let all;
function refresh() {
  if (!all) return;
  render(
    all.filter((row) =>
      [...document.querySelectorAll("select[data-field]")].every(
        (sel) => row[sel.dataset.field] === sel.value,
      ),
    ),
  );
}
async function start() {
  try {
    const response = await fetch("mix-tolerance.csv");
    if (!response.ok) throw Error(response.status);
    all = parse(await response.text());
    refresh();
    document
      .querySelectorAll("select[data-field]")
      .forEach((s) => s.addEventListener("change", refresh));
    let width = $("plot").clientWidth;
    new ResizeObserver(() => {
      if (width !== $("plot").clientWidth) {
        width = $("plot").clientWidth;
        refresh();
      }
    }).observe($("plot"));
  } catch (e) {
    $("take").textContent =
      "The interactive output could not load. Open the source table below to inspect all scenarios.";
  }
}
start();
