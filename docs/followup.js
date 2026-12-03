const get = (id) => document.getElementById(id);
const key = "business-reasoning-followup-v1";
const hour = 3600000;
const status = (s) => {
  get("status").textContent = s;
};
let parent, item, record;
function node(tag, s) {
  const el = document.createElement(tag);
  el.textContent = s;
  return el;
}
function showEnd() {
  get("start").hidden = true;
  get("exercise").hidden = true;
  get("end").hidden = false;
  get("done-title").focus();
  if (item) get("source").textContent = "Case data: " + item.sourceLabel + ".";
}
function addInputs() {
  for (const [id, title] of [
    [
      "raw",
      "Which contact type had the higher overall subscription rate in the original records?",
    ],
    [
      "adjusted",
      "Which contact type has the higher subscription rate under the planner's mix?",
    ],
  ]) {
    const field = document.createElement("fieldset");
    field.append(node("legend", title));
    for (const name of [...item.groups, "tie"]) {
      const label = document.createElement("label"),
        input = document.createElement("input");
      input.type = "radio";
      input.name = id;
      input.value = name;
      input.required = true;
      label.append(
        input,
        document.createTextNode(name === "tie" ? "Equal rates" : name),
      );
      field.append(label);
    }
    get("choices").append(field);
  }
  item.groups.forEach((name, i) => {
    const label = node(
      "label",
      name + " subscription rate under the planner's mix (%)",
    );
    const input = document.createElement("input");
    input.type = "number";
    input.min = "0";
    input.max = "100";
    input.step = "0.1";
    input.required = true;
    input.id = "rate" + i;
    label.htmlFor = input.id;
    get("choices").append(label, input);
  });
}
async function openCase(previous) {
  if (
    previous?.version !== 1 ||
    previous.stage !== "complete" ||
    typeof previous.id !== "string" ||
    !/^[\w-]{1,100}$/.test(previous.id) ||
    typeof previous.timed !== "boolean" ||
    !["worked", "counterexample"].includes(previous.arm) ||
    !Number.isFinite(previous.activeMs) ||
    previous.activeMs < 0 ||
    (previous.timed && previous.activeMs !== 60000) ||
    !previous.diagnostic?.reason?.trim() ||
    !Array.isArray(previous.order) ||
    [...previous.order].sort().join("/") !== "east/west" ||
    !Array.isArray(previous.responses) ||
    previous.responses.length !== 2 ||
    !previous.responses.every(
      (r, i) =>
        r?.caseId === previous.order[i] &&
        r.reason?.trim() &&
        Array.isArray(r.percentages) &&
        r.percentages.length === 2 &&
        r.percentages.every((v) => Number.isFinite(v) && v >= 0 && v <= 100),
    ) ||
    !Number.isFinite(Date.parse(previous.finished)) ||
    previous.finished !== previous.responses[1].at
  )
    throw Error("Choose the completed file saved after both original cases.");
  const earliest = Date.parse(previous.finished) + 48 * hour;
  if (Date.now() < earliest)
    throw Error(
      "Your follow-up opens on " +
        new Date(earliest).toLocaleString() +
        ". Keep your lesson file and return then.",
    );
  const response = await fetch("followup-case.json");
  if (!response.ok)
    throw Error("The case could not be loaded. Select your file to retry.");
  item = await response.json();
  parent = { attemptId: previous.id, lessonFinished: previous.finished };
  get("start").hidden = true;
  get("exercise").hidden = false;
  get("case-title").textContent = item.title;
  get("prompt").textContent = item.prompt;
  get("caption").textContent = item.outcomeLabel + " / records";
  const head = document.createElement("tr");
  for (const col of [item.groupLabel, ...item.strata]) {
    const th = node("th", col);
    th.scope = "col";
    head.append(th);
  }
  get("columns").append(head);
  item.cells.forEach((row, i) => {
    const tr = document.createElement("tr"),
      label = node("th", item.groups[i]);
    label.scope = "row";
    tr.append(label);
    for (const [success, total] of row)
      tr.append(
        node(
          "td",
          success.toLocaleString("en-US") +
            " / " +
            total.toLocaleString("en-US"),
        ),
      );
    get("cells").append(tr);
  });
  addInputs();
  get("case-title").focus();
  status(
    Date.now() > Date.parse(parent.lessonFinished) + 168 * hour
      ? "You can still answer. Your instructor will see that this was a later return."
      : "",
  );
}
get("file").onchange = async (ev) => {
  try {
    ev.target.disabled = true;
    const file = ev.target.files[0];
    if (!file) return;
    await openCase(JSON.parse(await file.text()));
  } catch (e) {
    status(
      e instanceof SyntaxError
        ? "This file could not be read as a lesson export."
        : e.message,
    );
  } finally {
    ev.target.value = "";
    ev.target.disabled = false;
  }
};
get("form").onsubmit = (ev) => {
  ev.preventDefault();
  if (record) return;
  const reason = get("reason").value.trim();
  if (!reason) {
    status("Please enter your reasoning.");
    get("reason").focus();
    return;
  }
  const data = new FormData(ev.currentTarget);
  record = {
    schema: "studio.followup.v1",
    caseId: item.id,
    ...parent,
    submitted: new Date().toISOString(),
    raw: data.get("raw"),
    adjusted: data.get("adjusted"),
    percentages: item.groups.map((_, i) => get("rate" + i).valueAsNumber),
    reason,
    conditions: get("conditions").value,
  };
  status("");
  try {
    sessionStorage.setItem(key, JSON.stringify(record));
  } catch {
    status(
      "This tab cannot save a session. Download your answer before leaving.",
    );
  }
  showEnd();
};
get("download").onclick = () => {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(record, null, 2)], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = "studio-followup-" + record.attemptId + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
try {
  let saved;
  try {
    saved = sessionStorage.getItem(key);
  } catch {
    status(
      "Session storage is unavailable. Download your answer before leaving.",
    );
  }
  if (saved) {
    const restored = JSON.parse(saved);
    if (
      restored?.schema === "studio.followup.v1" &&
      restored.caseId === "bank-contact-v1" &&
      restored.attemptId &&
      restored.submitted
    ) {
      record = restored;
      showEnd();
    }
  }
} catch (e) {
  status(e.message);
}
