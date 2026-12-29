const key = "interntrack-pages-v1";
const empty = () => ({internships: [], attendance: [], tasks: [], interviews: []});
let data;
try { data = JSON.parse(localStorage.getItem(key)) || empty(); }
catch { data = empty(); }
for (const group of Object.keys(empty())) if (!Array.isArray(data[group])) data[group] = [];
const message = text => { document.querySelector("#message").textContent = text; };
function save() {
  try { localStorage.setItem(key, JSON.stringify(data)); return true; }
  catch { message("Browser storage is unavailable. Changes may be lost when you close this page."); return false; }
}
const company = id => data.internships.find(i => i.id === id)?.company || "Unknown internship";
const pages = ["home", "dashboard", "internships", "attendance", "tasks", "interviews"];
function showPage() {
  const page = pages.includes(location.hash.slice(1)) ? location.hash.slice(1) : "home";
  document.querySelectorAll(".page").forEach(el => { el.hidden = el.id !== page; });
  document.querySelectorAll("nav a").forEach(a => {
    if (a.hash === "#" + page) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  render();
}
function element(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function render() {
  const stats = document.querySelector("#stats");
  const present = data.attendance.filter(a => a.status === "Present").length;
  const percent = data.attendance.length ? (100 * present / data.attendance.length).toFixed(1) : "0";
  stats.replaceChildren();
  for (const [title, value] of [
    ["Internships", data.internships.length], ["Attendance", percent + "%"],
    ["Tasks completed", data.tasks.filter(t => t.status === "Completed").length],
    ["Interviews", data.interviews.length],
    ["Selections", data.interviews.filter(i => i.result === "Selected").length]
  ]) {
    const card = element("article");
    card.append(element("h2", title), element("div", String(value), "stat"));
    stats.append(card);
  }
  document.querySelectorAll(".internship-select").forEach(select => {
    const previous = select.value;
    select.replaceChildren(new Option("Choose internship", ""));
    data.internships.forEach(i => select.add(new Option(i.company + " · " + i.start, i.id)));
    select.value = previous;
  });
  const views = [
    ["internships", "internship-list", r => [r.company, r.domain, r.start + " to " + r.end, r.status]],
    ["attendance", "attendance-list", r => [company(r.internship), r.day + " · " + r.status, r.notes]],
    ["tasks", "task-list", r => [r.name, company(r.internship), r.description, r.assigned + " to " + r.due, r.status, r.skills]],
    ["interviews", "interview-list", r => [r.company, r.role, r.date + " · " + r.type, "Result: " + r.result, r.notes]]
  ];
  for (const [group, id, describe] of views) {
    const list = document.getElementById(id);
    list.replaceChildren();
    if (!data[group].length) list.append(element("p", "No records yet."));
    for (const record of [...data[group]].reverse()) {
      const card = element("article");
      const [title, ...details] = describe(record);
      card.append(element("h3", title));
      details.filter(Boolean).forEach(d => card.append(element("p", d)));
      const actions = element("div", undefined, "actions");
      const choices = group === "tasks" ? ["Pending", "In Progress", "Completed"] :
        group === "interviews" ? ["Pending", "Selected", "Rejected"] : null;
      if (choices) {
        const field = group === "tasks" ? "status" : "result";
        const select = element("select");
        select.setAttribute("aria-label", "Update " + field);
        choices.forEach(c => select.add(new Option(c, c)));
        select.value = record[field];
        select.addEventListener("change", () => { record[field] = select.value; save(); render(); });
        actions.append(select);
      }
      const remove = element("button", "Delete", "delete");
      remove.type = "button";
      remove.addEventListener("click", () => {
        if (!confirm(group === "internships" ? "Delete this internship and its attendance and tasks?" : "Delete this record?")) return;
        data[group] = data[group].filter(r => r.id !== record.id);
        if (group === "internships") {
          data.attendance = data.attendance.filter(r => r.internship !== record.id);
          data.tasks = data.tasks.filter(r => r.internship !== record.id);
        }
        save(); render();
      });
      actions.append(remove); card.append(actions); list.append(card);
    }
  }
}
function bind(formId, group) {
  document.getElementById(formId).addEventListener("submit", event => {
    event.preventDefault();
    const form = event.currentTarget;
    const record = Object.fromEntries(new FormData(form));
    Object.keys(record).forEach(k => { record[k] = record[k].trim(); });
    if (record.start && record.end < record.start) { message("End date must follow the start date."); return; }
    if (record.assigned && record.due < record.assigned) { message("Due date must follow the assigned date."); return; }
    record.id = Date.now().toString(36) + Math.random().toString(36).slice(2);
    if (group === "attendance") {
      const old = data.attendance.find(a => a.internship === record.internship && a.day === record.day);
      if (old) { old.status = record.status; old.notes = record.notes; }
      else data[group].push(record);
    } else data[group].push(record);
    const stored = save();
    form.reset(); render();
    if (stored) message("Record saved.");
  });
}
bind("internship-form", "internships");
bind("attendance-form", "attendance");
bind("task-form", "tasks");
bind("interview-form", "interviews");
window.addEventListener("hashchange", showPage);
showPage();

