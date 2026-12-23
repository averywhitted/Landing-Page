// The podcast hub: search, newest/oldest, "Show all" on phones, and the latest episode's player.
(function () {
  // ── Episode list ──
  var list = document.getElementById("ep-list");
  var count = document.getElementById("ep-count");
  var search = document.getElementById("ep-search");
  var more = document.getElementById("ep-more");
  var buttons = document.querySelectorAll(".seg button[data-order]");
  var SHOWN_ON_PHONES = 4; // same as build-podcast.py

  if (list && count && search && more) {
    var allText = count.textContent;
    var episodes = Array.prototype.slice.call(list.querySelectorAll("li[data-date]"));
    var update = list.querySelector(".upd-item");

    var sort = function (order) {
      episodes.sort(function (a, b) {
        var older = a.getAttribute("data-date") < b.getAttribute("data-date");
        return (order === "oldest") === older ? -1 : 1;
      });
      var position = 0;
      episodes.forEach(function (li) {
        list.appendChild(li);
        if (!li.classList.contains("is-latest")) li.classList.toggle("late", position++ >= SHOWN_ON_PHONES);
      });
      if (update) list.appendChild(update); // always last
      buttons.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-order") === order ? "true" : "false");
      });
    };

    var open = false;
    var filter = function () {
      var words = search.value.trim().toLowerCase();
      var found = 0;
      episodes.forEach(function (li) {
        var match = !words || li.getAttribute("data-words").indexOf(words) !== -1;
        li.hidden = !match;
        if (match) found++;
      });
      if (update) update.hidden = !!words;
      list.classList.toggle("is-searching", !!words);
      list.classList.toggle("is-open", open || !!words);
      more.hidden = open || !!words;
      count.textContent = !words ? allText : found ? found + " of " + episodes.length + " episodes" : "No episodes match that search";
    };

    buttons.forEach(function (b) {
      b.addEventListener("click", function () { sort(b.getAttribute("data-order")); });
    });
    search.addEventListener("input", filter);
    more.addEventListener("click", function () {
      var next = list.querySelectorAll("li.late a")[0];
      open = true;
      filter();
      if (next) next.focus({ preventScroll: true }); // the button is gone, so keep the keyboard's place
    });
  }

  // ── Latest episode: the thumbnail turns into Spotify's player on the first tap ──
  // Nothing loads from Spotify until then. Without JavaScript the thumbnail is a link to Spotify.
  var link = document.getElementById("play-latest");
  if (!link) return;
  var started = false;

  function play() {
    if (started) return;
    started = true;
    var id = link.getAttribute("data-episode");
    var box = link.parentNode;
    var spot = document.createElement("div");
    var ready = false;
    box.replaceChild(spot, link);

    function plainPlayer() {
      if (ready) return;
      ready = true;
      box.innerHTML = "";
      var frame = document.createElement("iframe");
      frame.title = link.getAttribute("aria-label");
      frame.allow = "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture";
      frame.allowFullscreen = true;
      frame.src = "https://open.spotify.com/embed/episode/" + id + "/video";
      box.appendChild(frame);
    }

    window.onSpotifyIframeApiReady = function (api) {
      if (ready) return;
      api.createController(spot, { uri: "spotify:episode:" + id, width: "100%", height: "100%", preferVideo: true }, function (player) {
        player.addListener("ready", function () {
          ready = true;
          player.play();
        });
      });
    };
    var script = document.createElement("script");
    script.src = "https://open.spotify.com/embed/iframe-api/v1";
    script.async = true;
    script.onerror = plainPlayer;
    document.head.appendChild(script);
    setTimeout(plainPlayer, 8000); // blocked or slow: show Spotify's ordinary player instead
  }

  function plainClick(e) { return e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey; }

  link.addEventListener("click", function (e) {
    if (!plainClick(e)) return;
    e.preventDefault();
    play();
  });
  var watch = document.querySelector("[data-play]");
  if (watch) watch.addEventListener("click", function (e) { if (plainClick(e)) play(); }); // the link itself scrolls there
})();
