// ===== بيانات الموقع — عدّل هنا بس =====
// أي خانة تسيبها فاضية ("") الزرار بتاعها بيختفي من الموقع لوحده.
window.SITE_CONFIG = {
  // ريبو التحميلات العام (منه بيتقرا آخر إصدار وعدد التحميلات وما الجديد)
  repo: "seniormohammed1995-hue/AboZainScanner-Releases",

  // اسم صاحب الحقوق اللي بيظهر في آخر الصفحة
  ownerName: "محمد علي",
  ownerNameEn: "Mohamed Ali",

  // لينك صفحة الفيسبوك، مثال: "https://www.facebook.com/AboZainScanner"
  facebook: "https://www.facebook.com/btaa.hakawy/",

  // رقم الواتساب بالصيغة الدولية بدون + أو مسافات، مثال: "201012345678"
  whatsapp: "201093633697",

  // الرسالة اللي بتتكتب تلقائياً لما حد يفتح الواتساب من الموقع
  whatsappMessage: "السلام عليكم، عندي استفسار بخصوص برنامج ZainScanner",

  // كود البرنامج في Microsoft Store (ZainScanner = "9NX5PVCLXJ4V").
  // سيبه فاضي لحد ما البرنامج ينزل على المتجر فعلاً، وبعدها حطّه وزرار المتجر هيظهر لوحده.
  msStore: "9NX5PVCLXJ4V",

  // تحميلات النسخ القديمة اللي اتشالت من الموقع (1.11.0 وأقدم)، بتتضاف لعداد التحميلات
  pastDownloads: 4818,

  // كود عدّاد الزيارات من goatcounter.com (الجزء اللي قبل .goatcounter.com)
  // فاضي = العداد مقفول
  goatcounter: "abozain",

  // ===== التسجيل لنسخة الأندرويد (android.html) =====
  // التسجيلات بتتجمع في Google Form. لو formAction فاضي، زرار التسجيل بيفتح واتساب برسالة جاهزة بدل كده.
  // formAction شكله: "https://docs.google.com/forms/d/e/<كود الفورم>/formResponse"
  // وكل خانة تحتها بتاخد رقم السؤال في الفورم، شكله: "entry.123456789"
  android: {
    formAction: "https://docs.google.com/forms/d/e/1FAIpQLScx_ebLsmwlogQAMqwPJwzaQFaRTPHi5s7vT3PVFTS87XnlZA/formResponse",
    form: { name: "entry.1841719997", email: "entry.1582040238", gov: "entry.711516996", use: "entry.1652064263", tester: "entry.724147278", source: "entry.149155346" }
  },

  // إيميل للتواصل (اختياري)
  email: "",

  // ===== ادعم المطوّر =====
  // لو كل الخانات دي فاضية، قسم «ادعم المطوّر» ولينكه في القايمة بيختفوا لوحدهم.
  support: {
    // عنوان إنستاباي زي ما بيتكتب في التطبيق، مثال: "mohamedali@instapay"
    instapay: "senior.mohammed1995@instapay",
    // لينك الدفع من تطبيق إنستاباي (مشاركة لينك الدفع)، مثال: "https://ipn.eg/S/..."
    instapayLink: "https://ipn.eg/S/senior.mohammed1995/instapay/3vYdhl",
    // صورة QR إنستاباي (اختياري)
    instapayQr: "assets/instapay-qr.png",
    // رقم محفظة فودافون كاش، مثال: "01012345678"
    vodafoneCash: "01093633697",
    // اختياري للدفع من بره مصر
    paypal: "",
    kofi: ""
  }
};
