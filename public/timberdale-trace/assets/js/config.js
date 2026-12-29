/* Timberdale Trace — site settings. Ownership edits this one file.
   Anything left as "" simply hides the related link or feature. */
window.TT_CONFIG = {
  phone: "507-446-8600",
  phoneTel: "+15074468600",
  email: "",                       // e.g. "info@timberdaletrace.com" — not published on the old site, ask ownership
  address: "334 & 364 Cedardale Dr. SE, Owatonna, MN 55060",
  mapsUrl: "https://www.google.com/maps/search/?api=1&query=334+Cedardale+Dr+SE+Owatonna+MN+55060",
  facebook: "https://www.facebook.com/TimberdaleTrace/",

  /* Staff links shown on Team Login. Fill in once ownership confirms which systems this building uses. */
  timeClockUrl: "",                // e.g. UKG Ready login used at Kirby Gate: https://secure2.entertimeonline.com/ta/XXXX.login
  residentPortalUrl: "",           // e.g. DoorLoop tenant portal
  ehrUrl: "",                      // eMAR / EHR login if any

  /* Evenline 24/7 line (Moses Agentic). When on, the site shows the line as answered day and night
     and website leads are tagged so Evenline can pick them up. Leave false until the line is live. */
  evenline: { enabled: false, line: "", label: "Call or text any time — we answer 24/7" },

  /* Where leads and Daily Rounds are stored.
     "local"    = this browser only (demo / single front-desk computer)
     "supabase" = shared database so every staff device sees the same leads and rounds (see README) */
  backend: "local",
  supabase: { url: "", anonKey: "" },
  /* Optional: also POST every new lead / submitted round as JSON to a webhook (Zapier, Make, Evenline intake). */
  leadWebhook: "",
  roundsWebhook: "",

  /* Staff sign-in. Passwords are stored as SHA-256 hashes. Generate one in the browser console:
     await TT.sha256("the-password")   — then paste the result below.
     Default demo login: frontdesk / timberdale  (CHANGE BEFORE GOING LIVE). */
  staff:[{user:"ezzy",name:"Ezzy",role:"owner",hash:"d439a1666ecedac824a21baa9a2c376b9be81c8401f7634e2800782737cfefe8"}],
  roundsDueTime: "14:30"
};
