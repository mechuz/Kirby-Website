// Timberdale Trace — "Ask us" chat assistant (same as Kirby Gate's, with Timberdale's facts).
// Answers common questions from the facts published on this site (no AI service,
// nothing sent anywhere until a visitor chooses to leave their number), and points
// every conversation toward a tour or a callback. Callback requests are saved as
// leads in the Lead Tracker.
(function () {
  if (window.kgChat) return;
  if (document.body && document.body.getAttribute("data-page") === "team") return; // staff page: no family chat
  window.kgChat = true;

  var MAIN = '<a href="tel:5074468600">(507) 446-8600</a>';
  var TOUR = { label: "Book a tour", href: "/timberdale-trace/visit/" };
  var PLANS = { label: "See floor plans", href: "/timberdale-trace/floor-plans/" };
  var CALLBACK = { label: "Have someone call me", action: "callback" };

  var KB = [
    { k: ["price", "cost", "rate", "rates", "how much", "fee", "fees", "expensive", "afford", "monthly", "pricing", "charge"],
      a: 'Pricing depends on the suite and the care your loved one needs, which our nurse sets out in a service plan after an assessment. Leave your number and we&rsquo;ll go over current rates, or see our <a href="/timberdale-trace/floor-plans/">floor plans</a>.',
      b: [CALLBACK, PLANS] },
    { k: ["medicaid", "medical assistance", "waiver", "elderly waiver", "cadi", "housing support", "insurance", "long-term care insurance", "ltc", " va ", "veteran", "pay for", "private pay", "accept"],
      a: 'Families pay with private funds, long-term care insurance and, for those who qualify, Minnesota&rsquo;s Elderly Waiver, CADI or Brain Injury waivers and Housing Support. Our guide to <a href="/timberdale-trace/paying-for-senior-living/">paying for senior living</a> explains each one.',
      b: [CALLBACK, TOUR] },
    { k: ["medicare"],
      a: 'Medicare does not pay rent, meals or daily personal care in assisted living or memory care. It still covers doctor visits, therapy, hospital care and prescriptions (Part D). See <a href="/timberdale-trace/paying-for-senior-living/#medicare">Does Medicare pay?</a>',
      b: [CALLBACK, TOUR] },
    { k: ["available", "availability", "opening", "openings", "vacancy", "vacancies", "room open", "space", "waitlist", "waiting list", "move in", "move-in"],
      a: 'Availability changes week to week. Call ' + MAIN + ' or leave your number for today&rsquo;s openings in assisted living (334 Cedardale) and memory care (364 Cedardale).',
      b: [CALLBACK, PLANS] },
    { k: ["tour", "visit us", "see the", "come by", "stop by", "look around", "appointment", "lunch"],
      a: 'Private tours of both buildings are available by appointment, and you are welcome to stay for a meal. <a href="/timberdale-trace/visit/">Book online</a> in three taps or call ' + MAIN + '.',
      b: [TOUR, CALLBACK] },
    { k: ["memory", "dementia", "alzheimer", "alzheimers", "confused", "wander", "forget"],
      a: '<a href="/timberdale-trace/memory-care/">Memory care</a> is in its own secure, single-story building at 364 Cedardale Dr. SE, licensed in Minnesota as an Assisted Living Facility with Dementia Care. Associates are trained in dementia care, and days follow familiar routines.',
      b: [TOUR, CALLBACK] },
    { k: ["assisted living", "help with", "bathing", "dressing", "daily living", "personal care", "independent"],
      a: '<a href="/timberdale-trace/assisted-living/">Assisted living</a> at 334 Cedardale Dr. SE offers private suites with help when you want it: medication management, bathing and dressing support, meals, housekeeping and transportation, with staff on site 24 hours a day.',
      b: [TOUR, PLANS] },
    { k: ["respite", "short term", "short-term", "short stay", "temporary", "trial", "after surgery", "after a hospital", "recover", "caregiver break", "vacation"],
      a: '<a href="/timberdale-trace/respite-care/">Respite stays</a> give a loved one a furnished suite with meals and care for a short time: after a hospital stay, while family caregivers take a break, or as a trial before moving in.',
      b: [CALLBACK, TOUR] },
    { k: ["assessment", "qualify", "eligible", "eligibility", "approved", "approval", "requirements", "accept my"],
      a: 'Before move-in or a respite stay, every resident completes an assessment with our nurse, who writes the service plan, as Minnesota requires.',
      b: [CALLBACK, TOUR] },
    { k: ["nursing home", "skilled nursing", "rehab", "hospital"],
      a: 'Timberdale Trace is licensed by the Minnesota Department of Health as assisted living (334) and assisted living with dementia care (364). It is not a nursing home or a skilled nursing facility, and it is not a Medicare-certified building.',
      b: [TOUR, CALLBACK] },
    { k: ["nurse", "staff", "24 hour", "24-hour", "caregiver", "medication", "medications", "pills", "care team"],
      a: 'Caring associates are on site 24 hours a day, 7 days a week. Medications are managed, and each resident has an individual service plan written by our nurse.',
      b: [TOUR, CALLBACK] },
    { k: ["food", "meal", "meals", "dining", "eat", "menu", "diet", "diabetic", "chef"],
      a: 'Meals are served restaurant-style, and special diets are planned by a registered dietitian.',
      b: [TOUR, CALLBACK] },
    { k: ["pet", "pets", "dog", "cat"],
      a: 'Timberdale Trace is pet friendly. Talk with us about your pet before move-in.',
      b: [TOUR, CALLBACK] },
    { k: ["visiting", "visit my", "visitors", "family visit", "visit hours", "visiting hours", "grandkids"],
      a: 'Families are always welcome to visit, share a meal and join activities. Call ahead to plan a visit around an event on the <a href="/timberdale-trace/activities-calendar/">activities calendar</a>.',
      b: [TOUR, CALLBACK] },
    { k: ["activity", "activities", "calendar", "events", "bingo", "music", "things to do", "outing", "outings", "church", "faith"],
      a: 'There is something on the <a href="/timberdale-trace/activities-calendar/">activities calendar</a> every day: music, games, exercise, crafts, outings around Owatonna and celebrations, plus memory care programs built around each person. Joining in is always a choice.',
      b: [TOUR, CALLBACK] },
    { k: ["transport", "transportation", "ride", "rides", "doctor appointment", "drive", "shuttle"],
      a: 'Scheduled local transportation is available for appointments and outings around Owatonna.',
      b: [TOUR, CALLBACK] },
    { k: ["laundry", "housekeeping", "clean", "wifi", "wi-fi", "included", "amenities", "salon", "barber", "hair"],
      a: 'Weekly housekeeping, linen and laundry are included, plus a beauty salon and barbershop, courtyards, gardens and walking paths. See all <a href="/timberdale-trace/amenities/">amenities &amp; services</a>.',
      b: [TOUR, PLANS] },
    { k: ["suite", "suites", "room", "rooms", "floor plan", "floor plans", "size", "square feet", "couple", "couples", "semi-private"],
      a: 'Assisted living has private suites (about 165 sq ft) and private deluxe suites (about 220 sq ft). Memory care has private suites (about 240 sq ft) and semi-private suites. Every building is single-story. See <a href="/timberdale-trace/floor-plans/">floor plans</a>.',
      b: [PLANS, TOUR] },
    { k: ["where", "address", "location", "located", "directions", "parking", "owatonna"],
      a: 'We are on Cedardale Drive SE in Owatonna, MN 55060: assisted living at 334 and memory care at 364. <a href="https://www.google.com/maps/dir/?api=1&amp;destination=334+Cedardale+Dr+SE+Owatonna+MN+55060" target="_blank" rel="noopener">Get directions</a>.',
      b: [TOUR, CALLBACK] },
    { k: ["job", "jobs", "career", "careers", "hiring", "employment", "work there", "apply for a job", "vendor", "cna", "looking for work", "resume", "work for you"],
      a: 'For employment, vendor and current-resident questions, please call our main line at ' + MAIN + '.',
      b: [] },
    { k: ["phone", "call", "number", "contact", "email", "talk to someone", "speak", "human", "person"],
      a: 'Call our main line at ' + MAIN + ', or leave your number and we&rsquo;ll call you.',
      b: [CALLBACK, TOUR] },
    { k: ["abuse", "neglect", "maltreatment", "report", "complaint", "ombudsman"],
      a: 'To report suspected maltreatment of a vulnerable adult, call the Minnesota Adult Abuse Reporting Center at 1-844-880-1574. The Ombudsman for Long-Term Care is at 1-800-657-3591.',
      b: [] }
  ];

  var GREETING = 'Hi! I can answer questions about care, suites, paying for care, respite stays and life at Timberdale Trace. What would you like to know?';
  var CHIPS = ["Pricing", "Does Medicare pay?", "Memory care", "Respite stays", "Pets", "Schedule a tour"];
  var FALLBACK = { a: 'I don&rsquo;t have a good answer for that one. Leave your number and our team will call you back, or call ' + MAIN + '.', b: [CALLBACK, TOUR] };

  function track(name, label) {
    if (typeof gtag === "function") gtag("event", name, { event_category: "chat", event_label: label || "" });
  }

  function find(text) {
    var t = " " + text.toLowerCase().replace(/[^a-z0-9' -]/g, " ") + " ";
    var best = null, score = 0;
    KB.forEach(function (e) {
      var s = 0;
      e.k.forEach(function (w) { if (t.indexOf(w.indexOf(" ") > -1 ? w : " " + w) > -1 || t.indexOf(w + " ") > -1) s += w.length; });
      if (s > score) { score = s; best = e; }
    });
    return best || FALLBACK;
  }

  var css = document.createElement("link");
  css.rel = "stylesheet"; css.href = "/timberdale-trace/assets/css/chat.css";
  document.head.appendChild(css);

  var launcher = document.createElement("button");
  launcher.type = "button"; launcher.className = "kgc-launch"; launcher.setAttribute("aria-expanded", "false");
  launcher.setAttribute("aria-controls", "kgc-panel");
  launcher.innerHTML = '<span aria-hidden="true">&#128172;</span> Questions? Ask us';

  var panel = document.createElement("section");
  panel.id = "kgc-panel"; panel.className = "kgc-panel"; panel.hidden = true;
  panel.setAttribute("role", "dialog"); panel.setAttribute("aria-label", "Ask Timberdale Trace");
  panel.innerHTML =
    '<header class="kgc-head"><strong>Ask Timberdale Trace</strong><button type="button" class="kgc-close" aria-label="Close chat">&times;</button></header>' +
    '<div class="kgc-log" aria-live="polite"></div>' +
    '<form class="kgc-input"><label class="kgc-sr" for="kgc-q">Your question</label>' +
    '<input id="kgc-q" type="text" autocomplete="off" placeholder="Type your question" maxlength="200">' +
    '<button type="submit">Send</button></form>' +
    '<p class="kgc-note">Automated answers from our website. For anything personal or medical, talk with our team.</p>';

  document.body.appendChild(launcher);
  // The launcher sits bottom-right and would cover the "Request a Call" button of the short
  // call-back form on phones. That form offers the same call back, so step aside while it
  // is on screen.
  var callMe = document.querySelector("form.call-me-form");
  if (callMe && "IntersectionObserver" in window) {
    new IntersectionObserver(function (entries) {
      launcher.classList.toggle("kgc-away", entries[entries.length - 1].isIntersecting);
    }).observe(callMe);
  }
  // The launcher floats over the page, so on a phone it can land on top of a hero button
  // (for example "Call (901) 753-3449" or "Schedule a Tour") or the last footer links. While
  // any link, button, form field or map is passing under its corner of the screen, it fades out
  // and lets taps through; it comes back as soon as that spot is clear.
  if ("IntersectionObserver" in window) {
    var under = new Set(), cornerIO = null;
    var watchCorner = function () {
      if (cornerIO) cornerIO.disconnect();
      under.clear(); launcher.classList.remove("kgc-step");
      // Measure where the launcher sits even while it is hidden for the call-back form.
      var cls = launcher.className;
      launcher.className = "kgc-launch";
      var r = launcher.getBoundingClientRect();
      launcher.className = cls;
      if (!r.width) return;
      var pad = 6;
      cornerIO = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) { if (e.isIntersecting) under.add(e.target); else under.delete(e.target); });
        launcher.classList.toggle("kgc-step", under.size > 0);
      }, { rootMargin: "-" + Math.max(0, Math.floor(r.top - pad)) + "px 0px 0px -" + Math.max(0, Math.floor(r.left - pad)) + "px" });
      document.querySelectorAll("a[href], button, input, select, textarea, label, iframe").forEach(function (el) {
        if (el !== launcher && !panel.contains(el)) cornerIO.observe(el);
      });
    };
    var cornerTimer = null;
    var rewatch = function () { clearTimeout(cornerTimer); cornerTimer = setTimeout(watchCorner, 200); };
    if (document.readyState === "complete") watchCorner(); else window.addEventListener("load", watchCorner);
    window.addEventListener("resize", rewatch);
    window.addEventListener("orientationchange", rewatch);
  }
  document.body.appendChild(panel);
  var log = panel.querySelector(".kgc-log");
  var started = false;

  function bubble(html, who) {
    var d = document.createElement("div");
    d.className = "kgc-msg kgc-" + who;
    if (who === "user") d.textContent = html; else d.innerHTML = html;
    log.appendChild(d);
    log.scrollTop = log.scrollHeight;
    return d;
  }

  function buttons(list) {
    if (!list || !list.length) return;
    var row = document.createElement("div");
    row.className = "kgc-actions";
    list.forEach(function (b) {
      var el;
      if (b.href) {
        el = document.createElement("a"); el.href = b.href; el.className = "kgc-btn";
        el.addEventListener("click", function () { track("chat_cta", b.label); });
      } else {
        el = document.createElement("button"); el.type = "button"; el.className = "kgc-btn";
        el.addEventListener("click", function () { track("chat_cta", b.label); callbackForm(); });
      }
      el.textContent = b.label;
      row.appendChild(el);
    });
    log.appendChild(row);
    log.scrollTop = log.scrollHeight;
  }

  function chips() {
    var row = document.createElement("div");
    row.className = "kgc-chips";
    CHIPS.forEach(function (c) {
      var el = document.createElement("button");
      el.type = "button"; el.className = "kgc-chip"; el.textContent = c;
      el.addEventListener("click", function () { ask(c); });
      row.appendChild(el);
    });
    log.appendChild(row);
  }

  function ask(q) {
    q = (q || "").trim();
    if (!q) return;
    bubble(q, "user");
    var hit = find(q === "Pricing" ? "price" : q === "Does Medicare pay?" ? "medicare" : q);
    track("chat_question", hit === FALLBACK ? "unanswered" : hit.k[0]);
    setTimeout(function () { bubble(hit.a, "bot"); buttons(hit.b); }, 250);
  }

  function callbackForm() {
    if (log.querySelector(".kgc-form")) { log.querySelector(".kgc-form input").focus(); return; }
    bubble("Leave your name and number and our team will call you, usually the same day.", "bot");
    var f = document.createElement("form");
    f.className = "kgc-form"; f.noValidate = true;
    f.innerHTML =
      '<label class="kgc-sr" for="kgc-name">Name</label><input id="kgc-name" name="name" required autocomplete="name" placeholder="Your name">' +
      '<label class="kgc-sr" for="kgc-phone">Phone</label><input id="kgc-phone" name="phone" type="tel" required autocomplete="tel" placeholder="Phone number">' +
      '<select name="who" required aria-label="I am"><option value="">I am&hellip;</option><option>Looking for care for a family member</option><option>Looking for care for myself</option><option>A hospital, doctor or care professional</option><option value="job">Looking for a job</option><option value="vendor">A vendor or business</option></select>' +
      '<select name="interest" aria-label="Interested in"><option>Assisted Living</option><option>Memory Care</option><option>Respite Care (short stay)</option><option>Rates &amp; Availability</option><option>Scheduling a Tour</option></select>' +
      '<button type="submit" class="kgc-btn">Request a call</button>';
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      var name = f.name.value.trim(), phone = f.phone.value.trim(), who = f.who.value;
      if (!name || phone.replace(/\D/g, "").length < 10 || !who) { bubble("Please add your name, a phone number and who you are.", "bot"); return; }
      if (who === "job" || who === "vendor") { f.remove(); bubble("Thanks! For jobs and vendor questions, please call our main line at " + MAIN + ".", "bot"); return; }
      var qs = Array.prototype.map.call(log.querySelectorAll(".kgc-user"), function (n) { return n.textContent; }).join(" | ").slice(0, 500);
      f.querySelector("button").disabled = true;
      var done = function () { f.remove(); bubble("Thank you, " + name.split(" ")[0] + ". Someone from Timberdale Trace will call you shortly. If it's urgent, call " + MAIN + ".", "bot"); };
      (window.TT && window.TT.addLead ? window.TT.addLead({ name: name, phone: phone, who: who, interest: f.interest.value, source: "Website chat", page: location.pathname, message: qs ? "Chat questions: " + qs : "" }) : Promise.resolve())
        .then(done, function () { f.querySelector("button").disabled = false; bubble("Sorry, that didn't send. Please call " + MAIN + ".", "bot"); });
    });
    log.appendChild(f);
    log.scrollTop = log.scrollHeight;
    f.querySelector("#kgc-name").focus();
  }

  function open() {
    panel.hidden = false; launcher.setAttribute("aria-expanded", "true"); launcher.classList.add("kgc-open");
    if (!started) { started = true; bubble(GREETING, "bot"); chips(); track("chat_open", location.pathname); }
    setTimeout(function () { panel.querySelector("#kgc-q").focus(); }, 50);
  }
  function close() {
    panel.hidden = true; launcher.setAttribute("aria-expanded", "false"); launcher.classList.remove("kgc-open");
    launcher.focus();
  }

  launcher.addEventListener("click", function () { panel.hidden ? open() : close(); });
  panel.querySelector(".kgc-close").addEventListener("click", close);
  panel.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });
  panel.querySelector(".kgc-input").addEventListener("submit", function (e) {
    e.preventDefault();
    var i = panel.querySelector("#kgc-q");
    ask(i.value); i.value = "";
  });
})();
