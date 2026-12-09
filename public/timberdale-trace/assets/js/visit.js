// Book Your Visit (/visit/): pick a day and time in three taps (same flow as Kirby Gate).
// Bookings are saved as a lead in the Lead Tracker with the visit date and time,
// stage "Tour scheduled", and a follow-up on the visit day.
(function () {
  "use strict";
  var TIMES = ["10:00 AM", "11:30 AM", "1:00 PM", "2:30 PM", "4:00 PM"];
  var CLOSED = { "2026-11-26": 1, "2026-12-25": 1, "2027-01-01": 1 }; // holidays: no tours
  var DAYS_AHEAD = 10;
  var C = window.TT_CONFIG || {};
  var q = new URLSearchParams(location.search);
  var loaded = Date.now(), day = "", time = "", dayLabel = "";
  var $ = function (id) { return document.getElementById(id); };

  function chip(label, value, group, onPick) {
    var b = document.createElement("button");
    b.type = "button"; b.className = "kv-chip"; b.setAttribute("role", "radio"); b.setAttribute("aria-checked", "false");
    b.textContent = label;
    b.addEventListener("click", function () {
      Array.prototype.forEach.call(group.children, function (c) { c.setAttribute("aria-checked", "false"); });
      b.setAttribute("aria-checked", "true"); onPick(value, label);
    });
    group.appendChild(b);
  }
  function iso(d) { return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); }
  var days = $("kv-days"), d = new Date(); d.setHours(12, 0, 0, 0);
  for (var i = 1, added = 0; added < DAYS_AHEAD && i < 30; i++) {
    var dd = new Date(d.getTime() + i * 864e5);
    if (CLOSED[iso(dd)]) continue;
    chip(dd.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" }), iso(dd), days, function (v, l) { day = v; dayLabel = l; });
    added++;
  }
  TIMES.forEach(function (t) { chip(t, t, $("kv-times"), function (v) { time = v; }); });
  function msg(t) { $("kv-msg").textContent = t || ""; }
  function booked(name) {
    $("kv-form-wrap").hidden = true; $("kv-done").hidden = false;
    $("kv-done-title").textContent = (name.split(" ")[0] || "Thank you") + ", you're booked!";
    $("kv-done-text").textContent = "We'll see you " + dayLabel + " at " + time + ".";
    window.scrollTo(0, 0);
  }
  $("kv-form").addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (!day) { msg("Please pick a day."); return; }
    if (!time) { msg("Please pick a time."); return; }
    var name = $("kv-name").value.trim(), phone = $("kv-phone").value.trim();
    if (!name) { msg("Please enter your name."); return; }
    if (phone.replace(/\D/g, "").length < 10) { msg("Please enter a phone number so we can confirm."); return; }
    if ($("kv-hp").value || Date.now() - loaded < 2000) { booked(name); return; } // bots: show success, save nothing
    var btn = $("kv-submit"); btn.disabled = true; btn.textContent = "Booking…"; msg("");
    window.TT.addLead({ name: name, phone: phone, interest: "Scheduling a Tour", source: q.get("utm_source") || "Website",
      page: "visit", next: day, stage: "Tour Scheduled", message: "Tour booked online for " + dayLabel + " at " + time + ". Call to confirm." })
      .then(function () { booked(name); })
      .catch(function () {
        btn.disabled = false; btn.textContent = "Book my visit";
        msg("Sorry, that didn't go through. Please call " + (C.phone || "(507) 446-8600") + " and we'll book it for you.");
      });
  });
})();
