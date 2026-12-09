/* Timberdale Trace data layer: leads (CRM) + daily rounds + staff session.
   backend "local": browser storage. backend "supabase": shared Postgres with real staff accounts (see README + supabase.sql). */
(function(){
const C = window.TT_CONFIG || {};
const TT = window.TT = window.TT || {};
const LS = {
  get(k,d){ try{ const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; }catch(e){ return d; } },
  set(k,v){ try{ localStorage.setItem(k, JSON.stringify(v)); return true; }catch(e){ return false; } },
  del(k){ try{ localStorage.removeItem(k); sessionStorage.removeItem(k); }catch(e){} }
};
TT.LS = LS;
TT.esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
TT.uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2,7);
TT.today = () => { const d = new Date(); return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0"); };
TT.sha256 = async s => { const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join(""); };
TT.supa = () => C.backend === "supabase" && C.supabase && C.supabase.url && C.supabase.anonKey;

function hook(url, payload){
  if(!url) return;
  try{ fetch(url, {method:"POST", mode:"no-cors", headers:{"Content-Type":"text/plain"}, body: JSON.stringify(payload)}); }catch(e){}
}

/* ---------- session ---------- */
const SK = "tt.session";
TT.session = {
  get(){
    let s = null;
    try{ s = JSON.parse(sessionStorage.getItem(SK) || "null") || LS.get(SK, null); }catch(e){ s = LS.get(SK, null); }
    if(s && s.exp && Date.now() > s.exp){ LS.del(SK); return null; }
    return s;
  },
  save(s, keep){
    s.exp = Date.now() + (keep ? 180 : 1) * 86400000;
    try{ (keep ? localStorage : sessionStorage).setItem(SK, JSON.stringify(s)); }catch(e){}
  },
  clear(){ LS.del(SK); }
};
TT.signIn = async (user, pass, keep) => {
  user = (user||"").trim();
  if(TT.supa()){
    const r = await fetch(C.supabase.url + "/auth/v1/token?grant_type=password", {method:"POST", headers:{apikey:C.supabase.anonKey,"Content-Type":"application/json"}, body: JSON.stringify({email:user, password:pass})});
    if(!r.ok) throw new Error("That username or password didn't match.");
    const j = await r.json();
    TT.session.save({user, name:user.split("@")[0], token:j.access_token, refresh:j.refresh_token, tokExp: Date.now() + (j.expires_in||3600)*1000}, keep);
    return TT.session.get();
  }
  const h = await TT.sha256(pass || "");
  const m = (C.staff||[]).find(s => s.user.toLowerCase() === user.toLowerCase() && s.hash === h);
  if(!m) throw new Error("That username or password didn't match.");
  TT.session.save({user:m.user, name:m.name, role:m.role}, keep);
  return TT.session.get();
};
async function token(){
  const s = TT.session.get(); if(!s || !s.token) return null;
  if(s.tokExp && Date.now() > s.tokExp - 60000 && s.refresh){
    const r = await fetch(C.supabase.url + "/auth/v1/token?grant_type=refresh_token", {method:"POST", headers:{apikey:C.supabase.anonKey,"Content-Type":"application/json"}, body: JSON.stringify({refresh_token:s.refresh})});
    if(r.ok){ const j = await r.json(); s.token = j.access_token; s.refresh = j.refresh_token; s.tokExp = Date.now()+(j.expires_in||3600)*1000; TT.session.save(s, !!localStorage.getItem(SK)); }
  }
  return s.token;
}

/* Gate a staff page: shows the sign-in card until signed in, then calls start(session). */
TT.requireStaff = (start) => {
  const gate = document.getElementById("gate"), app = document.getElementById("app");
  const go = s => { gate.classList.add("hidden"); app.classList.remove("hidden"); const who = document.getElementById("who"); if(who) who.textContent = s.name || s.user; start(s); };
  const s = TT.session.get(); if(s){ go(s); return; }
  gate.classList.remove("hidden"); app.classList.add("hidden");
  const f = gate.querySelector("form");
  f.addEventListener("submit", async e => {
    e.preventDefault();
    const err = gate.querySelector(".err"); err.textContent = "";
    try{ go(await TT.signIn(f.user.value, f.pass.value, f.keep.checked)); }
    catch(x){ err.textContent = x.message || "Sign-in failed."; }
  });
};
document.addEventListener("click", e => { if(e.target.closest("[data-signout]")){ TT.session.clear(); location.reload(); } });

/* ---------- generic table store ---------- */
function table(name){
  const key = "tt." + name;
  return {
    async list(){
      if(TT.supa()){
        const t = await token();
        const r = await fetch(`${C.supabase.url}/rest/v1/${name}?select=id,data&order=created_at.desc`, {headers:{apikey:C.supabase.anonKey, Authorization:"Bearer "+(t||C.supabase.anonKey)}});
        if(!r.ok) throw new Error("Could not load " + name + " (" + r.status + ")");
        return (await r.json()).map(x => ({...x.data, id:x.id}));
      }
      return LS.get(key, []);
    },
    async put(row){
      if(TT.supa()){
        const t = await token();
        const r = await fetch(`${C.supabase.url}/rest/v1/${name}`, {method:"POST", headers:{apikey:C.supabase.anonKey, Authorization:"Bearer "+(t||C.supabase.anonKey), "Content-Type":"application/json", Prefer: t ? "resolution=merge-duplicates,return=minimal" : "return=minimal"}, body: JSON.stringify({id:row.id, data:row})});
        if(!r.ok) throw new Error("Could not save (" + r.status + ")");
        return row;
      }
      const all = LS.get(key, []); const i = all.findIndex(x => x.id === row.id);
      if(i >= 0) all[i] = row; else all.unshift(row);
      if(!LS.set(key, all)) throw new Error("This browser blocked saving.");
      return row;
    },
    async remove(id){
      if(TT.supa()){
        const t = await token();
        await fetch(`${C.supabase.url}/rest/v1/${name}?id=eq.${encodeURIComponent(id)}`, {method:"DELETE", headers:{apikey:C.supabase.anonKey, Authorization:"Bearer "+t}});
        return;
      }
      LS.set(key, LS.get(key, []).filter(x => x.id !== id));
    }
  };
}
TT.leadsDB = table("leads");
TT.roundsDB = table("rounds");

/* A new inquiry from the public website (or entered by staff). */
TT.addLead = async (f) => {
  const now = new Date().toISOString();
  const lead = {
    id: TT.uid(), created: now, updated: now, stage: f.stage||"New",
    name: f.name||"", phone: f.phone||"", email: f.email||"", who: f.who||"", interest: f.interest||"",
    resident: f.resident||"", timeline: f.timeline||"", payer: f.payer||"", source: f.source||"Website",
    page: f.page||"", owner: f.owner||"", next: f.next||"", sms: !!f.sms,
    log: [{at: now, by: f.by||"Website", text: f.message ? "Inquiry: " + f.message : "Inquiry received from " + (f.page||"website")}]
  };
  if(C.evenline && C.evenline.enabled) lead.evenline = true;
  await TT.leadsDB.put(lead);
  hook(C.leadWebhook, {type:"lead", ...lead});
  return lead;
};
TT.addRound = async (r) => { await TT.roundsDB.put(r); hook(C.roundsWebhook, {type:"round", ...r}); return r; };
})();
