import { mixAnalysis } from "./mix.js";

const container = document.getElementById("origin-mix");
const pp = (value) =>
  `${value < 0 ? "−" : "+"}${Math.abs(100 * value).toFixed(2)} pp`;

function addCase(item) {
  const section = document.createElement("section");
  const heading = document.createElement("h3");
  heading.textContent = item.groups.join(" minus ");
  const label = document.createElement("label");
  const input = document.createElement("input");
  input.type = "range";
  input.min = "0";
  input.max = "100";
  input.value = "50";
  input.id = `mix-${item.id}`;
  label.htmlFor = input.id;
  label.textContent = `Share departing from ${item.strata[0]}`;
  const output = document.createElement("output");
  output.setAttribute("for", input.id);
  const summary = document.createElement("p");
  const base = mixAnalysis(item, 0.5);
  summary.textContent = `Observed gap ${pp(base.raw)} across ${base.total.toLocaleString("en-US")} flights. At the average of the two carrier mixes, within-airport rate differences contribute ${pp(base.within)} and differences in airport mix contribute ${pp(base.mix)}.`;
  function render() {
    const share = Number(input.value);
    const data = mixAnalysis(item, share / 100);
    input.setAttribute("aria-valuetext", `${share} percent ${item.strata[0]}`);
    output.textContent = `${share}% ${item.strata[0]} and ${100 - share}% ${item.strata[1]}. Adjusted gap ${pp(data.adjusted)}.`;
  }
  input.addEventListener("input", render);
  render();
  section.append(heading, summary, label, input, output);
  container.append(section);
}

try {
  const res = await fetch("./cases.json");
  if (!res.ok) throw new Error("Could not load cases");
  const { transfer } = await res.json();
  transfer.forEach(addCase);
} catch {
  const message = document.createElement("p");
  message.textContent =
    "The flight tables could not be loaded. Reload to try again.";
  container.append(message);
}
