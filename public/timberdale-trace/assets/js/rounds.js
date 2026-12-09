{
const TT = window.TT, C = window.TT_CONFIG || {}, esc = TT.esc;
/* Department checklists for a Minnesota Assisted Living Facility (334) + Assisted Living Facility with Dementia Care (364). */
const DEPTS = [
 {id:"admin", name:"Administration", lead:"Executive Director", items:[
  "Walked both buildings (334 AL and 364 MC)", "Census confirmed for AL and MC; move-ins and move-outs noted",
  "Staffing matches schedule; open shifts covered", "Incident and maltreatment reports reviewed (MAARC within 24 hours)",
  "Complaints and family concerns logged and answered", "Required postings current (license, Bill of Rights, Ombudsman, MAARC)",
  "Inquiries and tours followed up in Lead Tracker"]},
 {id:"nursing", name:"Nursing / Clinical", lead:"Director of Health Services", items:[
  "Medication passes complete; MARs reviewed for gaps", "PRN use documented with reason and result",
  "Change-of-condition residents assessed; families and providers notified", "New orders and pharmacy deliveries processed",
  "Falls and incidents reviewed; interventions in place", "Hospital transfers and returns followed up",
  "Assessments and service plan reviews due this week on track"]},
 {id:"memory", name:"Memory Care (364)", lead:"Memory Care Coordinator", items:[
  "Exterior door alarms and secured entry tested — all sound", "Resident headcount verified each shift",
  "Elopement-risk residents checked; photos and plans current", "Behavior changes documented and reported to nurse",
  "Engagement program delivered as posted", "Courtyard gate and fence secure"]},
 {id:"dining", name:"Dining", lead:"Dining Services", items:[
  "Refrigerator and freezer temperatures logged", "Therapeutic and texture-modified diets served per dietitian",
  "Meals served on time in both buildings", "Food labeled, dated and stored correctly", "Dish machine temperature checked"]},
 {id:"house", name:"Housekeeping & Laundry", lead:"Housekeeping", items:[
  "Scheduled suites cleaned", "Linens and personal laundry returned", "Common areas, dining rooms and restrooms clean",
  "Chemicals locked and labeled", "Odor or pest concerns reported"]},
 {id:"maint", name:"Maintenance", lead:"Maintenance", items:[
  "Work orders closed or updated", "Hot water temperature checked", "Fire panel normal, no troubles",
  "Emergency call pendants and system tested", "Exits clear; walkways and entries free of snow and ice",
  "Exterior lighting and door closers working"]},
 {id:"life", name:"Life Enrichment", lead:"Activities", items:[
  "Today's activities delivered in AL and MC", "Attendance recorded", "Outings and transportation confirmed",
  "Calendar and family updates posted"]},
 {id:"office", name:"Business Office & Sales", lead:"Business Office", items:[
  "New inquiries entered in Lead Tracker", "Follow-ups due today completed", "Tours confirmed and assigned",
  "Move-in and move-out paperwork complete", "Waiver items (EW, CADI) sent to case managers", "Deposits and payments posted"]}
];
let ROUNDS = [], me = null, sel = DEPTS[0].id, view = TT.today();
const app = document.getElementById("app");
const due = () => { const [h,m] = (C.roundsDueTime||"14:30").split(":").map(Number); const d = new Date(); d.setHours(h,m,0,0); return d; };
const dueLabel = () => due().toLocaleTimeString([], {hour:"numeric", minute:"2-digit"});
const fmtT = iso => new Date(iso).toLocaleTimeString([], {hour:"numeric", minute:"2-digit"});
const onDay = d => ROUNDS.filter(r => r.date === d);
const latest = (d, dept) => onDay(d).filter(r => r.dept === dept).sort((a,b) => b.at.localeCompare(a.at))[0];

function shell(){
  app.innerHTML = `<div class="apphead"><div><h1>Daily Rounds</h1><p style="margin:4px 0 0;color:var(--muted)">Department heads: finish your checklist by ${esc(dueLabel())}. Issues go to the administrator.</p></div>
  <span>Signed in as <b>${esc(me.name||me.user)}</b> · <a href="/timberdale-trace/team/">Team portal</a> · <button class="sbtn" data-signout type="button">Sign out</button></span></div>
  <div class="toolbar"><label for="r-day" style="margin:0">Day</label><input type="date" id="r-day" value="${view}" style="flex:0 1 190px"><span id="r-clock"></span><button class="sbtn" id="r-copy" type="button">Copy day summary</button><span id="r-msg" role="status" style="color:var(--muted)"></span></div>
  <div class="kpis" id="r-board"></div>
  <div class="grid2" style="align-items:start;gap:24px"><div id="r-form"></div><div><h2 style="font-size:26px">Open issues</h2><div id="r-issues"></div><h2 style="font-size:26px;margin-top:26px">Last 14 days</h2><div id="r-hist" class="scroll"></div></div></div>`;
  app.querySelector("#r-day").addEventListener("change", e => { view = e.target.value || TT.today(); draw(); });
  app.querySelector("#r-copy").addEventListener("click", copy);
}
function board(){
  const late = new Date() > due() && view === TT.today();
  app.querySelector("#r-clock").innerHTML = view !== TT.today() ? `<span class="pill">Viewing ${esc(view)}</span>` : late ? `<span class="pill w">Past ${esc(dueLabel())} deadline</span>` : `<span class="pill g">Due today by ${esc(dueLabel())}</span>`;
  app.querySelector("#r-board").innerHTML = DEPTS.map(d => {
    const r = latest(view, d.id);
    const iss = r ? r.items.filter(i => i.s === "issue").length : 0;
    let st = r ? (r.late ? `<span class="pill w">Late · ${esc(fmtT(r.at))}</span>` : `<span class="pill g">Done · ${esc(fmtT(r.at))}</span>`) : (late ? `<span class="pill w">Missing</span>` : `<span class="pill">Not yet</span>`);
    return `<button class="kpi" type="button" data-pick="${d.id}" style="text-align:left;cursor:pointer;${sel===d.id?"outline:2px solid var(--pine)":""}"><span style="font-weight:700;color:var(--ink)">${esc(d.name)}</span><div style="margin:6px 0">${st}</div><span>${r ? esc(r.by) + (iss ? ` · <b style="color:var(--warn)">${iss} issue${iss>1?"s":""}</b>` : " · no issues") : esc(d.lead)}</span></button>`;
  }).join("");
  app.querySelectorAll("[data-pick]").forEach(b => b.addEventListener("click", () => { sel = b.dataset.pick; draw(); app.querySelector("#r-form").scrollIntoView({block:"start"}); }));
}
function form(){
  const d = DEPTS.find(x => x.id === sel), prev = latest(view, d.id);
  const st = prev ? Object.fromEntries(prev.items.map(i => [i.t, i])) : {};
  const box = app.querySelector("#r-form");
  box.innerHTML = `<form class="card" style="padding:22px" id="r-f" novalidate><h2 style="font-size:26px;margin-bottom:4px">${esc(d.name)}</h2>
  <p style="color:var(--muted);margin:0 0 6px">${prev ? "Submitted " + esc(fmtT(prev.at)) + " by " + esc(prev.by) + ". Submitting again replaces it." : "Mark every line, then submit."}</p>
  <label for="r-dept">Department</label><select id="r-dept">${DEPTS.map(x => `<option value="${x.id}" ${x.id===sel?"selected":""}>${esc(x.name)}</option>`).join("")}</select>
  <label for="r-by">Completed by</label><input id="r-by" value="${esc(prev ? prev.by : (me.name||me.user))}">
  <div style="display:grid;gap:10px;margin-top:16px">${d.items.map((t,i) => { const s = (st[t]||{}).s || ""; return `<fieldset style="border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:0"><legend style="padding:0 4px;font-weight:600;font-size:15px">${esc(t)}</legend>
   <div style="display:flex;gap:8px;flex-wrap:wrap">${[["ok","OK"],["issue","Issue"],["na","N/A"]].map(([v,l]) => `<label class="check" style="margin:0;font-weight:600"><input type="radio" name="i${i}" value="${v}" ${s===v?"checked":""}> ${l}</label>`).join("")}</div>
   <input name="n${i}" placeholder="What's wrong and what was done?" value="${esc((st[t]||{}).n||"")}" class="${s==="issue"?"":"hidden"}" style="margin-top:8px" aria-label="Issue note"></fieldset>`; }).join("")}</div>
  <label for="r-note">Anything else the administrator should know?</label><textarea id="r-note">${esc(prev ? prev.note : "")}</textarea>
  <button class="btn go" type="submit" style="margin-top:14px">Submit ${esc(d.name)} rounds</button><div class="err" role="alert"></div></form>`;
  const f = box.querySelector("#r-f");
  f.querySelector("#r-dept").addEventListener("change", e => { sel = e.target.value; draw(); });
  f.addEventListener("change", e => { if(e.target.type === "radio"){ const n = f.querySelector(`[name=n${e.target.name.slice(1)}]`); n.classList.toggle("hidden", e.target.value !== "issue"); if(e.target.value==="issue") n.focus(); } });
  f.addEventListener("submit", async e => {
    e.preventDefault();
    const err = f.querySelector(".err"); err.textContent = "";
    const items = d.items.map((t,i) => ({t, s:(f.querySelector(`[name=i${i}]:checked`)||{}).value||"", n:f.querySelector(`[name=n${i}]`).value.trim()}));
    const miss = items.filter(x => !x.s).length;
    if(miss){ err.textContent = `${miss} line${miss>1?"s":""} still need OK, Issue or N/A.`; return; }
    if(items.some(x => x.s === "issue" && !x.n)){ err.textContent = "Add a short note for each issue."; return; }
    const now = new Date();
    const r = {id: prev ? prev.id : TT.uid(), date:view, dept:d.id, deptName:d.name, by:f.querySelector("#r-by").value.trim() || me.user, at:now.toISOString(), late: view === TT.today() ? now > due() : false, items, note:f.querySelector("#r-note").value.trim(), resolved: prev ? (prev.resolved||{}) : {}};
    try{ await TT.addRound(r); const i = ROUNDS.findIndex(x => x.id === r.id); if(i>=0) ROUNDS[i] = r; else ROUNDS.push(r); msg(d.name + " rounds saved."); draw(); }
    catch(x){ err.textContent = x.message; }
  });
}
function issues(){
  const open = [];
  ROUNDS.filter(r => r.date >= addDays(TT.today(), -14)).forEach(r => r.items.forEach(i => { if(i.s === "issue" && !(r.resolved||{})[i.t]) open.push({r, i}); }));
  open.sort((a,b) => b.r.at.localeCompare(a.r.at));
  const el = app.querySelector("#r-issues");
  el.innerHTML = open.length ? open.map(({r,i},k) => `<div class="card" style="padding:12px 14px;margin-bottom:10px"><div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap"><b>${esc(r.deptName)}</b><span class="pill w">${esc(r.date)}</span></div><div style="margin:4px 0">${esc(i.t)}</div><div style="color:var(--muted);font-size:15px">${esc(i.n)} — ${esc(r.by)}</div><button class="sbtn" type="button" data-res="${k}" style="margin-top:8px">Mark resolved</button></div>`).join("") : `<p style="color:var(--muted)">No open issues in the last 14 days.</p>`;
  el.querySelectorAll("[data-res]").forEach(b => b.addEventListener("click", async () => {
    const {r,i} = open[+b.dataset.res]; const copy = {...r, resolved:{...(r.resolved||{}), [i.t]: {by:me.name||me.user, at:new Date().toISOString()}}};
    try{ await TT.roundsDB.put(copy); ROUNDS[ROUNDS.findIndex(x => x.id === r.id)] = copy; msg("Issue marked resolved."); draw(); }catch(x){ msg(x.message); }
  }));
}
function addDays(d, n){ const x = new Date(d + "T12:00:00"); x.setDate(x.getDate()+n); return x.getFullYear()+"-"+String(x.getMonth()+1).padStart(2,"0")+"-"+String(x.getDate()).padStart(2,"0"); }
function hist(){
  const days = Array.from({length:14}, (_,i) => addDays(TT.today(), -i));
  app.querySelector("#r-hist").innerHTML = `<table class="tbl" style="font-size:14px"><thead><tr><th>Day</th>${DEPTS.map(d => `<th title="${esc(d.name)}">${esc(d.name.split(/[ /(&]/)[0])}</th>`).join("")}</tr></thead><tbody>${days.map(day => `<tr><td class="nowrap"><button class="sbtn" type="button" data-day="${day}" style="min-height:34px;padding:4px 8px">${esc(day.slice(5))}</button></td>${DEPTS.map(d => { const r = latest(day, d.id); return `<td title="${r ? esc(r.by) : "missing"}">${r ? (r.items.some(i=>i.s==="issue") ? "⚠" : r.late ? "◔" : "✓") : "·"}</td>`; }).join("")}</tr>`).join("")}</tbody></table><p style="font-size:14px;color:var(--muted)">✓ on time · ◔ late · ⚠ issue reported · · not submitted</p>`;
  app.querySelectorAll("[data-day]").forEach(b => b.addEventListener("click", () => { view = b.dataset.day; app.querySelector("#r-day").value = view; draw(); }));
}
async function copy(){
  const lines = [`Timberdale Trace daily rounds ${view}`];
  DEPTS.forEach(d => { const r = latest(view, d.id); if(!r){ lines.push(`${d.name}: NOT SUBMITTED`); return; }
    const iss = r.items.filter(i => i.s === "issue"); lines.push(`${d.name}: ${r.late?"late":"done"} ${fmtT(r.at)} (${r.by})${iss.length ? "" : " — no issues"}`);
    iss.forEach(i => lines.push(`  ! ${i.t}: ${i.n}`)); if(r.note) lines.push(`  Note: ${r.note}`); });
  try{ await navigator.clipboard.writeText(lines.join("\n")); msg("Summary copied — paste it into a text or email."); }catch(e){ msg("Copy was blocked by this browser."); }
}
function msg(t){ const m = app.querySelector("#r-msg"); if(m){ m.textContent = t; setTimeout(() => { if(m.textContent === t) m.textContent = ""; }, 5000); } }
function draw(){ board(); form(); issues(); hist(); }

TT.requireStaff(async s => {
  me = s; shell();
  try{ ROUNDS = await TT.roundsDB.list(); }catch(e){ msg(e.message); ROUNDS = []; }
  draw();
});
}
