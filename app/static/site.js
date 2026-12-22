/* Fade blocks in as they scroll into view, and the footer's copy-the-endpoint button. */
(function () {
  const els = document.querySelectorAll(".fade-up");
  if (!("IntersectionObserver" in window)) els.forEach((e) => e.classList.add("is-in"));
  else {
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
    }), { threshold: 0.12 });
    els.forEach((e) => io.observe(e));
  }
  document.querySelectorAll("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(b.dataset.copy); } catch (_) { return; }
    b.classList.add("done");
    const s = b.parentNode.querySelector("[role=status]"); if (s) s.textContent = "Copied";
    setTimeout(() => b.classList.remove("done"), 1600);
  }));
})();
