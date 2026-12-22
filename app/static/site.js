/* Entrance animations: letters rise, tapes unroll and blocks fade up as they scroll into view. */
(function () {
  const els = document.querySelectorAll(".rise, .reveal-tape, .fade-up");
  if (!("IntersectionObserver" in window)) { els.forEach((e) => e.classList.add("is-in")); return; }
  const io = new IntersectionObserver((entries) => entries.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
  }), { threshold: 0.15 });
  els.forEach((e) => io.observe(e));
})();
