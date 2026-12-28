// The offers and their answers are already in the page. This shows one at a time, keeps score and draws nothing itself.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const all = (s, r = document) => [...r.querySelectorAll(s)];
  const play = $(".play"), controls = $(".controls"), guess = $(".guess"), after = $(".after");
  const next = $(".next"), alt = $(".alt"), you = $(".you"), tally = $(".tally"), done = $(".done");
  const nextLabel = next.textContent;
  let set, cards, at, log;

  $(".sets").hidden = controls.hidden = false;

  const card = () => cards[at];
  const score = $(".score");
  let moved; // the answer text sits beside the Next button while its offer is open
  const putBack = () => moved && (moved.home.append(moved.ans), (moved = null));
  const count = (f) => log.filter(f).length;

  function start(id, focus) {
    putBack();
    set = $("#" + id);
    cards = all(".claim", set);
    at = 0;
    log = [];
    all(".set").forEach((s) => s.classList.toggle("on", s === set));
    all(".sets button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.set === id));
    tally.innerHTML = cards.map(() => "<i></i>").join("");
    show(focus);
  }

  function show(focus) {
    putBack();
    all(".claim").forEach((c) => c.classList.remove("on", "open"));
    done.hidden = after.hidden = alt.hidden = true;
    guess.hidden = false;
    next.textContent = nextLabel;
    card().classList.add("on");
    you.textContent = log.length ? scoreLine() : "Always saying “not raised” is a dull way to play, and hard to beat.";
    if (focus) {
      $("h3", card()).focus({ preventScroll: true });
      if (play.getBoundingClientRect().top < -40) play.scrollIntoView();
    }
  }

  function scoreLine() {
    return `You have ${count((l) => l.right)} of ${log.length} right. Always saying “not raised” has ${count((l) => l.out === "not")}.`;
  }

  function answer(say) {
    if (guess.hidden || !done.hidden) return;
    const out = card().dataset.out;
    const right = say === out;
    log.push({ out, right });
    card().classList.add("open");
    moved = { home: card(), ans: $(".ans", card()) };
    score.prepend(moved.ans);
    guess.hidden = true;
    after.hidden = false;
    const mark = tally.children[at];
    mark.className = "seen" + (out === "raised" ? " up" : "");
    if (at === cards.length - 1) next.textContent = "See your score";
    you.textContent = `${right ? "You got it." : "Not this time."} ${scoreLine()}`;
    next.focus({ preventScroll: true });
    const low = next.getBoundingClientRect().bottom + 16 - innerHeight;
    if (low > 0) scrollBy({ top: low, behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" });
  }

  function finish() {
    putBack();
    const n = cards.length, mine = count((l) => l.right), dull = n - Number(set.dataset.raised), up = n - dull;
    card().classList.remove("on", "open");
    done.hidden = false;
    $(".big").textContent = `${mine} of ${n}`;
    const than = mine > dull ? "You beat it." : mine === dull ? "You matched it." : "It beat you.";
    $(".told").textContent =
      set.id === "drawn"
        ? `Always saying “not raised” gets ${dull} of ${n}. ${than} Only ${up} of these ${n} were raised, close to the rate in the full count, so the dull answer is hard to beat.`
        : `Always saying “not raised” gets ${dull} of ${n} here. ${than} We picked these by hand and ${up} were raised, so they say nothing about the true rate.`;
    you.textContent = "";
    next.textContent = "Play these again";
    alt.textContent = $(`.sets button:not([data-set=${set.id}])`).textContent.replace(/^/, "Play the ");
    alt.hidden = false;
    $(".big").focus({ preventScroll: true });
    if (play.getBoundingClientRect().top < -40) play.scrollIntoView();
  }

  function forward() {
    if (!done.hidden) return start(set.id, true);
    if (at === cards.length - 1) return finish();
    at += 1;
    show(true);
  }

  all("[data-say]").forEach((b) => b.addEventListener("click", () => answer(b.dataset.say)));
  next.addEventListener("click", forward);
  alt.addEventListener("click", () => start(set.id === "drawn" ? "picked" : "drawn", true));
  all(".sets button").forEach((b) => b.addEventListener("click", () => start(b.dataset.set)));

  // Left and right answer while the game is on screen. Enter works on the focused button by itself.
  addEventListener("keydown", (ev) => {
    if (ev.altKey || ev.ctrlKey || ev.metaKey || ev.shiftKey || (ev.key !== "ArrowLeft" && ev.key !== "ArrowRight")) return;
    const f = document.activeElement;
    const box = play.getBoundingClientRect();
    if ((f !== document.body && !play.contains(f)) || box.bottom < innerHeight / 2 || guess.hidden) return;
    ev.preventDefault();
    answer(ev.key === "ArrowLeft" ? "raised" : "not");
  });

  // Hover or tap a step to read the deal behind it. The table below holds the same facts.
  const steps = $(".steps"), tip = $(".tip");
  const rest = (tip.textContent = tip.dataset.rest);
  const point = (ev) => {
    const hit = ev.target.closest("[data-tip]");
    all(".hot", steps).forEach((i) => i.classList.remove("hot"));
    if (hit) hit.classList.add("hot");
    tip.textContent = hit ? hit.dataset.tip : rest;
  };
  steps.addEventListener("pointerover", point);
  steps.addEventListener("pointerdown", point);
  steps.addEventListener("pointerleave", (ev) => ev.pointerType === "mouse" && point({ target: steps }));

  start("drawn");
})();
