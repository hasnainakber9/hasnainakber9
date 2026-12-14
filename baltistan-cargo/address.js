(function () {
  const { whatsappNumber, hubAddress } = window.BC_CONFIG;
  const I = window.BC_I18N;
  const LANG_KEY = "bc-lang";
  const SHOP_KEY = "bc-shop";
  const $ = (id) => document.getElementById(id);
  const form = $("addrForm");

  let saved = null;
  try { saved = localStorage.getItem(LANG_KEY); } catch {}
  let lang = I.pickLang(location.search, saved, navigator.language);
  const t = (key, vars) => I.t(lang, key, vars);

  function applyLang() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ur" ? "rtl" : "ltr";
    document.title = t("addrPageTitle");
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    const toggle = $("langToggle");
    toggle.textContent = t("switchTo");
    toggle.lang = lang === "ur" ? "en" : "ur";
    toggle.setAttribute("aria-label", t("switchLabel"));
    $("back").href = `./?lang=${lang}`;
  }
  $("langToggle").addEventListener("click", () => {
    lang = lang === "ur" ? "en" : "ur";
    try { localStorage.setItem(LANG_KEY, lang); } catch {}
    applyLang();
  });

  const read = () => {
    const d = new FormData(form);
    return { shopName: String(d.get("shopName") || "").trim(), ownerName: String(d.get("ownerName") || "").trim(),
      phone: String(d.get("phone") || "").trim(), town: String(d.get("town") || "").trim() };
  };

  function show(shop) {
    const label = BC.hubLabel(shop, hubAddress, whatsappNumber);
    $("label").textContent = label;
    $("share").href = `https://wa.me/?text=${encodeURIComponent(label)}`;
    $("register").href = `https://wa.me/${whatsappNumber || ""}?text=${encodeURIComponent(BC.buildHubSignup(shop))}`;
    $("result").hidden = false;
  }

  form.addEventListener("input", () => { $("error").hidden = true; });
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const shop = read();
    const problem = !shop.shopName ? ["errShop", "shopName"] : !BC.hubCode(shop.phone) ? ["errPhone", "phone"] : null;
    if (problem) {
      $("error").textContent = t(problem[0]);
      $("error").hidden = false;
      $(problem[1]).focus();
      return;
    }
    try { localStorage.setItem(SHOP_KEY, JSON.stringify(shop)); } catch {}
    show(shop);
    $("result").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  $("copy").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText($("label").textContent);
      $("copy").textContent = t("addrCopied");
      setTimeout(() => { $("copy").textContent = t("addrCopy"); }, 2000);
    } catch {
      getSelection().selectAllChildren($("label"));
    }
  });

  applyLang();
  // A shop that already made its address sees it again, even offline.
  try {
    const shop = JSON.parse(localStorage.getItem(SHOP_KEY));
    if (shop && shop.shopName && BC.hubCode(shop.phone)) {
      for (const k of ["shopName", "ownerName", "phone", "town"]) form.elements[k].value = shop[k] || "";
      show(shop);
    }
  } catch {}
  if ("serviceWorker" in navigator) addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
})();
