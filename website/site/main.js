// Shared by every language version of the page.
(function () {
  var root = document.documentElement;

  // Theme switch. Light is the default; dark is remembered once chosen.
  var toggle = document.getElementById("theme-toggle");
  var themeColor = document.getElementById("theme-color");
  toggle.addEventListener("click", function () {
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    if (next === "dark") root.setAttribute("data-theme", "dark");
    else root.removeAttribute("data-theme");
    themeColor.setAttribute("content", next === "dark" ? "#070c1c" : "#eef2fd");
    try { localStorage.setItem("nozaos-theme", next); } catch (e) {}
  });

  // Language switch: keep the reader at the same section of the other page.
  var links = document.querySelectorAll(".lang a");
  for (var i = 0; i < links.length; i++) {
    links[i].addEventListener("click", function () {
      if (location.hash) this.href = this.getAttribute("href").split("#")[0] + location.hash;
    });
  }

  // Copy button for the install command. Its labels come from the page, so
  // each language supplies its own.
  var copy = document.getElementById("copy-cmd");
  var label = copy.textContent;
  copy.addEventListener("click", function () {
    var text = document.getElementById(copy.getAttribute("data-target")).textContent.trim();
    function done(ok) {
      copy.textContent = ok ? copy.getAttribute("data-copied") : copy.getAttribute("data-failed");
      setTimeout(function () { copy.textContent = label; }, 2000);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
    } else {
      done(false);
    }
  });
})();
