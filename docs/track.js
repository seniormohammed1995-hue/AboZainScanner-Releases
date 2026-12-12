// ===== عدّاد الزيارات والتحميلات (GoatCounter: مجاني، بدون كوكيز، بدون بيانات شخصية) =====
// بيشتغل بس لو "goatcounter" في config.js مش فاضية.
(function () {
  "use strict";
  var C = window.SITE_CONFIG || {};
  var code = (C.goatcounter || "").trim();
  if (!code) return;

  // مصدر الزيارة من لينكات UTM (مثال: ?utm_source=fb&utm_campaign=desktop)
  // بيتحفظ طول الزيارة عشان ضغطة التحميل تتسجل باسم مصدرها.
  var SRC_KEY = "abozain_src";
  var src = "";
  try {
    var q = new URLSearchParams(location.search);
    // ?src=tiktok (لينكات الفيديوهات) أو utm_source أو ref
    var s = q.get("src") || q.get("utm_source") || q.get("ref") || "";
    var c = q.get("utm_campaign") || "";
    if (s) {
      src = (s + (c ? "-" + c : "")).toLowerCase().replace(/[^a-z0-9_-]/g, "").slice(0, 40);
      sessionStorage.setItem(SRC_KEY, src);
    } else {
      src = sessionStorage.getItem(SRC_KEY) || "";
    }
  } catch (e) {}
  if (!src) src = "direct";

  // تحميل سكربت العداد
  var sc = document.createElement("script");
  sc.async = true;
  sc.src = "https://gc.zgo.at/count.js";
  sc.setAttribute("data-goatcounter", "https://" + code + ".goatcounter.com/count");
  document.head.appendChild(sc);

  function platform(href) {
    if (/-mac-arm64\.dmg/i.test(href)) return "mac-apple";
    if (/-mac-intel\.dmg/i.test(href)) return "mac-intel";
    if (/-32bit\.exe/i.test(href)) return "win32";
    if (/\.exe/i.test(href)) return "win64";
    return "other";
  }

  // صفحة الهبوط (start.html) بتحط data-ev-prefix="lp/" عشان أحداثها تتفصل عن الصفحة الرئيسية
  var PFX = (document.documentElement.getAttribute("data-ev-prefix") || "").replace(/[^a-z0-9_\/-]/g, "");

  function send(path, title) {
    path = PFX + path;
    var tries = 0;
    (function go() {
      if (window.goatcounter && window.goatcounter.count) {
        window.goatcounter.count({ path: path, title: title, event: true });
      } else if (tries++ < 20) {
        setTimeout(go, 250);
      }
    })();
  }

  // متاح لـ mobile.js (شاشة «إنت على موبايل»)
  window.zsTrack = send;
  window.zsSrc = src;

  // كل ضغطة على لينك تحميل (حتى اللي بيتغير لآخر إصدار تلقائي)
  document.addEventListener("click", function (ev) {
    if (ev.target && ev.target.closest && ev.target.closest(".yt-play, #chapters button")) {
      send("video/tutorial-scan/" + src, "تشغيل فيديو الشرح من " + src);
      return;
    }
    // أي زرار عليه data-ev (مثلاً زرار الأندرويد «قريب» المقفول) بيتحسب باسمه
    var tagged = ev.target && ev.target.closest ? ev.target.closest("[data-ev]") : null;
    if (tagged) {
      var name = (tagged.getAttribute("data-ev") || "").replace(/[^a-z0-9_\/-]/g, "");
      if (name) { send(name + "/" + src, name + " من " + src); return; }
    }
    var a = ev.target && ev.target.closest ? ev.target.closest("a[href]") : null;
    if (!a) return;
    var href = a.getAttribute("href") || "";
    if (/\/releases\/download\//.test(href)) {
      var p = platform(href);
      send("download/" + p + "/" + src, "تحميل " + p + " من " + src);
    } else if (/wa\.me|api\.whatsapp\.com/.test(href)) {
      send("click/whatsapp/" + src, "ضغطة واتساب من " + src);
    } else if (/ipn\.eg/.test(href)) {
      send("click/instapay/" + src, "ضغطة إنستاباي من " + src);
    }
  }, true);
})();
