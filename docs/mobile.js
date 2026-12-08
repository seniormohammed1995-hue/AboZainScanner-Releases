// ===== زوار الموبايل: البرنامج للكمبيوتر، فبدل ما ملف exe/dmg ينزل على الموبايل ويضيع،
// بنعرض شاشة صغيرة: ابعت اللينك لنفسك على واتساب / انسخ اللينك / سجّل في نسخة الأندرويد.
// «حمّل الملف برضه» موجودة لأي حد عاوز ينقل الملف بنفسه.
(function () {
  "use strict";
  var ua = navigator.userAgent || "";
  var ON_ANDROID = /Android/i.test(ua);
  var ON_IOS = /iPhone|iPad|iPod/i.test(ua);
  if (!ON_ANDROID && !ON_IOS) return;

  var SITE = "https://seniormohammed1995-hue.github.io/AboZainScanner-Releases/";
  var SELF_URL = SITE + "?utm_source=wa&utm_campaign=self";
  var COPY_URL = SITE + "?utm_source=copy&utm_campaign=self";
  var MSG = "زين سكانر: برنامج مجاني لمسح المستندات وأدوات PDF للكمبيوتر.\n" +
            "افتح اللينك ده من الكمبيوتر وحمّله من هناك 👇\n" + SELF_URL;
  var os = ON_ANDROID ? "android" : "ios";

  function src() { return window.zsSrc || "direct"; }
  function track(what, title) {
    if (window.zsTrack) window.zsTrack("mobile/" + what + "/" + os + "/" + src(), title + " (" + os + " من " + src() + ")");
  }
  function $(id) { return document.getElementById(id); }

  // تلميح تحت زرار التحميل الكبير
  var meta = $("dl-meta");
  if (meta) {
    meta.classList.add("m-hint");
    meta.textContent = "📱 إنت فاتح من الموبايل: البرنامج بيشتغل على الكمبيوتر. دوس «تحميل البرنامج» ونبعتلك اللينك على واتساب تفتحه من الكمبيوتر.";
    // app.js بيكتب dl-meta بعد ما يجيب الإصدارات، فنرجّع التلميح
    new MutationObserver(function () {
      if (meta.textContent.indexOf("📱") !== 0) {
        meta.textContent = "📱 إنت فاتح من الموبايل: البرنامج بيشتغل على الكمبيوتر. دوس «تحميل البرنامج» ونبعتلك اللينك على واتساب تفتحه من الكمبيوتر.";
      }
    }).observe(meta, { childList: true, characterData: true, subtree: true });
  }

  // الشاشة
  var box = document.createElement("div");
  box.className = "msheet";
  box.id = "msheet";
  box.hidden = true;
  box.setAttribute("role", "dialog");
  box.setAttribute("aria-modal", "true");
  box.setAttribute("aria-labelledby", "msheet-t");
  box.innerHTML =
    '<div class="msheet-bg" data-close></div>' +
    '<div class="msheet-card">' +
      '<button class="msheet-x" data-close aria-label="قفل">✕</button>' +
      '<div class="msheet-ic">💻</div>' +
      '<h3 id="msheet-t">البرنامج ده للكمبيوتر</h3>' +
      '<p>إنت فاتح من الموبايل، والملف ده مش هيشتغل عليه. ابعت اللينك لنفسك وافتحه من الكمبيوتر (ويندوز أو ماك).</p>' +
      '<a class="mbtn mbtn-wa" id="m-wa" href="https://wa.me/?text=' + encodeURIComponent(MSG) + '" target="_blank" rel="noopener">' +
        '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.2c-.2.6-1.3 1.2-1.8 1.3-.5 0-1 .2-3.3-.7-2.8-1.1-4.6-4-4.7-4.2-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.4 0 .5l-.3.5-.4.4c-.1.1-.3.3-.1.6.2.3.7 1.2 1.6 2 1.1 1 2 1.3 2.3 1.4.3.1.5.1.6-.1l.9-1c.2-.3.4-.2.6-.1l1.9.9c.3.1.5.2.5.3.1.2.1.7-.1 1.2z"/></svg>' +
        'ابعت اللينك لنفسك على واتساب</a>' +
      '<small class="msheet-tip">اختار المحادثة اللي باسمك (رسالة لنفسك) أو ابعته لأي حد معاه كمبيوتر.</small>' +
      '<button class="mbtn mbtn-ghost" id="m-copy" type="button">انسخ اللينك</button>' +
      (ON_ANDROID
        ? '<a class="mbtn mbtn-and" id="m-and" href="android.html?utm_source=site&amp;utm_campaign=mobile-dl">' +
            '📱 سجّل في نسخة الأندرويد</a>'
        : "") +
      '<a class="msheet-anyway" id="m-anyway" href="#">حمّل الملف برضه (هنقله للكمبيوتر بنفسي)</a>' +
    "</div>";
  document.body.appendChild(box);

  var pending = "";
  function open(href) {
    pending = href;
    box.hidden = false;
    document.documentElement.classList.add("msheet-open");
    track("sheet", "شاشة الموبايل ظهرت");
  }
  function close() {
    box.hidden = true;
    document.documentElement.classList.remove("msheet-open");
  }
  box.addEventListener("click", function (e) {
    if (e.target.closest("[data-close]")) close();
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });

  $("m-wa").addEventListener("click", function () { track("wa-self", "بعت اللينك لنفسه على واتساب"); });
  $("m-copy").addEventListener("click", function () {
    track("copy", "نسخ لينك الكمبيوتر");
    var done = function () { $("m-copy").textContent = "تم نسخ اللينك ✓ ابعته لنفسك"; };
    (navigator.clipboard ? navigator.clipboard.writeText(COPY_URL) : Promise.reject())
      .then(done).catch(function () { prompt("انسخ اللينك:", COPY_URL); });
  });
  if ($("m-and")) $("m-and").addEventListener("click", function () { track("android", "راح لتسجيل الأندرويد"); });
  $("m-anyway").addEventListener("click", function (e) {
    e.preventDefault();
    close();
    if (!pending) return;
    // نعدّيها عادي لعدّاد التحميلات (track.js) ونبدأ التحميل
    var a = document.createElement("a");
    a.href = pending;
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    a.remove();
  });

  // أي ضغطة على لينك ملف تسطيب (قبل ما track.js يعدّها تحميل)
  window.addEventListener("click", function (e) {
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    if (!a || a.style.display === "none") return;
    var href = a.href || "";
    if (!/\/releases\/download\/.*\.(exe|dmg)$/i.test(href)) return;
    e.preventDefault();
    e.stopPropagation();
    open(href);
  }, true);
})();
