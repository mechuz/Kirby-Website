{
const C = window.TT_CONFIG || {};
/* nav (same markup and behaviour as kirbygateliving.com) */
const toggle = document.querySelector(".nav-toggle"), nav = document.querySelector(".main-nav");
if(toggle && nav) toggle.addEventListener("click", () => { const o = nav.classList.toggle("open"); toggle.setAttribute("aria-expanded", o ? "true" : "false"); });
document.querySelectorAll(".has-sub > button").forEach(b => b.addEventListener("click", () => {
  const li = b.parentElement, o = !li.classList.contains("open");
  document.querySelectorAll(".has-sub.open").forEach(x => { if(x !== li) x.classList.remove("open"); });
  li.classList.toggle("open", o); b.setAttribute("aria-expanded", o ? "true" : "false");
}));
document.addEventListener("click", e => { if(!e.target.closest(".has-sub")) document.querySelectorAll(".has-sub.open").forEach(x => x.classList.remove("open")); });

/* config-driven bits */
document.querySelectorAll("[data-phone]").forEach(a => { if(a.dataset.phone !== "keep") a.textContent = a.dataset.phone === "call" ? "Call " + C.phone : C.phone; if(a.tagName === "A") a.href = "tel:" + C.phoneTel; });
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
  const btn = f.querySelector("button[type=submit]"), ok = f.querySelector(".lead-ok, .ok");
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

}

/* Image lightbox (same as Kirby Gate): click to expand floor plans and photos. */
(function () {
  var targets = document.querySelectorAll(".fp-media img, .two-col > img, [data-zoom]");
  if (!targets.length) return;
  var box = document.createElement("div");
  box.className = "lightbox"; box.setAttribute("role", "dialog"); box.setAttribute("aria-modal", "true");
  box.innerHTML = '<button class="lightbox-close" aria-label="Close image">×</button><figure style="margin:0;display:contents"><img alt=""><figcaption></figcaption></figure>';
  document.body.appendChild(box);
  var big = box.querySelector("img"), cap = box.querySelector("figcaption"), lastFocus = null;
  function close() { box.classList.remove("open"); document.body.style.overflow = ""; if (lastFocus) lastFocus.focus(); }
  box.addEventListener("click", function (e) { if (e.target === box || e.target.classList.contains("lightbox-close") || e.target === big) close(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && box.classList.contains("open")) close(); });
  targets.forEach(function (img) {
    img.classList.add("zoomable"); img.setAttribute("tabindex", "0"); img.setAttribute("role", "button");
    img.setAttribute("aria-label", "Expand image: " + (img.alt || "photo"));
    function open() {
      lastFocus = img; big.src = img.currentSrc || img.src; big.alt = img.alt || ""; cap.textContent = img.alt || "";
      box.classList.add("open"); document.body.style.overflow = "hidden"; box.querySelector(".lightbox-close").focus();
    }
    img.addEventListener("click", open);
    img.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
  });
})();

/* Interactive floor plan tabs on /floor-plans/ (same as Kirby Gate). */
(function () {
  var tabs = document.querySelectorAll(".fp-tabs button");
  tabs.forEach(function (btn) {
    btn.addEventListener("click", function () {
      tabs.forEach(function (b) { b.setAttribute("aria-selected", b === btn ? "true" : "false"); });
      document.querySelectorAll(".fp-panel").forEach(function (p) {
        if (p.id === "fp-" + btn.dataset.fp) p.removeAttribute("hidden"); else p.setAttribute("hidden", "");
      });
    });
  });
})();
