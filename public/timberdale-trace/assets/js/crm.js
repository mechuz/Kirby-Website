{
const TT = window.TT, esc = TT.esc;
const STAGES = ["New", "Contacted", "Tour Scheduled", "Toured", "Assessment", "Deposit / Paperwork", "Moved In", "Closed – Lost"];
const OPEN = STAGES.slice(0, 6);
const INTEREST = ["Assisted Living", "Memory Care", "Respite Care (short stay)", "Scheduling a Tour", "Rates & Availability", "Paying for care / waivers", "Not sure yet", "Other"];
const SOURCES = ["Website", "Phone call", "Walk-in", "Hospital / clinic referral", "County case manager", "Family or resident referral", "A Place for Mom", "Caring.com", "Facebook", "Google", "Website chat", "Evenline", "Other"];
const PAYERS = ["", "Private pay", "Long-term care insurance", "Elderly Waiver", "CADI / BI waiver", "Housing Support", "Veterans' benefits"];
let LEADS = [], me = null, mode = "board", q = "", fInt = "", fSrc = "", openId = null;
const app = document.getElementById("app");
const day = iso => iso ? iso.slice(0, 10) : "";
const ago = iso => { const m = (Date.now() - new Date(iso)) / 60000; return m < 60 ? Math.round(m) + " min" : m < 1440 ? Math.round(m/60) + " h" : Math.round(m/1440) + " d"; };
const short = i => (i||"").replace("Respite Care (short stay)", "Respite").replace("Assisted Living", "AL").replace("Memory Care", "MC");

function shell(){
  app.innerHTML = `<div class="apphead"><div><h1>Lead Tracker</h1><p style="margin:4px 0 0;color:var(--muted)">Every inquiry from first call to move-in. Aim to call new website leads within 5 minutes.</p></div>
  <span>Signed in as <b>${esc(me.name||me.user)}</b> · <a href="/timberdale-trace/team/">Team portal</a> · <button class="sbtn" data-signout type="button">Sign out</button></span></div>
  <div class="kpis" id="c-kpis"></div>
  <div class="toolbar">
   <button class="sbtn go" id="c-new" type="button">+ New lead</button>
   <input id="c-q" type="search" placeholder="Search name, phone, notes" aria-label="Search leads">
   <select id="c-int" aria-label="Filter by interest"><option value="">All care types</option>${INTEREST.map(i => `<option>${esc(i)}</option>`).join("")}</select>
   <select id="c-src" aria-label="Filter by source"><option value="">All sources</option>${SOURCES.map(i => `<option>${esc(i)}</option>`).join("")}</select>
   <button class="sbtn on" data-mode="board" type="button">Board</button><button class="sbtn" data-mode="list" type="button">List</button>
   <button class="sbtn" id="c-csv" type="button">Export CSV</button><span id="c-msg" role="status" style="color:var(--muted)"></span></div>
  <div id="c-main"></div><div id="c-dlg"></div>`;
  app.querySelector("#c-q").addEventListener("input", e => { q = e.target.value.toLowerCase(); main(); });
  app.querySelector("#c-int").addEventListener("change", e => { fInt = e.target.value; main(); });
  app.querySelector("#c-src").addEventListener("change", e => { fSrc = e.target.value; main(); });
  app.querySelectorAll("[data-mode]").forEach(b => b.addEventListener("click", () => { mode = b.dataset.mode; app.querySelectorAll("[data-mode]").forEach(x => x.classList.toggle("on", x === b)); main(); }));
  app.querySelector("#c-new").addEventListener("click", () => edit(null));
  app.querySelector("#c-csv").addEventListener("click", csv);
}
function kpis(){
  const today = TT.today(), open = LEADS.filter(l => OPEN.includes(l.stage));
  const fresh = LEADS.filter(l => l.stage === "New");
  const dueN = open.filter(l => l.next && l.next <= today).length;
  const wk = new Date(); wk.setDate(wk.getDate() + 7);
  const tours = LEADS.filter(l => l.tour && new Date(l.tour) >= new Date(today + "T00:00:00") && new Date(l.tour) <= wk).length;
  const mo = today.slice(0, 7), moved = LEADS.filter(l => l.stage === "Moved In" && (l.movein||day(l.updated)).slice(0,7) === mo).length;
  const closed = LEADS.filter(l => l.stage === "Moved In" || l.stage === "Closed – Lost"), won = closed.filter(l => l.stage === "Moved In").length;
  const k = [[open.length, "Open leads"], [fresh.length, "Waiting on first call", fresh.some(l => Date.now() - new Date(l.created) > 3600000)], [dueN, "Follow-ups due or overdue", dueN > 0], [tours, "Tours in the next 7 days"], [moved, "Move-ins this month"], [closed.length ? Math.round(won / closed.length * 100) + "%" : "—", "Inquiry → move-in"]];
  app.querySelector("#c-kpis").innerHTML = k.map(([v, l, w]) => `<div class="kpi"${w ? ' style="border-color:var(--warn)"' : ""}><b${w ? ' style="color:var(--warn)"' : ""}>${esc(v)}</b><span>${esc(l)}</span></div>`).join("");
}
function rows(){
  return LEADS.filter(l => (!fInt || l.interest === fInt) && (!fSrc || l.source === fSrc) &&
    (!q || [l.name, l.phone, l.email, l.resident, l.owner, ...(l.log||[]).map(x => x.text)].join(" ").toLowerCase().includes(q)))
    .sort((a, b) => (a.next||"9999").localeCompare(b.next||"9999") || b.created.localeCompare(a.created));
}
function flag(l){
  const t = TT.today();
  if(l.stage === "New") return `<span class="pill ${Date.now() - new Date(l.created) > 3600000 ? "w" : "n"}">New ${esc(ago(l.created))}</span>`;
  if(l.next && l.next < t && OPEN.includes(l.stage)) return `<span class="pill w">Overdue ${esc(l.next.slice(5))}</span>`;
  if(l.next && l.next === t) return `<span class="pill g">Due today</span>`;
  if(l.tour && l.stage === "Tour Scheduled") return `<span class="pill n">Tour ${esc(new Date(l.tour).toLocaleString([], {month:"short", day:"numeric", hour:"numeric", minute:"2-digit"}))}</span>`;
  return "";
}
function main(){
  kpis();
  const list = rows(), el = app.querySelector("#c-main");
  if(!LEADS.length){
    el.innerHTML = `<div class="card" style="padding:28px;text-align:center"><h2 style="font-size:26px">No leads yet</h2><p style="color:var(--muted)">Website inquiries land here automatically. Add phone calls and walk-ins with “New lead”.</p><div class="btns" style="justify-content:center"><button class="sbtn go" id="c-new2" type="button">+ New lead</button><button class="sbtn" id="c-seed" type="button">Load 6 sample leads to try it out</button></div></div>`;
    el.querySelector("#c-new2").addEventListener("click", () => edit(null));
    el.querySelector("#c-seed").addEventListener("click", seed);
    return;
  }
  const samples = LEADS.some(l => l.sample) ? `<p style="font-size:14px;color:var(--muted)">Sample leads are marked “Sample”. <button class="sbtn" id="c-unseed" type="button">Remove samples</button></p>` : "";
  if(mode === "board"){
    el.innerHTML = samples + `<div class="scroll"><div style="display:grid;grid-template-columns:repeat(${STAGES.length},minmax(230px,1fr));gap:12px;min-width:${STAGES.length * 242}px;padding-bottom:8px">${STAGES.map(s => { const c = list.filter(l => l.stage === s);
      return `<div style="background:var(--alt);border-radius:12px;padding:10px"><div style="display:flex;justify-content:space-between;font:500 16px Jost,sans-serif;margin:2px 4px 10px"><span>${esc(s)}</span><span class="pill">${c.length}</span></div>
      ${c.map(l => `<button type="button" data-open="${esc(l.id)}" class="card" style="width:100%;text-align:left;padding:11px 12px;margin-bottom:8px;cursor:pointer;font:inherit;color:inherit;display:block">
        <div style="display:flex;justify-content:space-between;gap:8px"><b>${esc(l.name || "No name")}</b><span class="pill">${esc(short(l.interest) || "?")}</span></div>
        <div style="font-size:14px;color:var(--muted)">${esc(l.resident ? "For " + l.resident + " · " : "")}${esc(l.source)}${l.sample ? " · Sample" : ""}</div>
        <div style="margin-top:6px">${flag(l)}</div></button>`).join("") || `<p style="font-size:14px;color:var(--muted);margin:4px">—</p>`}</div>`; }).join("")}</div></div>`;
  } else {
    el.innerHTML = samples + `<div class="scroll"><table class="tbl stack"><thead><tr><th>Name</th><th>Interest</th><th>Stage</th><th>Source</th><th>Next step</th><th>Phone</th><th>Received</th></tr></thead><tbody>${list.map(l => `<tr>
      <td data-l="Name"><button type="button" class="sbtn" data-open="${esc(l.id)}" style="min-height:36px">${esc(l.name || "No name")}</button>${l.sample ? ' <span class="pill">Sample</span>' : ""}</td>
      <td data-l="Interest">${esc(l.interest)}</td><td data-l="Stage">${esc(l.stage)}</td><td data-l="Source">${esc(l.source)}</td><td data-l="Next step">${flag(l) || esc(l.next || "")}</td>
      <td data-l="Phone" class="nowrap">${esc(l.phone)}</td><td data-l="Received" class="nowrap">${esc(day(l.created))}</td></tr>`).join("")}</tbody></table></div>`;
  }
  el.querySelectorAll("[data-open]").forEach(b => b.addEventListener("click", () => edit(b.dataset.open)));
  const u = el.querySelector("#c-unseed"); if(u) u.addEventListener("click", unseed);
}
const opt = (arr, v) => arr.map(x => `<option ${x === v ? "selected" : ""} value="${esc(x)}">${esc(x || "—")}</option>`).join("");
function edit(id){
  openId = id;
  const l = id ? LEADS.find(x => x.id === id) : {stage:"New", source:"Phone call", interest:"Assisted Living", log:[], created:new Date().toISOString()};
  const d = app.querySelector("#c-dlg");
  d.innerHTML = `<div style="position:fixed;inset:0;background:rgba(10,20,28,.5);z-index:300;display:flex;justify-content:flex-end" id="c-back">
  <form id="c-f" style="background:var(--bg);width:min(560px,100%);height:100%;overflow:auto;padding:22px 22px 40px" novalidate>
   <div style="display:flex;justify-content:space-between;align-items:center;gap:10px"><h2 style="font-size:26px;margin:0">${id ? esc(l.name || "Lead") : "New lead"}</h2><button type="button" class="sbtn" id="c-x">Close</button></div>
   ${id ? `<p style="color:var(--muted);margin:4px 0 0">Received ${esc(new Date(l.created).toLocaleString())} · ${esc(l.source)}${l.page ? " (" + esc(l.page) + " page)" : ""}${l.sms ? " · OK to text" : ""}</p>` : ""}
   <label for="e-stage">Stage</label><select id="e-stage" name="stage">${opt(STAGES, l.stage)}</select>
   <div class="row2"><div><label for="e-name">Contact name</label><input id="e-name" name="name" value="${esc(l.name||"")}"></div><div><label for="e-phone">Phone</label><input id="e-phone" name="phone" type="tel" value="${esc(l.phone||"")}"></div></div>
   <div class="row2"><div><label for="e-email">Email</label><input id="e-email" name="email" type="email" value="${esc(l.email||"")}"></div><div><label for="e-res">Prospective resident</label><input id="e-res" name="resident" value="${esc(l.resident||"")}" placeholder="If different from contact"></div></div>
   <div class="row2"><div><label for="e-int">Interest</label><select id="e-int" name="interest">${opt(INTEREST, l.interest)}</select></div><div><label for="e-src">Source</label><select id="e-src" name="source">${opt(SOURCES, l.source)}</select></div></div>
   <div class="row2"><div><label for="e-pay">Payment</label><select id="e-pay" name="payer">${opt(PAYERS, l.payer||"")}</select></div><div><label for="e-tl">Timeline</label><input id="e-tl" name="timeline" value="${esc(l.timeline||"")}"></div></div>
   <div class="row2"><div><label for="e-own">Owner</label><input id="e-own" name="owner" value="${esc(l.owner || (id ? "" : (me.name||me.user)))}"></div><div><label for="e-next">Next follow-up</label><input id="e-next" name="next" type="date" value="${esc(l.next||"")}"></div></div>
   <div class="row2"><div><label for="e-tour">Tour date &amp; time</label><input id="e-tour" name="tour" type="datetime-local" value="${esc(l.tour||"")}"></div><div><label for="e-mi">Move-in date</label><input id="e-mi" name="movein" type="date" value="${esc(l.movein||"")}"></div></div>
   <label for="e-lost">If lost, why?</label><select id="e-lost" name="lost">${opt(["", "Chose another community", "Price", "Needs higher level of care", "Staying home", "Passed away", "No response", "Other"], l.lost||"")}</select>
   <label for="e-note">Add a note</label><textarea id="e-note" name="note" placeholder="Called, left voicemail…"></textarea>
   <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">${["Called – no answer, left voicemail", "Spoke with family", "Tour scheduled", "Sent pricing", "Sent UDALSA & contract"].map(t => `<button type="button" class="sbtn" data-quick="${esc(t)}">${esc(t)}</button>`).join("")}</div>
   <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:18px"><button class="btn go" type="submit">Save</button>${id ? `<button class="btn ghost" type="button" id="c-del" style="color:var(--warn)">Delete</button>` : ""}</div>
   <div class="err" role="alert"></div>
   ${(l.log||[]).length ? `<h3 style="margin-top:22px">History</h3><ol style="list-style:none;padding:0;margin:0;display:grid;gap:10px">${[...l.log].reverse().map(x => `<li style="border-left:3px solid var(--line);padding-left:10px"><div style="font-size:14px;color:var(--muted)">${esc(new Date(x.at).toLocaleString())} · ${esc(x.by)}</div>${esc(x.text)}</li>`).join("")}</ol>` : ""}
  </form></div>`;
  const f = d.querySelector("#c-f"), close = () => { d.innerHTML = ""; openId = null; };
  d.querySelector("#c-x").addEventListener("click", close);
  d.querySelector("#c-back").addEventListener("click", e => { if(e.target.id === "c-back") close(); });
  document.addEventListener("keydown", function esck(e){ if(e.key === "Escape"){ close(); document.removeEventListener("keydown", esck); } });
  f.querySelectorAll("[data-quick]").forEach(b => b.addEventListener("click", () => { f.note.value = b.dataset.quick; if(b.dataset.quick === "Tour scheduled") f.stage.value = "Tour Scheduled"; else if(f.stage.value === "New") f.stage.value = "Contacted"; }));
  const del = d.querySelector("#c-del");
  if(del) del.addEventListener("click", async () => {
    if(del.dataset.sure !== "1"){ del.dataset.sure = "1"; del.textContent = "Tap again to delete"; return; }
    await TT.leadsDB.remove(id); LEADS = LEADS.filter(x => x.id !== id); close(); main(); msg("Lead deleted.");
  });
  f.name.focus();
  f.addEventListener("submit", async e => {
    e.preventDefault();
    const v = Object.fromEntries(new FormData(f).entries()), now = new Date().toISOString(), by = me.name || me.user;
    if(!v.name && !v.phone){ f.querySelector(".err").textContent = "Add at least a name or phone number."; return; }
    const log = [...(l.log||[])];
    if(id && v.stage !== l.stage) log.push({at:now, by, text:`Stage: ${l.stage} → ${v.stage}`});
    if(v.note.trim()) log.push({at:now, by, text:v.note.trim()});
    if(!id) log.unshift({at:now, by, text:`Lead entered by ${by}`});
    delete v.note;
    const rec = {...l, ...v, id: id || TT.uid(), created: l.created, updated: now, log};
    try{ await TT.leadsDB.put(rec); const i = LEADS.findIndex(x => x.id === rec.id); if(i >= 0) LEADS[i] = rec; else LEADS.unshift(rec); close(); main(); msg("Saved."); }
    catch(x){ f.querySelector(".err").textContent = x.message; }
  });
}
function csvText(){
  const cols = ["created","name","phone","email","resident","interest","stage","source","payer","timeline","owner","next","tour","movein","lost"];
  const cell = v => `"${String(v ?? "").replace(/"/g, '""')}"`;
  return [[...cols, "history"].join(","), ...rows().map(l => [...cols.map(c => cell(l[c])), cell((l.log||[]).map(x => x.text).join(" | "))].join(","))].join("\n");
}
async function csv(){
  const t = csvText();
  try{ const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([t], {type:"text/csv"})); a.download = "timberdale-leads-" + TT.today() + ".csv"; a.click(); msg("CSV downloaded."); }
  catch(e){ try{ await navigator.clipboard.writeText(t); msg("CSV copied to clipboard."); }catch(x){ msg("Export was blocked by this browser."); } }
}
async function seed(){
  const h = n => new Date(Date.now() - n * 3600000).toISOString(), d = n => { const x = new Date(); x.setDate(x.getDate() + n); return x.getFullYear()+"-"+String(x.getMonth()+1).padStart(2,"0")+"-"+String(x.getDate()).padStart(2,"0"); };
  const S = [
   {name:"Karen Lindqvist", phone:"507-555-0142", resident:"Arlene (mother)", interest:"Memory Care", source:"Website", stage:"New", created:h(0.4), timeline:"Within 30 days", payer:"Long-term care insurance", note:"Mom wandered twice this month; wants to see the secured building."},
   {name:"Dale Hoffmann", phone:"507-555-0187", resident:"", interest:"Assisted Living", source:"Phone call", stage:"Contacted", created:h(30), next:d(0), payer:"Private pay", note:"Widower, still drives. Wants a Private Deluxe Suite and to bring his dog."},
   {name:"Steele County Human Services", phone:"507-555-0110", resident:"R.M.", interest:"Assisted Living", source:"County case manager", stage:"Assessment", created:h(120), next:d(-1), payer:"Elderly Waiver", note:"EW client, MnCHOICES done. Needs customized living rate sheet."},
   {name:"Jenny Ortiz", phone:"507-555-0163", resident:"Ramón (father)", interest:"Respite Care (short stay)", source:"Hospital / clinic referral", stage:"Tour Scheduled", created:h(52), tour:d(1)+"T14:00", next:d(1), payer:"Private pay", note:"Discharging from hospital, needs 2-week respite while family travels."},
   {name:"Paul & Ruth Becker", phone:"507-555-0129", resident:"Both", interest:"Assisted Living", source:"Family or resident referral", stage:"Toured", created:h(200), next:d(2), payer:"Private pay", note:"Toured Tuesday, loved the courtyard. Comparing with one other community."},
   {name:"Linda Sorensen", phone:"507-555-0175", resident:"Harold (husband)", interest:"Memory Care", source:"Google", stage:"Moved In", created:h(600), movein:d(-3), payer:"Long-term care insurance", note:"Moved into MC Private Suite."}];
  for(const s of S){ const r = {...s, id:TT.uid(), sample:true, updated:s.created, owner:me.name||me.user, log:[{at:s.created, by:"Sample", text:s.note}]}; delete r.note; await TT.leadsDB.put(r); LEADS.unshift(r); }
  main(); msg("Sample leads added.");
}
async function unseed(){ for(const l of LEADS.filter(l => l.sample)) await TT.leadsDB.remove(l.id); LEADS = LEADS.filter(l => !l.sample); main(); msg("Samples removed."); }
function msg(t){ const m = app.querySelector("#c-msg"); if(m){ m.textContent = t; setTimeout(() => { if(m.textContent === t) m.textContent = ""; }, 4000); } }

TT.requireStaff(async s => {
  me = s; shell();
  try{ LEADS = await TT.leadsDB.list(); }catch(e){ LEADS = []; msg(e.message); }
  main();
});
}
