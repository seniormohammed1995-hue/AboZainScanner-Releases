(function () {
  "use strict";
  var C = window.SITE_CONFIG || {};
  var REPO = C.repo || "seniormohammed1995-hue/AboZainScanner-Releases";
  var API = "https://api.github.com/repos/" + REPO + "/releases?per_page=100";
  var CACHE_KEY = "abozain_releases_v2";
  var CACHE_MS = 10 * 60 * 1000;

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function num(n) { return Number(n).toLocaleString("en-US"); }
  function size(b) { return b ? (b / 1048576).toFixed(0) + " MB" : "—"; }
  function date(iso) {
    try {
      return new Date(iso).toLocaleDateString("ar-EG", { year: "numeric", month: "long", day: "numeric", numberingSystem: "latn" });
    } catch (e) { return iso.slice(0, 10); }
  }
  // files are "ZainScanner-..." since the rename; releases also carry "AboZainScanner-..." copies
  // (for the updater of v1.10.0 and older) -> accept both, always prefer the new name
  function isSetup(a) { return /^(Abo)?ZainScanner-Setup-.*\.exe$/i.test(a.name); }
  function isLegacy(a) { return /^AboZainScanner-/i.test(a.name); }
  function newFirst(list) { return (list || []).slice().sort(function (a, b) { return isLegacy(a) - isLegacy(b); }); }
  function is32(a) { return /-32bit\.exe$/i.test(a.name); }
  function isMac(a, arch) { return new RegExp("-mac-" + arch + "\\.dmg$", "i").test(a.name); }
  function isWin7(a) { return /^ZainScanner-Win7-Setup-.*\.exe$/i.test(a.name); }
  // Windows 7 = NT 6.1, 8 = 6.2, 8.1 = 6.3 (Windows 10/11 say NT 10.0)
  var ON_OLD_WIN = /Windows NT 6\.[123]/.test(navigator.userAgent || "");
  function isInstaller(a) { return /\.(exe|dmg)$/i.test(a.name); }
  var ON_MAC = /Mac/i.test(navigator.platform || "") || /Macintosh|Mac OS X/i.test(navigator.userAgent || "");
  if (/iPhone|iPad|iPod/i.test(navigator.userAgent || "")) ON_MAC = false;

  // ---- minimal, safe markdown for release notes ----
  function inline(s) {
    s = esc(s);
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    s = s.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
    s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    return s;
  }
  function md(text) {
    var out = [], inList = false;
    (text || "").replace(/\r/g, "").split("\n").forEach(function (line) {
      var t = line.trim(), m;
      if (/^[-*]\s+/.test(t)) {
        if (!inList) { out.push("<ul>"); inList = true; }
        out.push("<li>" + inline(t.replace(/^[-*]\s+/, "")) + "</li>");
        return;
      }
      if (inList) { out.push("</ul>"); inList = false; }
      if (!t) return;
      if ((m = t.match(/^#{1,6}\s+(.*)$/))) out.push("<h4>" + inline(m[1]) + "</h4>");
      else if (/^>\s?/.test(t)) out.push("<blockquote>" + inline(t.replace(/^>\s?/, "")) + "</blockquote>");
      else out.push("<p>" + inline(t) + "</p>");
    });
    if (inList) out.push("</ul>");
    return out.join("");
  }

  // ---- contact + footer from config ----
  function setupContact() {
    if (C.msStore) {  // "Get it from Microsoft" badge, only once the Store listing is live
      $("ms-store-link").href = "https://apps.microsoft.com/detail/" + encodeURIComponent(C.msStore) +
        "?mode=direct&cid=site";
      $("ms-store").hidden = false;
    }
    if (C.whatsapp) {
      var wa = $("c-wa");
      wa.href = "https://wa.me/" + String(C.whatsapp).replace(/\D/g, "") +
        (C.whatsappMessage ? "?text=" + encodeURIComponent(C.whatsappMessage) : "");
      wa.hidden = false;
    }
    if (C.facebook) { $("c-fb").href = C.facebook; $("c-fb").hidden = false; }
    if (C.email) { $("c-em").href = "mailto:" + C.email; $("c-em").hidden = false; }
    if (C.ownerName) $("owner").textContent = C.ownerName;
    $("year").textContent = new Date().getFullYear();

    $("share-btn").addEventListener("click", function () {
      var url = location.origin + location.pathname;
      if (navigator.share) {
        navigator.share({ title: "ZainScanner", text: "برنامج مجاني لمسح المستندات وأدوات PDF", url: url }).catch(function () {});
        return;
      }
      (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject())
        .then(function () { toast("تم نسخ اللينك ✓"); })
        .catch(function () { prompt("انسخ اللينك:", url); });
    });
    document.querySelectorAll("#menu a").forEach(function (a) {
      a.addEventListener("click", function () { $("menu").classList.remove("open"); });
    });
  }
  // ---- support the developer (hidden unless config.support has something) ----
  function setupSupport() {
    var S = C.support || {}, any = false;
    function show(id) { $(id).hidden = false; any = true; }
    if (S.instapay || S.instapayLink) {
      show("p-ip");
      if (S.instapay) { $("p-ip-val").textContent = S.instapay; $("p-ip-row").hidden = false; }
      if (S.instapayQr) { $("p-ip-qr").src = S.instapayQr; $("p-ip-qr").hidden = false; }
      if (S.instapayLink) { $("p-ip-link").href = S.instapayLink; $("p-ip-link").hidden = false; }
    }
    if (S.vodafoneCash) { $("p-vc-val").textContent = S.vodafoneCash; show("p-vc"); }
    if (S.paypal) { $("p-pp").href = S.paypal; $("p-pp").hidden = false; show("p-intl"); }
    if (S.kofi) { $("p-kf").href = S.kofi; $("p-kf").hidden = false; show("p-intl"); }
    if (!any) return;
    $("support").hidden = false;
    $("nav-support").hidden = false;
    document.querySelectorAll("#support .copy").forEach(function (b) {
      b.addEventListener("click", function () {
        var v = $(b.getAttribute("data-copy-from")).textContent;
        (navigator.clipboard ? navigator.clipboard.writeText(v) : Promise.reject())
          .then(function () { toast("تم النسخ ✓"); })
          .catch(function () { prompt("انسخ:", v); });
      });
    });
  }
  function toast(msg) {
    var t = $("toast"); t.textContent = msg; t.classList.add("show");
    setTimeout(function () { t.classList.remove("show"); }, 2200);
  }

  // ---- releases ----
  function load() {
    try {
      var c = JSON.parse(sessionStorage.getItem(CACHE_KEY) || "null");
      if (c && Date.now() - c.t < CACHE_MS) return Promise.resolve(c.d);
    } catch (e) {}
    return fetch(API, { headers: { Accept: "application/vnd.github+json" } })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) {
        try { sessionStorage.setItem(CACHE_KEY, JSON.stringify({ t: Date.now(), d: d })); } catch (e) {}
        return d;
      });
  }

  function render(list) {
    list = list.filter(function (r) { return !r.draft && !r.prerelease; });
    if (!list.length) throw new Error("no releases");
    var latest = list[0];

    // total downloads across every installer in every release, plus the downloads of old
    // versions that were taken off the site (config.js pastDownloads)
    var total = +C.pastDownloads || 0;
    list.forEach(function (r) {
      (r.assets || []).forEach(function (a) { if (isInstaller(a)) total += a.download_count || 0; });
    });

    var setup64 = newFirst(latest.assets).filter(function (a) { return isSetup(a) && !is32(a); })[0];
    // a release can ship without some files (e.g. 64-bit only) -> take each file from the
    // newest release that has it
    function newest(test) {
      for (var i = 0; i < list.length; i++) {
        var f = newFirst(list[i].assets).filter(test)[0];
        if (f) return f;
      }
    }
    var setup32 = newest(function (a) { return isSetup(a) && is32(a); });
    var macArm = newest(function (a) { return isMac(a, "arm64"); });
    var macIntel = newest(function (a) { return isMac(a, "intel"); });
    var win7 = newest(isWin7);
    if (win7) $("v-win7").hidden = false;
    var ver = (latest.tag_name || "").replace(/^v/i, "");
    // Mac visitors get the Mac file on the big button (Apple chip is the common case;
    // Intel is one click away under it). Everyone else gets Windows 64-bit.
    var main = ON_MAC && (macArm || macIntel) ? (macArm || macIntel) : (ON_OLD_WIN && win7) ? win7 : setup64;

    document.querySelectorAll("a.dl-link").forEach(function (a) {
      if (main) a.href = main.browser_download_url;
    });
    $("dl-ver").textContent = ver ? "v" + ver : "";

    var cards = [["v-win64", setup64], ["v-win32", setup32], ["v-mac-arm", macArm], ["v-mac-intel", macIntel], ["v-win7", win7]];
    cards.forEach(function (o) {
      var card = $(o[0]);
      if (!o[1]) return;  // keep the built-in link
      card.href = o[1].browser_download_url;
      card.querySelector(".vsize").textContent = size(o[1].size);
      if (o[1] === main) {
        card.classList.add("mine");
        card.querySelector(".vmine").hidden = false;
      }
    });

    if (main && main === setup64) {
      $("dl-meta").textContent = "Windows 10 / 11 (64 بت) • " + size(setup64.size) +
        " • التحديثات بتوصلك لوحدها جوه البرنامج";
    } else if (main && main === win7) {
      $("dl-meta").textContent = "Windows 7 / 8 • " + size(win7.size) + " • التحديثات بتوصلك لوحدها جوه البرنامج";
    } else if (main) {
      $("dl-meta").innerHTML = esc("Mac " + (main === macArm ? "بمعالج Apple (M1 وما بعده)" : "بمعالج Intel") +
        " • macOS 13 أو أحدث • " + size(main.size)) + ' • <a class="link" href="#mac-install">خطوات الفتح لأول مرة</a>';
    }

    $("st-downloads").textContent = num(total);
    $("st-version").textContent = ver || "—";
    $("st-date").textContent = date(latest.published_at);
    $("st-size").textContent = setup64 ? size(setup64.size) : "—";

    $("releases").innerHTML = list.slice(0, 8).map(function (r, i) {
      var dls = 0;
      (r.assets || []).forEach(function (a) { if (isInstaller(a)) dls += a.download_count || 0; });
      var file = newFirst(r.assets).filter(function (a) { return isSetup(a) && !is32(a); })[0];
      return '<article class="rel' + (i === 0 ? " latest" : "") + '">' +
        '<div class="rel-head"><h3>' + esc(r.name || r.tag_name) + "</h3>" +
        (i === 0 ? '<span class="tag">الأحدث</span>' : "") +
        '<span class="rel-date">' + esc(date(r.published_at)) + "</span></div>" +
        '<div class="rel-body">' + (md(r.body) || "<p>تحسينات وإصلاحات.</p>") + "</div>" +
        '<div class="rel-dl">' + num(dls) + ' تحميل' + (file ? ' • <a href="' + esc(file.browser_download_url) + '">تحميل هذا الإصدار</a>' : "") + '</div>' +
        "</article>";
    }).join("");
  }

  function fail() {
    $("releases").innerHTML = '<p class="loading">مش قادرين نعرض الإصدارات دلوقتي. تقدر تشوفها على ' +
      '<a class="link" href="https://github.com/' + REPO + '/releases" target="_blank" rel="noopener">صفحة الإصدارات</a>.</p>';
    ["st-downloads", "st-version", "st-date", "st-size"].forEach(function (id) {
      $(id).parentNode.hidden = true;
    });
  }

  // works even if the GitHub API is unreachable: the cards carry real links in the HTML
  (function markMine() {
    var mine = $(ON_MAC ? "v-mac-arm" : ON_OLD_WIN && !$("v-win7").hidden ? "v-win7" : "v-win64");
    if (!mine) return;
    mine.classList.add("mine");
    mine.querySelector(".vmine").hidden = false;
    if (ON_MAC || ON_OLD_WIN) document.querySelectorAll("a.dl-link").forEach(function (a) { a.href = mine.href; });
  })();

  // tutorial video: thumbnail first, the YouTube player loads only when clicked
  (function setupVideo() {
    var box = $("yt");
    if (!box) return;
    var id = box.getAttribute("data-id");
    function play(t) {
      var f = box.querySelector("iframe");
      var src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&rel=0&modestbranding=1&hl=ar&cc_lang_pref=ar" + (t ? "&start=" + t : "");
      if (!f) {
        f = document.createElement("iframe");
        f.title = box.getAttribute("data-title") || "YouTube";
        f.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
        f.allowFullscreen = true;
        f.referrerPolicy = "strict-origin-when-cross-origin";
        box.innerHTML = "";
        box.appendChild(f);
      }
      f.src = src;
    }
    box.querySelector(".yt-play").addEventListener("click", function () { play(0); });
    document.querySelectorAll("#chapters button").forEach(function (b) {
      b.addEventListener("click", function () {
        play(parseInt(b.getAttribute("data-t"), 10) || 0);
        box.scrollIntoView({ behavior: "smooth", block: "center" });
      });
    });
  })();

  setupContact();
  setupSupport();
  load().then(render).catch(fail);
})();
