import {
  EXPOSURE_MS,
  VERSION,
  advanceClock,
  createAttempt,
  evaluate,
  finishUntimed,
  key,
  oriented,
  rates,
  standard,
  submitDiagnostic,
  submitTransfer,
} from "./engine.js";

const main = document.getElementById("main");
const slot = "reasoning-studio-attempt-v1";
const iso = () => new Date().toISOString();
const fmt = (n) => n.toLocaleString("en-US");
const pct = (p) => (100 * p).toFixed(1) + "%";
const escape = (s) =>
  String(s).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const byId = (id) => document.getElementById(id);
const buttons = (label, id, cls = "") =>
  '<button type="button" class="' +
  cls +
  '" id="' +
  id +
  '">' +
  label +
  "</button>";
const title = (step, h, intro) =>
  (step ? '<p class="kicker">' + step + "</p>" : "") +
  "<h1>" +
  h +
  '</h1><p class="lede">' +
  intro +
  "</p>";
let cases,
  state,
  paused = false,
  lastTick = null,
  tickId = null,
  resumePage = false;
let pendingReset = false,
  storageOK = true;
const diagnosticLabels = {
  supports: "The combined rates establish different treatment by departments.",
  insufficient: "I would need the department breakdown to assess that claim.",
  opposite:
    "The combined rates establish different treatment in the other direction.",
};

function save() {
  try {
    if (state) sessionStorage.setItem(slot, JSON.stringify(state));
    else sessionStorage.removeItem(slot);
  } catch {
    storageOK = false;
  }
}
function readStored() {
  try {
    return sessionStorage.getItem(slot);
  } catch {
    storageOK = false;
  }
  return null;
}

