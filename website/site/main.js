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
    themeColor.setAttribute("content", next === "dark" ? "#1d2026" : "#f6f8fa");
    try { localStorage.setItem("nozaos-theme", next); } catch (e) {}
  });

  // Language switch: keep the reader at the same section of the other page.
  var links = document.querySelectorAll(".lang a");
  for (var i = 0; i < links.length; i++) {
    links[i].addEventListener("click", function () {
      if (location.hash) this.href = this.getAttribute("href").split("#")[0] + location.hash;
    });
  }

  // The first picture can show either look. Standard is what a new PC starts in.
  var shot = document.querySelector(".shot[data-look]");
  var lookSwitch = document.querySelector(".lookswitch");
  if (shot && lookSwitch) {
    var lookButtons = lookSwitch.querySelectorAll("button");
    var showLook = function () {
      shot.setAttribute("data-look", this.getAttribute("data-look"));
      for (var b = 0; b < lookButtons.length; b++) {
        lookButtons[b].setAttribute("aria-pressed", lookButtons[b] === this ? "true" : "false");
      }
    };
    for (var b = 0; b < lookButtons.length; b++) lookButtons[b].addEventListener("click", showLook);
    lookSwitch.hidden = false;
  }

  // The assistant's clips. Each point beside the video has a button that
  // plays its clip; when a clip ends the next one starts. The video plays
  // only while it is on screen, and not at all by itself for a reader who
  // asked for less motion.
  var demos = document.querySelectorAll("[data-demo]");
  var setUp = function (demo) {
    var video = demo.querySelector("video");
    var points = demo.querySelectorAll("[data-clip]");
    var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var current = 0, onScreen = false, stoppedByReader = false, stoppedByPage = false;

    var play = function () {
      var p = video.play();
      if (p && p.catch) p.catch(function () {});
    };
    var show = function (n, start) {
      current = n;
      for (var k = 0; k < points.length; k++) {
        points[k].classList.toggle("on", k === n);
        points[k].querySelector(".watch").setAttribute("aria-pressed", k === n ? "true" : "false");
      }
      var clip = points[n].getAttribute("data-clip");
      if (video.getAttribute("src") !== clip) {
        video.setAttribute("poster", points[n].getAttribute("data-poster"));
        video.setAttribute("src", clip);
      } else if (video.ended) {
        video.currentTime = 0;
      }
      if (start) play();
    };
    var choose = function (n) {
      return function () {
        stoppedByReader = false;
        show(n, true);
        // On a phone the video sits above the points: bring it back into view.
        var box = video.getBoundingClientRect();
        if (box.top < 0 || box.bottom > window.innerHeight) {
          video.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
        }
      };
    };
    for (var n = 0; n < points.length; n++) {
      var button = points[n].querySelector(".watch");
      button.hidden = false;
      button.addEventListener("click", choose(n));
    }
    show(0, false);

    video.addEventListener("ended", function () {
      if (!calm) show((current + 1) % points.length, onScreen);
    });
    video.addEventListener("pause", function () {
      if (!video.ended && !stoppedByPage) stoppedByReader = true;
      stoppedByPage = false;
    });
    video.addEventListener("play", function () { stoppedByReader = false; });

    if (!calm && "IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        onScreen = entries[entries.length - 1].isIntersecting;
        if (onScreen) {
          if (!stoppedByReader) play();
        } else if (!video.paused) {
          stoppedByPage = true;
          video.pause();
        }
      }, { threshold: 0.5 }).observe(video);
    }
  };
  for (var d = 0; d < demos.length; d++) setUp(demos[d]);
})();

// The accent colours in the top bar, and the dock at the bottom.
(function () {
  var root = document.documentElement;

  // The four accent colours. Blue is the look's own; a choice is remembered.
  var swatches = document.querySelectorAll(".accents button");
  var setAccent = function (name) {
    if (name === "blue") root.removeAttribute("data-accent");
    else root.setAttribute("data-accent", name);
    for (var i = 0; i < swatches.length; i++) {
      swatches[i].setAttribute("aria-pressed", swatches[i].getAttribute("data-accent") === name ? "true" : "false");
    }
  };
  var pick = function () {
    var name = this.getAttribute("data-accent");
    setAccent(name);
    try { localStorage.setItem("nozaos-accent", name); } catch (e) {}
  };
  for (var i = 0; i < swatches.length; i++) swatches[i].addEventListener("click", pick);
  setAccent(root.getAttribute("data-accent") || "blue");

  // The dock marks the section being read, as a desktop dock marks an open app.
  var tiles = {}, links = document.querySelectorAll(".dock a[data-for]");
  for (var k = 0; k < links.length; k++) tiles[links[k].getAttribute("data-for")] = links[k];
  var mark = function (id) {
    for (var name in tiles) {
      if (name === id) tiles[name].setAttribute("aria-current", "true");
      else tiles[name].removeAttribute("aria-current");
    }
  };
  var sections = document.querySelectorAll("section.block[id]");
  var waiting = false;
  var look = function () {
    waiting = false;
    var current = "top", middle = window.innerHeight / 2;
    for (var s = 0; s < sections.length; s++) {
      if (sections[s].getBoundingClientRect().top <= middle) current = sections[s].id;
    }
    mark(current);
  };
  window.addEventListener("scroll", function () {
    if (!waiting) { waiting = true; window.requestAnimationFrame(look); }
  }, { passive: true });
  look();
})();
