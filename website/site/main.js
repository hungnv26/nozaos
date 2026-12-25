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

  // The assistant's clips. Each point beside the video has a button that
  // plays its clip; when a clip ends the next one starts. The video plays
  // only while it is on screen, and not at all by itself for a reader who
  // asked for less motion.
  var demo = document.querySelector("[data-demo]");
  if (demo) {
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
  }

  // Clips that stand alone (the Full control demo): each plays while it is on
  // screen and stops when it leaves; a reader's pause is kept, and nothing
  // plays by itself for a reader who asked for less motion.
  var solos = document.querySelectorAll("video[data-onscreen]");
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (solos.length && !still && "IntersectionObserver" in window) {
    var watch = function (clip) {
      var byReader = false, byPage = false;
      clip.addEventListener("pause", function () { if (!byPage) byReader = true; byPage = false; });
      clip.addEventListener("play", function () { byReader = false; });
      new IntersectionObserver(function (entries) {
        if (entries[entries.length - 1].isIntersecting) {
          if (!byReader) { var p = clip.play(); if (p && p.catch) p.catch(function () {}); }
        } else if (!clip.paused) {
          byPage = true;
          clip.pause();
        }
      }, { threshold: 0.5 }).observe(clip);
    };
    for (var s = 0; s < solos.length; s++) watch(solos[s]);
  }
})();