function downloadCopy(text, filename) {
  const blob = new Blob([text], { type: "application/json" });
  const url = URL.createObjectURL(blob),
    link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function resumeAttempt(raw) {
  if (raw === null) {
    render();
    return;
  }
  try {
    const saved = JSON.parse(raw);
    if (
      saved?.version !== VERSION ||
      !["diagnostic", "feedback", "transfer", "complete"].includes(
        saved.stage,
      ) ||
      !["worked", "counterexample"].includes(saved.arm) ||
      typeof saved.id !== "string" ||
      !saved.id ||
      typeof saved.timed !== "boolean" ||
      !Number.isFinite(saved.activeMs) ||
      saved.activeMs < 0 ||
      (saved.timed && saved.activeMs > EXPOSURE_MS) ||
      !Array.isArray(saved.responses) ||
      !Array.isArray(saved.order) ||
      saved.order.length !== cases.transfer.length ||
      !cases.transfer.every(
        ({ id }) =>
          saved.order.includes(id) && typeof saved.flipped?.[id] === "boolean",
      ) ||
      (saved.stage !== "diagnostic" && !saved.diagnostic) ||
      (saved.stage === "complete") !==
        (saved.responses.length === saved.order.length) ||
      saved.responses.some((r, i) => r?.caseId !== saved.order[i])
    )
      throw new Error("Incomplete saved attempt");
    state = saved;
    render();
  } catch {
    state = null;
    main.innerHTML =
      "<h1>This saved attempt could not be reopened</h1>" +
      "<p>You can download the original copy from this tab before starting again.</p>" +
      buttons("Download saved copy", "recover-download") +
      buttons("Clear saved copy and start over", "recover-clear", "secondary");
    byId("recover-download").onclick = () =>
      downloadCopy(raw, "reasoning-studio-recovery.json");
    byId("recover-clear").onclick = () => {
      save();
      render();
    };
  }
}
function bars(names, values, label) {
  return (
    '<div class="bar-box" role="group" aria-label="' +
    escape(label) +
    '"><strong>' +
    escape(label) +
    "</strong>" +
    names
      .map(
        (name, i) =>
          '<div class="bar-row"><span class="bar-label">' +
          escape(name) +
          '</span><div class="bar-track" aria-hidden="true"><div class="bar-fill ' +
          (i ? "alternate" : "") +
          '" style="width:' +
          100 * values[i] +
          '%"></div></div><span class="number">' +
          pct(values[i]) +
          "</span></div>",
      )
      .join("") +
    "</div>"
  );
}
function table(item, caption, label) {
  return (
    '<div class="table-wrap"><table><caption>' +
    escape(caption) +
    '</caption><thead><tr><th scope="col">' +
    label +
    "</th>" +
    item.groups.map((g) => '<th scope="col">' + escape(g) + "</th>").join("") +
    "</tr></thead><tbody>" +
    item.strata
      .map(
        (s, j) =>
          '<tr><th scope="row">' +
          escape(s) +
          "</th>" +
          item.cells
            .map((c) => "<td>" + fmt(c[j][0]) + " / " + fmt(c[j][1]) + "</td>")
            .join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
function radios(name, legend, options) {
  return (
    "<fieldset><legend>" +
    escape(legend) +
    "</legend>" +
    options
      .map(
        ([v, t]) =>
          '<label><input required type="radio" name="' +
          name +
          '" value="' +
          escape(v) +
          '">' +
          escape(t) +
          "</label>",
      )
      .join("") +
    "</fieldset>"
  );
}
function utility() {
  return (
    '<div class="utility">' +
    buttons("Save a copy of my answers", "download", "tertiary") +
    buttons("Start over", "reset", "tertiary") +
    "</div>" +
    '<div id="reset-confirm"></div><p class="small">' +
    (storageOK
      ? "This tab saves your progress locally."
      : "Progress is available while this page stays open.") +
    " The exercise sends no answers to a server.</p>"
  );
}
function bindUtility() {
  byId("download").onclick = () => {
    downloadCopy(
      JSON.stringify(state, null, 2),
      "reasoning-studio-" + state.id + ".json",
    );
  };
  byId("reset").onclick = () => {
    if (pendingReset) return;
    pendingReset = true;
    const box = byId("reset-confirm");
    box.innerHTML =
      "<p>Clear this attempt from the tab and start a new one?</p>" +
      buttons("Clear this attempt", "yes-reset") +
      buttons("Keep this attempt", "no-reset", "secondary");
    byId("no-reset").onclick = () => {
      pendingReset = false;
      box.replaceChildren();
      byId("reset").focus();
    };
    byId("yes-reset").onclick = () => {
      state = null;
      paused = false;
      save();
      render();
    };
    byId("no-reset").focus();
  };
}
function welcome() {
  const ys = rates(cases.training).byGroup.map((g) => g.crude);
  const training = cases.training;
  const counts = training.strata.map((dept, i) => [
    dept,
    training.cells.reduce((sum, group) => sum + group[i][1], 0),
  ]);
  const largest = Math.max(...counts.map(([, count]) => count));
  const departmentChart = `<figure class="welcome-chart"><figcaption>Applications by department <span>Berkeley · 1973</span></figcaption><div>${counts.map(([dept, count]) => `<div class="dept-col"><span>${count.toLocaleString("en-US")}</span><i style="height:${Math.round((72 * count) / largest)}px"></i><b>${dept}</b></div>`).join("")}</div></figure>`;
  main.innerHTML =
    title(
      "",
      "How much does the mix matter?",
      "Two groups can face very different conditions. Work through a historical admissions comparison, then make two airline decisions on your own.",
    ) +
    departmentChart +
    bars(
      ["Men", "Women"],
      ys,
      "Berkeley admission rates across six departments, 1973",
    ) +
    '<p>Choose a comparison, explore feedback, then explain your recommendation. A calculator is welcome. Allow about 6–9 minutes.</p><div class="actions">' +
    buttons("Begin with one-minute feedback", "timed") +
    buttons("Practise without a timer", "untimed", "secondary") +
    "</div>" +
    '<p class="small">Both options include the same two independent exercises. Timed practice assigns one of two feedback activities at random.</p>';
  for (const t of ["timed", "untimed"])
    byId(t).onclick = () => {
      state = createAttempt(crypto.getRandomValues(new Uint8Array(4)), {
        timed: t === "timed",
        now: iso(),
        id: crypto.randomUUID(),
      });
      save();
      render();
    };
}
function diagnostic() {
  const item = cases.training,
    g = rates(item).byGroup;
  main.innerHTML =
    title(
      "1 of 4 · Initial judgement",
      "What can these rates tell you?",
      "In 1973, six Berkeley departments admitted " +
        fmt(1198) +
        " of " +
        fmt(g[0].n) +
        " men and " +
        fmt(557) +
        " of " +
        fmt(g[1].n) +
        " women. A colleague says departments treated men more favourably.",
    ) +
    bars(
      item.groups,
      g.map((x) => x.crude),
      "Admitted among applicants",
    ) +
    '<form id="pre">' +
    radios(
      "choice",
      "What does the evidence show?",
      Object.entries(diagnosticLabels),
    ) +
    '<label for="reason">What would you check first, and why?</label><textarea id="reason" name="reason" required maxlength="1500"></textarea>' +
    '<p class="actions"><button>Record my judgement</button></p></form>' +
    utility();
  byId("pre").onsubmit = (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const reason = f.get("reason").trim();
    if (!reason) {
      byId("reason").focus();
      return;
    }
    state = submitDiagnostic(state, { choice: f.get("choice"), reason }, iso());
    paused = false;
    save();
    render();
  };
}
function feedback() {
  const item = cases.training,
    { byGroup, common } = rates(item),
    worked = state.arm === "worked";
  const diagnosis = {
    supports:
      "You identified a gap in the overall rates. Its size also depends on how many people applied to each department. Check both parts before interpreting treatment.",
    insufficient:
      "You asked for the departments. Use the table to show exactly how their different admission rates and application shares affect the totals.",
    opposite:
      "Reversing the conclusion requires evidence too. First examine each department, then decide what a shared mix tells you.",
  }[state.diagnostic.choice];
  const feedbackTitle = worked
    ? "Use one department mix"
    : "Change the mix, keep the rates";
  const body = worked
    ? "<p>Start with each group’s admission rate inside each department. Multiply those six rates by the same six department shares, then add. The pooled shares tell us where all 4,526 applicants applied.</p>"
    : "<p>Try a counterexample. Imagine everyone applies to either A or F. Keep each group’s observed admission rate in each department fixed. Change only where the two groups apply, and see how their combined rates move.</p>";
  const label = worked
    ? "Move from each group’s observed mix to one shared mix"
    : "Share of men applying to A (women receive the complementary share)";
  main.innerHTML =
    title(
      "2 of 4 · Feedback",
      feedbackTitle,
      "Revisit the same admissions table. Each fraction shows admissions divided by applications.",
    ) +
    '<div class="timer-bar"><span id="timer"></span>' +
    buttons("Pause feedback", "pause", "secondary") +
    '</div><div id="feedback-body"><p class="callout">' +
    escape(diagnosis) +
    "</p>" +
    body +
    table(item, "Fall 1973 · admitted / applied", "Dept.") +
    '<div class="panel"><label for="mix">' +
    escape(label) +
    '</label><input id="mix" type="range" min="0" max="100" value="' +
    (worked ? 100 : 80) +
    '" step="1"><output id="mix-value" for="mix"></output><div id="mix-bars"></div></div>' +
    (worked
      ? "<p>At 100% shared mix, ask which rates still differ. The same weights answer a different question from the observed totals.</p>"
      : "<p>At the midpoint both groups apply in the same proportions. Away from it, the aggregate can change even though every within-department rate stays fixed.</p>") +
    "</div>" +
    (state.timed
      ? ""
      : '<div class="actions">' +
        buttons("Start independent exercises", "finish-feedback") +
        "</div>") +
    utility();
  const slider = byId("mix");
  const update = () => {
    const share = Number(slider.value) / 100;
    let pair;
    if (worked)
      pair = byGroup.map((g) =>
        standard(
          g.within,
          g.mix.map((v, j) => (1 - share) * v + share * common[j]),
        ),
      );
    else
      pair = byGroup.map((g, i) =>
        standard(
          [g.within[0], g.within[5]],
          i === 0 ? [share, 1 - share] : [1 - share, share],
        ),
      );
    byId("mix-value").textContent = worked
      ? Math.round(100 * share) + "% shared mix"
      : "Men in A: " + pct(share) + " · Women in A: " + pct(1 - share);
    byId("mix-bars").innerHTML = bars(
      item.groups,
      pair,
      worked
        ? "Admission rates under these weights"
        : "Admission rates for the two-department scenario",
    );
  };
  slider.oninput = update;
  update();
  byId("pause").onclick = () => {
    capture();
    if (state.stage !== "feedback") return;
    paused = !paused;
    clockSetup();
  };
  if (!state.timed)
    byId("finish-feedback").onclick = () => {
      capture();
      state = finishUntimed(state);
      save();
      render();
    };
  clockSetup();
}

function capture() {
  if (!state || state.stage !== "feedback") return;
  const now = performance.now();
  if (lastTick !== null)
    state = advanceClock(state, Math.max(0, now - lastTick));
  lastTick =
    !paused && !document.hidden && state.stage === "feedback" ? now : null;
  if (state.stage !== "feedback") {
    save();
    render();
    return;
  }
  const timer = byId("timer");
  if (timer)
    timer.textContent = state.timed
      ? Math.ceil((EXPOSURE_MS - state.activeMs) / 1000) +
        " seconds of feedback remaining"
      : "Self-paced feedback";
  save();
}
function clockSetup() {
  const body = byId("feedback-body");
  if (!body) return;
  body.hidden = paused;
  byId("pause").textContent = paused ? "Resume feedback" : "Pause feedback";
  lastTick = null;
  capture();
}
function transfer() {
  const i = state.responses.length,
    number = i + 1;
  const original = cases.transfer.find((c) => c.id === state.order[i]);
  const item = oriented(original, state.flipped[original.id]);
  const choices = [...item.groups, "tie"].map((g) => [
    g,
    g === "tie" ? "Equal rates" : g,
  ]);
  main.innerHTML =
    title(
      "3 of 4 · Independent case " + number + " of 2",
      "Choose an airline for a new schedule.",
      "An operations team will split its future departures equally between " +
        item.strata[0] +
        " and " +
        item.strata[1] +
        ". It is comparing on-time arrival rates for two airlines.",
    ) +
    table(
      item,
      "October 2024, completed flights · on time / completed",
      "Origin",
    ) +
    '<p class="small">On time means arriving less than 15 minutes late. The denominator covers completed flights with a reported delay.</p>' +
    '<form id="decision">' +
    radios(
      "raw",
      "Which airline had the higher overall observed rate?",
      choices,
    ) +
    '<fieldset><legend>Expected rates under the new 50/50 origin mix</legend><p class="small">Enter percentages to one decimal place.</p><div class="two">' +
    item.groups
      .map(
        (g, k) =>
          "<label>" +
          escape(g) +
          ' (%)<br><input name="rate' +
          k +
          '" type="number" inputmode="decimal" min="0" max="100" step="0.1" required></label>',
      )
      .join("") +
    "</div></fieldset>" +
    radios(
      "adjusted",
      "Which airline has the higher rate under that common mix?",
      choices,
    ) +
    '<label for="reason">Explain your recommendation. What can you infer from these figures, and what else would you want to know?</label><textarea id="reason" name="reason" required maxlength="1500"></textarea>' +
    '<p class="small">Your first answer is recorded. Feedback on both cases appears after the second decision.</p><button>Record case ' +
    number +
    "</button></form>" +
    utility();
  byId("decision").onsubmit = (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget),
      reason = f.get("reason").trim();
    if (!reason) {
      byId("reason").focus();
      return;
    }
    state = submitTransfer(
      state,
      item,
      {
        raw: f.get("raw"),
        adjusted: f.get("adjusted"),
        percentages: [+f.get("rate0"), +f.get("rate1")],
        reason,
      },
      iso(),
    );
    save();
    render();
  };
}
function debrief() {
  let points = 0;
  const sections = state.responses
    .map((r, i) => {
      const source = cases.transfer.find((c) => c.id === r.caseId),
        item = oriented(source, state.flipped[r.caseId]),
        k = key(item),
        grade = evaluate(item, r);
      points += grade.earned;
      const scheduledRates = item.cells.map((row, g) =>
        standard(
          row.map(([on, completed], j) => {
            const exclusions = Object.values(item.excluded[g][j]).reduce(
              (x, y) => x + y,
              0,
            );
            return on / (completed + exclusions);
          }),
          [0.5, 0.5],
        ),
      );
      const breakdown = [
        "Overall comparison",
        "Common-mix comparison",
        item.groups[0] + " rate",
        item.groups[1] + " rate",
      ];
      return (
        '<section class="panel"><h2>Case ' +
        (i + 1) +
        " · " +
        item.strata.join(" and ") +
        "</h2><p><strong>" +
        k.raw +
        "</strong> led on the observed combined rate. Under a 50/50 origin mix, <strong>" +
        k.adjusted +
        "</strong> led.</p>" +
        "<p>" +
        item.groups
          .map(
            (g, j) =>
              escape(g) +
              ": " +
              k.percentages[j].toFixed(1) +
              "% (your answer " +
              r.percentages[j].toFixed(1) +
              "%)",
          )
          .join(" · ") +
        "</p>" +
        "<p>" +
        Object.values(grade.parts)
          .map((v, j) => breakdown[j] + ": " + (v ? "correct" : "revisit"))
          .join(" · ") +
        "</p>" +
        "<p>Counting every scheduled departure gives a second view of service. Under the same origin mix, the on-time completion rates become " +
        item.groups
          .map((g, j) => escape(g) + " " + pct(scheduledRates[j]))
          .join(" and ") +
        ". This includes cancelled and diverted flights in the denominator.</p>" +
        '<p class="small">Your explanation</p><p>' +
        escape(r.reason) +
        "</p></section>"
      );
    })
    .join("");
  main.innerHTML =
    title(
      "4 of 4 · Debrief",
      "What changed when the mix changed?",
      "Both airline comparisons began with an observed gap of about four percentage points. Applying the same mix reversed one ranking and preserved the other.",
    ) +
    '<p class="score"><strong>' +
    points +
    " / 8</strong> quantitative points</p>" +
    sections +
    '<h2>Review your explanation</h2><ul class="notes"><li><strong>Mechanism.</strong> Did you explain how unequal origin shares weight the two within-airport rates?</li>' +
    "<li><strong>Scope.</strong> Did you name something the table leaves open, such as route mix, cancellations or schedule differences, and connect it to the recommendation?</li></ul>" +
    "<p>Your written reasoning is available for a teacher to score separately. The timed and self-paced paths use the same scoring rules.</p>" +
    '<p>For the optional follow-up, save your completed lesson file and <a href="followup.html">return for a new decision</a> two to seven days from now.</p>' +
    utility();
}
function render() {
  if (tickId !== null) clearInterval(tickId);
  lastTick = null;
  pendingReset = false;
  if (!state) welcome();
  else {
    ({ diagnostic, feedback, transfer, complete: debrief })[state.stage]();
    bindUtility();
    if (state.stage === "feedback") tickId = setInterval(capture, 250);
  }
  document.querySelector("footer a").hidden = Boolean(
    state && ["diagnostic", "feedback", "transfer"].includes(state.stage),
  );
  if (resumePage) {
    main.focus();
    window.scrollTo(0, 0);
  }
  resumePage = true;
}
document.addEventListener("visibilitychange", capture);
window.addEventListener("pagehide", () => {
  capture();
  lastTick = null;
});
window.addEventListener("pageshow", () => {
  if (state?.stage === "feedback") clockSetup();
});
try {
  const res = await fetch("./cases.json");
  if (!res.ok) throw new Error("data");
  cases = await res.json();
  resumeAttempt(readStored());
} catch {
  main.innerHTML =
    "<h1>Could not open the exercise</h1><p>Reload the page to fetch the case data.</p>";
}
