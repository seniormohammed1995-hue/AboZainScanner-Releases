// ===== صفحة التسجيل لنسخة الأندرويد =====
// التسجيلات بتروح لـ Google Form (الإعدادات في config.js ← android).
// لو الفورم لسه متظبطش، التسجيل بيفتح واتساب برسالة جاهزة فيها البيانات.
(function () {
  "use strict";
  var C = window.SITE_CONFIG || {};
  var A = C.android || {};
  var PAGE = "https://seniormohammed1995-hue.github.io/AboZainScanner-Releases/android.html";
  var DONE_KEY = "zain_android_signup";

  function $(id) { return document.getElementById(id); }

  $("yr").textContent = new Date().getFullYear();
  $("owner").textContent = C.ownerName || "";

  // ---- المحافظات ----
  var GOVS = ["القاهرة", "الجيزة", "الإسكندرية", "القليوبية", "الشرقية", "الدقهلية", "الغربية", "المنوفية",
    "البحيرة", "كفر الشيخ", "دمياط", "بورسعيد", "الإسماعيلية", "السويس", "الفيوم", "بني سويف", "المنيا",
    "أسيوط", "سوهاج", "قنا", "الأقصر", "أسوان", "البحر الأحمر", "الوادي الجديد", "مطروح", "شمال سيناء",
    "جنوب سيناء", "من بره مصر"];
  var sel = $("f-gov");
  GOVS.forEach(function (g) {
    var o = document.createElement("option");
    o.value = o.textContent = g;
    sel.appendChild(o);
  });

  // ---- الاختيارات (chips) ----
  var chips = $("f-use");
  chips.addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (!b) return;
    b.classList.toggle("on");
    b.setAttribute("aria-pressed", b.classList.contains("on"));
    progress();
  });
  function uses() {
    return Array.prototype.map.call(chips.querySelectorAll("button.on"), function (b) { return b.dataset.v; });
  }

  // ---- التحقق من الإيميل ----
  var TYPOS = { "gmial.com": 1, "gmal.com": 1, "gmai.com": 1, "gmail.co": 1, "gmail.con": 1, "gamil.com": 1, "gmail.cm": 1, "gmaill.com": 1, "gimal.com": 1, "gmail.om": 1 };
  function checkEmail(v) {
    v = v.trim().toLowerCase();
    if (!v) return "اكتب إيميل الـ Gmail بتاعك";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) return "الإيميل مكتوب غلط، راجعه تاني";
    var dom = v.split("@")[1];
    if (TYPOS[dom]) return "تقصد " + v.split("@")[0] + "@gmail.com ؟";
    if (dom !== "gmail.com" && dom !== "googlemail.com") return "لازم يكون Gmail (حساب جوجل اللي على موبايلك) عشان جوجل بلاي يسمحلك تجرّب";
    return "";
  }
  var email = $("f-email"), eErr = $("e-email");
  function showErr(msg) {
    eErr.textContent = msg;
    eErr.hidden = !msg;
    email.classList.toggle("bad", !!msg);
  }
  email.addEventListener("blur", function () { if (email.value) showErr(checkEmail(email.value)); });
  email.addEventListener("input", function () { if (!email.classList.contains("bad")) { progress(); return; } showErr(checkEmail(email.value)); progress(); });

  // شريط التقدم: بيتملي لما الإيميل يبقى صح
  var bars = document.querySelectorAll(".steps i");
  function progress() {
    bars[1].classList.toggle("on", !checkEmail(email.value));
  }

  // ---- مصدر الزيارة (نفس منطق track.js) ----
  function source() {
    try {
      var q = new URLSearchParams(location.search);
      var s = q.get("utm_source") || q.get("ref") || sessionStorage.getItem("abozain_src") || "direct";
      var c = q.get("utm_campaign") || "";
      return (s + (c && s.indexOf("-") < 0 ? "-" + c : "")).toLowerCase().replace(/[^a-z0-9_-]/g, "").slice(0, 40) || "direct";
    } catch (e) { return "direct"; }
  }

  function count(path, title) {
    var tries = 0;
    (function go() {
      if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: path, title: title, event: true });
      else if (tries++ < 20) setTimeout(go, 250);
    })();
  }

  // ---- الإرسال ----
  var form = $("a-form"), btn = $("f-submit");
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var msg = checkEmail(email.value);
    showErr(msg);
    if (msg) { email.focus(); return; }

    var data = {
      name: $("f-name").value.trim(),
      email: email.value.trim().toLowerCase(),
      gov: sel.value,
      use: uses().join("، "),
      tester: $("f-tester").checked ? "أيوه" : "لأ",
      source: source()
    };
    var src = data.source;
    count("android/signup/" + src, "تسجيل أندرويد من " + src);

    var F = A.form || {};
    if (A.formAction && F.email) {
      btn.disabled = true;
      btn.querySelector(".spin").hidden = false;
      var fd = new FormData();
      Object.keys(F).forEach(function (k) { if (F[k] && data[k] !== undefined) fd.append(F[k], data[k]); });
      fetch(A.formAction, { method: "POST", mode: "no-cors", body: fd })
        .then(function () { done(data); })
        .catch(function () { done(data); })
        .then(function () { btn.disabled = false; btn.querySelector(".spin").hidden = true; });
    } else {
      // بديل مؤقت لحد ما الفورم يتظبط: رسالة واتساب جاهزة
      var lines = ["عاوز أسجّل في نسخة الأندرويد من زين سكانر 📱",
        "الاسم: " + (data.name || "-"),
        "الإيميل: " + data.email,
        "المحافظة: " + (data.gov || "-"),
        "هستخدمه في: " + (data.use || "-"),
        "عاوز أبقى من المجرّبين: " + data.tester];
      if (C.whatsapp) window.open("https://wa.me/" + C.whatsapp + "?text=" + encodeURIComponent(lines.join("\n")), "_blank", "noopener");
      done(data);
    }
  });

  function done(data, quiet) {
    try { localStorage.setItem(DONE_KEY, JSON.stringify({ name: data.name || "", t: Date.now() })); } catch (e) {}
    form.hidden = true;
    $("a-done").hidden = false;
    if (data.name) $("done-title").textContent = "تمام يا " + data.name + "، اتسجّلت!";
    if (!quiet) {
      confetti();
      $("a-done").scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  // ---- المشاركة ----
  var shareUrl = PAGE + "?utm_source=share";
  var shareText = "زين سكانر جاي على الأندرويد 📱 برنامج مسح المستندات المجاني اللي الكل بيتكلم عليه. سجّل وكن من أول المجرّبين:";
  $("sh-wa").href = "https://wa.me/?text=" + encodeURIComponent(shareText + "\n" + PAGE + "?utm_source=wa-share");
  $("sh-fb").href = "https://www.facebook.com/sharer/sharer.php?u=" + encodeURIComponent(PAGE + "?utm_source=fb-share");
  $("sh-copy").addEventListener("click", function () {
    var b = this;
    function ok() { b.textContent = "اتنسخ ✓"; setTimeout(function () { b.textContent = "انسخ اللينك"; }, 1800); }
    if (navigator.clipboard) navigator.clipboard.writeText(shareUrl).then(ok, ok); else ok();
  });
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("#sh-wa, #sh-fb, #sh-copy");
    if (a) count("android/share/" + a.id.replace("sh-", ""), "مشاركة صفحة الأندرويد");
  });

  // ---- كونفيتي ----
  function confetti() {
    if (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var box = document.createElement("div");
    box.className = "confetti";
    var colors = ["#F97316", "#FBBF24", "#22C55E", "#38BDF8", "#fff"];
    for (var i = 0; i < 90; i++) {
      var p = document.createElement("i");
      p.style.left = Math.random() * 100 + "vw";
      p.style.background = colors[i % colors.length];
      p.style.animationDuration = (1.8 + Math.random() * 1.8) + "s";
      p.style.animationDelay = (Math.random() * 0.5) + "s";
      p.style.transform = "rotate(" + Math.random() * 360 + "deg)";
      box.appendChild(p);
    }
    document.body.appendChild(box);
    setTimeout(function () { box.remove(); }, 4500);
  }

  $("again").addEventListener("click", function () {
    try { localStorage.removeItem(DONE_KEY); } catch (e) {}
    form.reset();
    Array.prototype.forEach.call(chips.querySelectorAll("button.on"), function (b) { b.classList.remove("on"); });
    progress();
    $("a-done").hidden = true;
    form.hidden = false;
    email.focus();
  });

  // لو سجّل قبل كده، نوريله شاشة «اتسجّلت» على طول
  try {
    var prev = JSON.parse(localStorage.getItem(DONE_KEY) || "null");
    if (prev) done({ name: prev.name }, true);
  } catch (e) {}
})();
