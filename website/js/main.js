/* ============ Automatic Keyboard Presser – Website JS ============ */
(function () {
  "use strict";

  // Jahr im Footer
  document.getElementById("year").textContent = new Date().getFullYear();

  // Nav: Schatten beim Scrollen + Burger-Menü
  var nav = document.getElementById("nav");
  var burger = document.getElementById("burger");
  var links = document.getElementById("navLinks");
  window.addEventListener("scroll", function () {
    nav.classList.toggle("scrolled", window.scrollY > 8);
  }, { passive: true });
  burger.addEventListener("click", function () {
    links.classList.toggle("open");
  });
  links.querySelectorAll("a").forEach(function (a) {
    a.addEventListener("click", function () { links.classList.remove("open"); });
  });

  // Reveal-Animation beim Scrollen
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) {
        e.target.classList.add("visible");
        io.unobserve(e.target);
      }
    });
  }, { threshold: 0.12 });
  document.querySelectorAll(".reveal").forEach(function (el) { io.observe(el); });

  // Animiertes Demo-Keyboard im Hero
  var demo = document.getElementById("kbdDemo");
  if (demo) {
    var keys = [];
    for (var i = 0; i < 30; i++) {
      var k = document.createElement("span");
      k.className = "key";
      demo.appendChild(k);
      keys.push(k);
    }
    setInterval(function () {
      keys.forEach(function (k) { k.classList.remove("lit", "lit2"); });
      for (var n = 0; n < 3; n++) {
        var key = keys[Math.floor(Math.random() * keys.length)];
        key.classList.add(Math.random() > 0.5 ? "lit" : "lit2");
      }
    }, 260);
  }

  // CPS-Zähler im Hero
  var cpsEl = document.getElementById("cpsCounter");
  if (cpsEl) {
    var cps = 0, target = 14.2;
    setInterval(function () {
      cps += (target - cps) * 0.08 + (Math.random() - 0.5) * 0.6;
      cpsEl.textContent = cps.toFixed(1);
    }, 120);
  }
})();
