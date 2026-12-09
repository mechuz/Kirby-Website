{
const C = window.TT_CONFIG || {};
/* nav */
const burger = document.querySelector(".burger"), menu = document.querySelector(".menu");
if(burger && menu){
  burger.addEventListener("click", () => { const o = menu.classList.toggle("open"); burger.setAttribute("aria-expanded", o); });
}
document.querySelectorAll(".menu > li > button").forEach(b => b.addEventListener("click", () => {
  const li = b.parentElement, o = !li.classList.contains("open");
  document.querySelectorAll(".menu > li.open").forEach(x => x.classList.remove("open"));
  li.classList.toggle("open", o); b.setAttribute("aria-expanded", o);
}));
document.addEventListener("click", e => { if(!e.target.closest(".menu")) document.querySelectorAll(".menu > li.open").forEach(x => x.classList.remove("open")); });

/* config-driven bits */
document.querySelectorAll("[data-phone]").forEach(a => { a.textContent = a.dataset.phone === "call" ? "Call " + C.phone : C.phone; if(a.tagName === "A") a.href = "tel:" + C.phoneTel; });
document.querySelectorAll("[data-email]").forEach(el => { if(C.email){ el.innerHTML = `<a href="mailto:${C.email}">${C.email}</a>`; } else el.remove(); });
document.querySelectorAll("[data-cfg-link]").forEach(a => { const u = C[a.dataset.cfgLink]; if(u) a.href = u; else (a.closest("li") || a).remove(); });
if(C.evenline && C.evenline.enabled){
  document.querySelectorAll("[data-evenline]").forEach(el => { el.hidden = false; const t = el.querySelector("[data-evl-text]"); if(t) t.textContent = C.evenline.label; const n = el.querySelector("[data-evl-line]"); if(n && C.evenline.line){ n.textContent = C.evenline.line; n.href = "tel:" + C.evenline.line.replace(/[^\d+]/g,""); } });
}
document.querySelectorAll("[data-year]").forEach(el => el.textContent = new Date().getFullYear());

/* prefill from ?interest= */
const qs = new URLSearchParams(location.search);
const want = qs.get("interest");
if(want){ document.querySelectorAll("select[name=interest]").forEach(s => { const o = [...s.options].find(o => o.value.toLowerCase().startsWith(want.toLowerCase())); if(o) s.value = o.value; }); }

/* lead forms → CRM */
document.querySelectorAll("form[data-lead]").forEach(f => f.addEventListener("submit", async e => {
  e.preventDefault();
  const btn = f.querySelector("button[type=submit]"), ok = f.querySelector(".ok");
  const d = Object.fromEntries(new FormData(f).entries());
  if(!d.name || !d.phone){ ok.textContent = "Please add your name and phone number."; ok.classList.add("show"); return; }
  btn.disabled = true;
  try{
    await window.TT.addLead({...d, sms: !!d.sms, source: qs.get("utm_source") || "Website", page: f.dataset.lead});
    ok.textContent = "Thank you, " + d.name.split(" ")[0] + ". Someone from Timberdale Trace will call you shortly. If it's urgent, call " + C.phone + ".";
    f.reset();
  }catch(x){
    ok.textContent = "Sorry, that didn't send. Please call us at " + C.phone + ".";
  }
  ok.classList.add("show"); btn.disabled = false;
}));

/* gallery arrows */
document.querySelectorAll("[data-gal]").forEach(nav => {
  const g = document.getElementById(nav.dataset.gal);
  const step = d => g.scrollBy({left: d * g.clientWidth * .8, behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth"});
  nav.querySelector(".prev").addEventListener("click", () => step(-1));
  nav.querySelector(".next").addEventListener("click", () => step(1));
  g.addEventListener("keydown", e => { if(e.key === "ArrowRight") step(1); if(e.key === "ArrowLeft") step(-1); });
});
}
