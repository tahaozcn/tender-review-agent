const $ = (id) => document.getElementById(id);
const STATUS = {
  missing: "Missing from the quote",
  short: "Less than required",
  outdated: "Priced to the old revision",
  excluded: "Excluded by the supplier",
};
const METHOD = { agent: "Agent", single: "One model call", baseline: "Keyword script" };
const TENDER = { power: "Power distribution", cooling: "Cooling system", security: "Cabling, security, fire", mep: "Power and cooling package", interior: "Security and fit-out package" };
let data;

// Quotes come from outside parties, so text is only ever inserted as text.
function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
    else node.setAttribute(name, value);
  }
  node.append(...children.filter((c) => c !== null));
  return node;
}

const count = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const money = (value) => Number(value).toLocaleString("en-GB", { style: "currency", currency: "EUR" });

function decisions(quote) {
  try { return JSON.parse(localStorage.getItem(`tender:${quote}`)) || {}; } catch { return {}; }
}
function decide(quote, clause, value) {
  const all = decisions(quote);
  if (all[clause] === value) delete all[clause]; else all[clause] = value;
  try { localStorage.setItem(`tender:${quote}`, JSON.stringify(all)); } catch { /* private mode */ }
}

function highlighted(text, evidence) {
  const at = text.toLowerCase().indexOf(evidence.toLowerCase());
  if (at < 0) return el("p", {}, text);
  const end = at + evidence.length;
  return el("p", {}, text.slice(0, at), el("mark", {}, text.slice(at, end)), text.slice(end));
}

function finding(quote, item, reveal) {
  const chosen = decisions(quote.name)[item.clause];
  const button = (value, label) => el("button", {
    type: "button", "aria-pressed": String(chosen === value),
    onclick: () => { decide(quote.name, item.clause, value); show(quote.name); },
  }, label);
  const lines = item.quote_lines.map((id) => quote.lines.find((l) => l.id === id)).filter(Boolean);
  const planted = quote.planted[item.clause];
  const truth = !planted ? "False alarm: nothing was planted here"
    : planted === item.status ? "Correct: this defect was planted"
    : `Found, but the planted type was "${STATUS[planted].toLowerCase()}"`;
  return el("article", { class: `finding ${chosen === "dismiss" ? "dismissed" : ""}` },
    el("h3", {}, el("b", {}, STATUS[item.status]), `, clause ${item.clause}`),
    el("div", { class: "pair" },
      el("div", {}, el("h4", {}, "The tender requires"), highlighted(quote.clauses[item.clause] || "", item.clause_evidence),
        quote.before[item.clause] ? el("p", { class: "old" }, `Previous revision: ${quote.before[item.clause]}`) : null),
      el("div", {}, el("h4", {}, "The quote offers"),
        ...(lines.length ? lines.map((l) => el("p", {}, `${l.id}  ${l.text}${l.amount ? ` (${l.amount})` : ""}`))
          : [el("p", {}, "No matching line or note.")]))),
    el("p", { class: "why" }, item.explanation),
    el("div", { class: "decide" }, button("accept", "Accept"), button("dismiss", "Dismiss"),
      reveal ? el("span", { class: "truth" }, truth) : null));
}

let reveal = false;
function show(name) {
  const quote = data.quotes.find((q) => q.name === name) || data.quotes[0];
  history.replaceState(null, "", `#${quote.name}`);
  for (const b of $("quotes").querySelectorAll("button")) b.setAttribute("aria-current", String(b.dataset.name === quote.name));
  const missed = Object.keys(quote.planted).filter((c) => !quote.findings.some((f) => f.clause === c));
  const open = quote.findings.filter((f) => !decisions(quote.name)[f.clause]).length;
  const toggle = el("input", { type: "checkbox", onchange: (e) => { reveal = e.target.checked; show(quote.name); } });
  toggle.checked = reveal;
  $("quote").replaceChildren(el("div", {},
    el("div", { class: "head" }, el("h2", {}, `${quote.supplier}: ${TENDER[quote.tender]}`),
      el("p", {}, `${count(quote.findings.length, "finding")}, ${open} waiting for a decision`)),
    el("p", { class: "meta" }, `Reviewed in ${quote.seconds.toFixed(0)} s for $${quote.cost_usd.toFixed(4)}.` +
      (quote.rejections ? ` The verifier sent back ${count(quote.rejections, "verdict")}.` : "")),
    el("label", {}, toggle, "Compare with the planted defects"),
    ...quote.findings.map((f) => finding(quote, f, reveal)),
    quote.findings.length ? null : el("p", {}, "No gaps found. The quote covers every clause."),
    el("div", { class: "sum" }, el("h2", {}, "Totals and open points"), el("ul", {},
      ...quote.arithmetic.errors.map((e) => el("li", {}, `${e.line}: stated ${money(e.stated)}, recalculated ${money(e.expected)}`)),
      quote.arithmetic.errors.length ? null : el("li", {}, `All line totals add up to the stated ${money(quote.stated_total)}.`),
      ...quote.unresolved.map((c) => el("li", {}, `Clause ${c} got no verdict and needs a manual check.`)),
      ...(reveal ? missed.map((c) => el("li", {}, `Missed defect: clause ${c}, ${STATUS[quote.planted[c]].toLowerCase()}.`)) : [])))));
}

function table() {
  const percent = (v) => (v === null ? "-" : `${v}%`);
  const columns = [
    ["Method", (r) => METHOD[r.method]], ["Model", (r) => r.model], ["Quotes", (r) => `${r.quotes} ${r.level === "hard" ? "long" : "short"}, ${r.split === "dev" ? "development" : "test"}`],
    ["Runs", (r) => r.runs],
    ["Defects found", (r) => `${r.found} of ${r.planted}`], ["False alarms", (r) => r.false_alarms],
    ["Precision", (r) => percent(r.precision)], ["Right type", (r) => percent(r.right_type)],
    ["Failed reviews", (r) => r.errors], ["Seconds", (r) => r.avg_seconds], ["Cost per quote", (r) => `$${r.avg_cost.toFixed(4)}`],
  ];
  $("table").replaceChildren(
    el("thead", {}, el("tr", {}, ...columns.map(([h]) => el("th", { scope: "col" }, h)))),
    el("tbody", {}, ...[...data.results].sort((a, b) => b.split.localeCompare(a.split)).map((r) => el("tr", {}, ...columns.map(([, f]) => el("td", {}, String(f(r))))))));
  $("results-note").textContent = "Prompts and thresholds were tuned on the development quotes only. Where a method ran more than once, defects and false alarms are added up over the runs.";
}

fetch("data.json").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((loaded) => {
  data = loaded;
  $("quotes").replaceChildren(...data.quotes.map((q) => el("li", {},
    el("button", { type: "button", "data-name": q.name, onclick: () => show(q.name) }, q.name, el("span", {}, String(q.findings.length))))));
  show(location.hash.slice(1));
  table();
}).catch(() => {
  $("quote").replaceChildren(el("p", { class: "empty" }, "No recorded reviews yet. Run the evaluation and scripts/export_site.py first."));
});
