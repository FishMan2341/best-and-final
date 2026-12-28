// Four real offers, one at a time, and one quiet movement: the blue step rises when it comes into view.
(() => {
  const $ = (id) => document.getElementById(id);
  const { rounds, close } = JSON.parse($("data").textContent);
  const stage = $("round"), pick = $("pick"), next = $("next"), told = $("told");
  let at = 0, right = 0;
  document.documentElement.classList.add("js");

  function show(focus) {
    const r = rounds[at];
    $("say").textContent = r.say;
    $("then").textContent = r.then;
    $("after").textContent = "?";
    $("lab").textContent = "Then what?";
    stage.classList.remove("go");
    stage.style.setProperty("--p", 0);
    told.textContent = "";
    pick.hidden = false;
    next.hidden = true;
    if (focus) $("say").focus({ preventScroll: true });
  }

  function answer(up) {
    const r = rounds[at], ok = up === r.up;
    right += ok;
    $("after").textContent = r.after;
    $("lab").textContent = "Signed";
    stage.classList.add("go");
    stage.style.setProperty("--p", r.step);
    const last = at === rounds.length - 1;
    told.textContent = `${ok ? "Right." : "Not this time."} It ${r.up ? "went up" : "stayed"}. ${r.end}` + (last ? ` You got ${right} of ${rounds.length}. ${close}` : "");
    pick.hidden = true;
    next.hidden = false;
    next.textContent = last ? "Start again" : "Next offer";
    next.focus({ preventScroll: true });
  }

  pick.addEventListener("click", (e) => e.target.dataset.say && answer(e.target.dataset.say === "up"));
  next.addEventListener("click", () => {
    at = (at + 1) % rounds.length;
    if (!at) right = 0;
    show(true);
  });
  show();

  const spark = $("spark");
  if (!matchMedia("(prefers-reduced-motion:reduce)").matches && "IntersectionObserver" in window) {
    spark.classList.add("wait");
    new IntersectionObserver((seen, io) => {
      if (!seen.some((x) => x.isIntersecting)) return;
      spark.classList.add("go");
      spark.classList.remove("wait");
      io.disconnect();
    }, { threshold: 0.6 }).observe(spark);
  }
})();
