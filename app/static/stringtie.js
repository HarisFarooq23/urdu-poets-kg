/* String Tie Footer: vanilla-JS port of the team's React "StringTieFooter" component.
   A white paper flap over a dark body, two blue paper buttons on the seam and a cord wound round
   them in a figure eight. Scrolling the footer into view winds the cord shut (the top button turns
   as it goes) and then writes the signature. Clicking either button unwinds the cord, folds the
   flap back and slides out a note. The loose cord is a small verlet rope: drag it, or brush past. */
(function () {
  "use strict";

  // ------------------------------------------------------------------ pure geometry (as in the component)
  const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  const round = (v) => Math.round(v * 100) / 100;
  const clamp01 = (v) => (v > 0 ? (v < 1 ? v : 1) : 0);
  const polyLength = (pts) => {
    let l = 0;
    for (let i = 1; i < pts.length; i++) l += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
    return l;
  };

  const resample = (pts, n) => {
    const segs = Math.max(1, Math.floor(n) || 1);
    if (!pts.length) return [];
    if (pts.length === 1) return Array.from({ length: segs + 1 }, () => ({ ...pts[0] }));
    const total = polyLength(pts);
    const out = [{ ...pts[0] }];
    let j = 1, acc = 0;
    for (let i = 1; i < segs; i++) {
      const want = (total * i) / segs;
      while (j < pts.length - 1 && acc + Math.hypot(pts[j].x - pts[j - 1].x, pts[j].y - pts[j - 1].y) < want) {
        acc += Math.hypot(pts[j].x - pts[j - 1].x, pts[j].y - pts[j - 1].y);
        j++;
      }
      const a = pts[j - 1], b = pts[j];
      const l = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      const t = Math.min(1, Math.max(0, (want - acc) / l));
      out.push({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
    }
    out.push({ ...pts[pts.length - 1] });
    return out;
  };

  const tiePath = (top, bottom, rho, tail, step = 4) => {
    const dx = bottom.x - top.x, dy = bottom.y - top.y;
    const D = Math.hypot(dx, dy) || 1;
    const u = { x: dx / D, y: dy / D };
    const v = { x: u.y, y: -u.x };
    const r = Math.max(1, Math.min(rho, D * 0.42));
    const at = (c, rad, th) => ({
      x: c.x + rad * (Math.cos(th) * u.x + Math.sin(th) * v.x),
      y: c.y + rad * (Math.cos(th) * u.y + Math.sin(th) * v.y),
    });
    const pts = [{ ...bottom }];
    const arc = (c, rad, a0, a1) => {
      const n = Math.max(2, Math.ceil((Math.abs(a1 - a0) * rad) / step));
      for (let i = 1; i <= n; i++) pts.push(at(c, rad, a0 + ((a1 - a0) * i) / n));
    };
    const line = (b) => {
      const a = pts[pts.length - 1];
      const n = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / step));
      for (let i = 1; i <= n; i++) pts.push({ x: a.x + ((b.x - a.x) * i) / n, y: a.y + ((b.y - a.y) * i) / n });
    };
    const tan = (rad) => Math.acos(Math.min(1, rad / (D / 2)));
    const PI = Math.PI;
    const r1 = r, r2 = r * 1.16, a1 = tan(r1), a2 = tan(r2);
    line(at(bottom, r1, -PI / 2));
    arc(bottom, r1, -PI / 2, PI - a1);
    line(at(top, r1, -a1));
    arc(top, r1, -a1, a1 - 2 * PI);
    line(at(bottom, r2, -PI + a2));
    arc(bottom, r2, -PI + a2, PI - a2);
    line(at(top, r2, -a2));
    arc(top, r2, -a2, -1.25 * PI);
    const end = pts[pts.length - 1];
    const out = at(top, r2 + tail * 0.5, -1.32 * PI);
    const tip = { x: out.x + (v.x * 0.85 - u.x * 0.35) * tail * 0.6, y: out.y + (v.y * 0.85 - u.y * 0.35) * tail * 0.6 };
    const n = Math.max(2, Math.ceil(tail / step));
    for (let i = 1; i <= n; i++) {
      const t = i / n, m = 1 - t;
      pts.push({ x: m * m * end.x + 2 * m * t * out.x + t * t * tip.x, y: m * m * end.y + 2 * m * t * out.y + t * t * tip.y });
    }
    return pts;
  };

  const restPath = (anchor, length, size, box, angle = 1.05, seed = 1, step = 3) => {
    const pts = [{ ...anchor }];
    const L = Math.max(0, length);
    const b = size * 0.75, a = size * 0.26;
    const c = Math.cos(angle), s = Math.sin(angle);
    const clampIn = (p) => ({ x: Math.min(box.right, Math.max(box.left, p.x)), y: Math.min(box.bottom, Math.max(box.top, p.y)) });
    let t = 0, len = 0, prev = { ...anchor }, guard = 0;
    while (len < L && guard++ < 20000) {
      t += step / Math.max(1, Math.hypot(a, b));
      const wob = 1 + (hash(Math.floor(t / 6.283) * 3.1 + seed) - 0.5) * 0.5;
      const bend = Math.sin(t * 0.18 + seed) * 0.28;
      const lx = a * t - b * wob * Math.sin(t);
      const ly = b * wob * (1 - Math.cos(t)) * 0.8;
      const cb = Math.cos(bend), sb = Math.sin(bend);
      const rx = lx * cb - ly * sb, ry = lx * sb + ly * cb;
      const p = clampIn({ x: anchor.x + rx * c - ry * s, y: anchor.y + rx * s + ry * c });
      const d = Math.hypot(p.x - prev.x, p.y - prev.y);
      if (d < 0.01) continue;
      if (len + d > L) {
        const k = (L - len) / d;
        pts.push({ x: prev.x + (p.x - prev.x) * k, y: prev.y + (p.y - prev.y) * k });
        len = L;
        break;
      }
      pts.push(p); len += d; prev = p;
    }
    while (len < L - 0.01 && guard++ < 40000) {
      const p = clampIn({ x: prev.x - Math.min(step, L - len), y: prev.y });
      const d = Math.hypot(p.x - prev.x, p.y - prev.y);
      if (d < 0.01) break;
      pts.push(p); len += d; prev = p;
    }
    return pts;
  };

  const smoothPath = (xs, ys) => {
    const n = Math.min(xs.length, ys.length);
    if (n < 2) return "";
    let d = "M" + round(xs[0]) + " " + round(ys[0]);
    for (let i = 1; i < n - 1; i++) {
      d += "Q" + round(xs[i]) + " " + round(ys[i]) + " " + round((xs[i] + xs[i + 1]) / 2) + " " + round((ys[i] + ys[i + 1]) / 2);
    }
    return d + "L" + round(xs[n - 1]) + " " + round(ys[n - 1]);
  };

  const scrollProgress = (top, height, viewport) => {
    if (!(viewport > 0) || !Number.isFinite(top)) return 1;
    const span = Math.max(1, Math.min(Number.isFinite(height) && height > 0 ? height : viewport, viewport) * 0.7);
    return clamp01((viewport - top) / span);
  };

  const stepWind = (wind, target, dt, rate) => {
    const want = (target - wind) * (1 - Math.exp(-Math.max(0, dt) * 5));
    const cap = Math.max(0, rate) * Math.max(0, dt);
    const next = wind + Math.max(-cap, Math.min(cap, want));
    return Math.abs(target - next) < 0.0005 ? target : clamp01(next);
  };

  const makeRope = (pts) => {
    const n = pts.length;
    const x = new Float64Array(n), y = new Float64Array(n);
    pts.forEach((p, i) => { x[i] = p.x; y[i] = p.y; });
    return { x, y, px: Float64Array.from(x), py: Float64Array.from(y), seg: n > 1 ? polyLength(pts) / (n - 1) : 0 };
  };

  const stepRope = (r, tied, rest, locked, attract, drag = null, iterations = 12) => {
    const n = r.x.length;
    const lockN = Math.max(1, Math.min(n, Math.floor(locked)));
    const pinned = (i) => i < lockN || (drag !== null && drag.i === i);
    for (let i = 0; i < n; i++) {
      if (drag && drag.i === i) {
        r.px[i] = r.x[i]; r.py[i] = r.y[i]; r.x[i] = drag.x; r.y[i] = drag.y;
      } else if (i < lockN) {
        const t = tied[i];
        r.px[i] = r.x[i]; r.py[i] = r.y[i];
        if (t) {
          const k = i === 0 ? 1 : 0.24;
          r.x[i] += (t.x - r.x[i]) * k;
          r.y[i] += (t.y - r.y[i]) * k;
        }
      } else {
        const vx = (r.x[i] - r.px[i]) * 0.9, vy = (r.y[i] - r.py[i]) * 0.9;
        r.px[i] = r.x[i]; r.py[i] = r.y[i];
        r.x[i] += vx; r.y[i] += vy;
        const q = rest[i];
        if (q && attract > 0) { r.x[i] += (q.x - r.x[i]) * attract; r.y[i] += (q.y - r.y[i]) * attract; }
      }
    }
    const seg = r.seg;
    for (let k = 0; k < iterations; k++) {
      for (let i = 0; i < n - 1; i++) {
        const a = pinned(i), b = pinned(i + 1);
        if (a && b) continue;
        const dx = r.x[i + 1] - r.x[i], dy = r.y[i + 1] - r.y[i];
        const d = Math.hypot(dx, dy) || 1e-6;
        const diff = (d - seg) / d;
        if (a) { r.x[i + 1] -= dx * diff; r.y[i + 1] -= dy * diff; }
        else if (b) { r.x[i] += dx * diff; r.y[i] += dy * diff; }
        else {
          r.x[i] += dx * diff * 0.5; r.y[i] += dy * diff * 0.5;
          r.x[i + 1] -= dx * diff * 0.5; r.y[i + 1] -= dy * diff * 0.5;
        }
      }
    }
  };

  const nearestFree = (r, x, y, locked, reach) => {
    let best = -1, bd = reach * reach;
    for (let i = Math.max(1, Math.floor(locked)); i < r.x.length; i++) {
      const d = (r.x[i] - x) ** 2 + (r.y[i] - y) ** 2;
      if (d < bd) { bd = d; best = i; }
    }
    return best;
  };

  const SEGMENTS = 96;

  // ------------------------------------------------------------------ one footer
  function init(root) {
    const q = (sel) => root.querySelector(sel);
    const topBtn = q(".stt-btn-top"), botBtn = q(".stt-btn-bot");
    const spinTop = topBtn && topBtn.querySelector(".stt-spin");
    const spinBot = botBtn && botBtn.querySelector(".stt-spin");
    const flap = q(".stt-flap"), letter = q(".stt-letter"), cordEl = q(".stt-cord");
    const shadowP = q(".stt-cord-shadow"), bodyP = q(".stt-cord-body"), twistP = q(".stt-cord-twist");
    const hitP = q(".stt-hit"), tipL = q(".stt-cord-tip");
    if (!topBtn || !botBtn || !flap || !letter || !cordEl) return;

    const s = {
      rope: null, tied: [], rest: [], w: 0, h: 0, scale: 1, cordW: 3, wind: 0,
      intent: "sealed", fast: false, attract: 0.05, drag: null, seenAt: 0, holdUntil: 0,
      acc: 0, last: 0, raf: 0, visible: false, reduced: false, loose: true, signed: false, open: false, ptr: null,
    };

    // signature write-in: stamp each stroke's length and start time
    root.querySelectorAll(".stt-sign path").forEach((p, i, all) => {
      let at = 0;
      for (let k = 0; k < i; k++) at += Math.max(0.14, (Math.ceil(all[k].getTotalLength()) + 2) / 620) + 0.06;
      const l = Math.ceil(p.getTotalLength()) + 2;
      p.style.setProperty("--l", String(l));
      p.style.setProperty("--d", Math.max(0.14, l / 620).toFixed(2) + "s");
      p.style.setProperty("--w", at.toFixed(2) + "s");
    });

    const setOpen = (v) => {
      root.classList.toggle("is-open", v);
      if (v) letter.removeAttribute("inert"); else letter.setAttribute("inert", "");
      [topBtn, botBtn].forEach((b) => b.setAttribute("aria-expanded", String(v)));
      topBtn.tabIndex = v ? -1 : 0;
      if (v) topBtn.setAttribute("aria-hidden", "true"); else topBtn.removeAttribute("aria-hidden");
      botBtn.setAttribute("aria-label", v ? "Tie the envelope back up" : "Untie the envelope");
    };
    setOpen(false);

    const draw = () => {
      const r = s.rope;
      if (!r) return;
      const d = smoothPath(r.x, r.y);
      [shadowP, bodyP, twistP, hitP].forEach((p) => p && p.setAttribute("d", d));
      const n = r.x.length;
      if (tipL && n > 2) {
        const ex = r.x[n - 1], ey = r.y[n - 1];
        const dx = ex - r.x[n - 3], dy = ey - r.y[n - 3];
        const l = Math.hypot(dx, dy) || 1, len = s.cordW * 3.4;
        tipL.setAttribute("x1", String(round(ex - (dx / l) * len)));
        tipL.setAttribute("y1", String(round(ey - (dy / l) * len)));
        tipL.setAttribute("x2", String(round(ex)));
        tipL.setAttribute("y2", String(round(ey)));
      }
      const w = s.cordW;
      bodyP.setAttribute("stroke-width", String(w));
      shadowP.setAttribute("stroke-width", String(w + 1.2));
      twistP.setAttribute("stroke-width", String(round(w * 0.42)));
      twistP.setAttribute("stroke-dasharray", round(w * 0.9) + " " + round(w * 1.25));
      if (tipL) tipL.setAttribute("stroke-width", String(round(w * 1.55)));
    };

    const measure = () => {
      const rr = root.getBoundingClientRect();
      s.scale = (root.offsetWidth ? rr.width / root.offsetWidth : 1) || 1;
      const local = (el) => {
        const b = el.getBoundingClientRect();
        return { x: (b.left + b.width / 2 - rr.left) / s.scale, y: (b.top + b.height / 2 - rr.top) / s.scale };
      };
      const top = local(topBtn), bottom = local(botBtn);
      const r = topBtn.offsetWidth / 2;
      s.w = root.offsetWidth; s.h = root.offsetHeight;
      s.cordW = Math.max(2.2, Math.min(3.6, r * 0.036));
      const seam = flap.offsetHeight;
      const tiedRaw = tiePath(top, bottom, r * 0.4, r * 0.95);
      const L = polyLength(tiedRaw);
      s.tied = resample(tiedRaw, SEGMENTS);
      const pad = Math.max(10, r * 0.2);
      const box = { left: pad, top: seam + pad, right: s.w - pad, bottom: s.h - pad };
      const narrow = s.w < 640;
      s.rest = resample(restPath(bottom, L, r * (narrow ? 0.58 : 0.66), box, narrow ? 1.5 : 1.4, 2), SEGMENTS);
      cordEl.setAttribute("viewBox", "0 0 " + s.w + " " + s.h);
      cordEl.setAttribute("width", String(s.w));
      cordEl.setAttribute("height", String(s.h));
      if (!s.rope || s.rope.x.length !== s.tied.length) {
        s.rope = makeRope(s.wind > 0.5 ? s.tied : s.rest);
      } else {
        s.rope.seg = L / SEGMENTS;
        const k = Math.floor(s.wind * (SEGMENTS + 1));
        for (let i = 0; i < s.rope.x.length; i++) {
          const p = i < k ? s.tied[i] : s.rest[i];
          s.rope.x[i] = s.rope.px[i] = p.x;
          s.rope.y[i] = s.rope.py[i] = p.y;
        }
      }
      draw();
    };

    const tick = (now) => {
      s.raf = 0;
      if (!s.rope) return;
      const dt = Math.min(0.05, s.last ? (now - s.last) / 1000 : 0.016);
      s.last = now;
      const rect = root.getBoundingClientRect();
      const p = scrollProgress(rect.top, rect.height, window.innerHeight);
      const started = s.seenAt > 0 && now - s.seenAt > (s.reduced ? 0 : 900);
      const target = s.intent === "sealed" && started && now >= s.holdUntil ? p : 0;
      s.wind = s.reduced ? target : stepWind(s.wind, target, dt, s.fast ? 1.5 : 0.85);
      if (s.wind === target) s.fast = false;
      const locked = s.wind * (SEGMENTS + 1);
      if (spinTop) spinTop.style.transform = "rotate(" + round(s.wind * 540) + "deg)";
      if (spinBot) spinBot.style.transform = "rotate(" + round(s.wind * -200) + "deg)";

      if (s.reduced) {
        const k = Math.floor(locked);
        for (let i = 0; i < s.rope.x.length; i++) {
          const pt = i < Math.max(1, k) ? s.tied[i] : s.rest[i];
          s.rope.x[i] = s.rope.px[i] = pt.x;
          s.rope.y[i] = s.rope.py[i] = pt.y;
        }
      } else {
        s.acc += dt;
        while (s.acc >= 1 / 60) {
          s.acc -= 1 / 60;
          const ptr = s.ptr;
          if (ptr && !s.drag) {
            const reach = 46;
            for (let i = Math.max(1, Math.floor(locked)); i < s.rope.x.length; i++) {
              const dx = s.rope.x[i] - ptr.x, dy = s.rope.y[i] - ptr.y, d2 = dx * dx + dy * dy;
              if (d2 < reach * reach) {
                const f = (1 - Math.sqrt(d2) / reach) * 0.22;
                s.rope.x[i] += ptr.vx * f;
                s.rope.y[i] += ptr.vy * f;
              }
            }
            ptr.vx *= 0.6; ptr.vy *= 0.6;
          }
          stepRope(s.rope, s.tied, s.rest, locked, s.attract, s.drag);
        }
      }
      draw();

      const isLoose = locked < SEGMENTS * 0.98;
      if (isLoose !== s.loose) { s.loose = isLoose; cordEl.classList.toggle("is-loose", isLoose); }
      if (!s.signed && s.wind > 0.985) { s.signed = true; root.classList.add("is-signed"); }
      if (s.intent === "open" && s.wind < 0.015 && !s.open) { s.open = true; setOpen(true); }
      if (s.visible) s.raf = requestAnimationFrame(tick);
    };

    const wake = () => { if (!s.raf && s.visible) { s.last = 0; s.raf = requestAnimationFrame(tick); } };

    const toggle = (want) => {
      const next = want === undefined ? s.intent === "sealed" : want;
      if (next === (s.intent === "open")) return;
      s.fast = true; s.attract = 0.05; s.drag = null;
      if (next) {
        s.intent = "open"; // unwind first; the loop folds the flap back once the cord is off
      } else {
        s.open = false; s.intent = "sealed";
        s.holdUntil = performance.now() + (s.reduced ? 0 : 650);
        setOpen(false);
      }
      wake();
    };
    topBtn.addEventListener("click", () => toggle(true));
    botBtn.addEventListener("click", () => toggle());
    const tieBack = q(".stt-ghost");
    if (tieBack) tieBack.addEventListener("click", () => toggle(false));

    // copy-to-clipboard values (the SPARQL endpoint URL)
    root.querySelectorAll("[data-copy]").forEach((btn) => {
      const pill = btn.querySelector(".stt-copied"), status = btn.parentNode.querySelector("[role=status]");
      let timer = 0;
      btn.addEventListener("click", async () => {
        try { await navigator.clipboard.writeText(btn.dataset.copy); } catch (e) { window.location.href = btn.dataset.copy; return; }
        if (pill) pill.classList.add("is-on");
        if (status) status.textContent = "Copied";
        clearTimeout(timer);
        timer = setTimeout(() => { if (pill) pill.classList.remove("is-on"); if (status) status.textContent = ""; }, 2200);
      });
    });

    // dragging the loose cord
    const toLocal = (e) => {
      const rr = root.getBoundingClientRect();
      return { x: (e.clientX - rr.left) / s.scale, y: (e.clientY - rr.top) / s.scale };
    };
    hitP.addEventListener("pointerdown", (e) => {
      if (!s.rope) return;
      const p = toLocal(e);
      const i = nearestFree(s.rope, p.x, p.y, s.wind * (SEGMENTS + 1), 30);
      if (i < 0) return;
      e.preventDefault();
      hitP.setPointerCapture(e.pointerId);
      s.drag = { i, x: p.x, y: p.y, id: e.pointerId };
      s.attract = 0;
      cordEl.classList.add("is-drag");
      wake();
    });
    hitP.addEventListener("pointermove", (e) => {
      if (!s.drag || s.drag.id !== e.pointerId) return;
      const p = toLocal(e);
      s.drag.x = Math.min(s.w - 4, Math.max(4, p.x));
      s.drag.y = Math.min(s.h - 4, Math.max(4, p.y));
    });
    const up = (e) => {
      if (!s.drag || s.drag.id !== e.pointerId) return;
      s.drag = null;
      cordEl.classList.remove("is-drag");
    };
    hitP.addEventListener("pointerup", up);
    hitP.addEventListener("pointercancel", up);
    root.addEventListener("pointermove", (e) => {
      if (e.pointerType !== "mouse") return;
      const p = toLocal(e), prev = s.ptr;
      const cap = (v) => Math.max(-14, Math.min(14, v));
      s.ptr = { x: p.x, y: p.y, vx: prev ? cap(p.x - prev.x) : 0, vy: prev ? cap(p.y - prev.y) : 0 };
    });
    root.addEventListener("pointerleave", () => (s.ptr = null));

    const mq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
    s.reduced = !!(mq && mq.matches);
    if (mq && mq.addEventListener) mq.addEventListener("change", () => (s.reduced = mq.matches));

    measure();
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => measure()).observe(root);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(measure).catch(() => {});
    if (typeof IntersectionObserver !== "undefined") {
      new IntersectionObserver((entries) => {
        const on = entries.some((e) => e.isIntersecting);
        s.visible = on;
        if (on && !s.seenAt) { s.seenAt = performance.now(); root.classList.add("is-in"); }
        if (on) wake();
      }, { threshold: 0.12 }).observe(root);
    } else {
      s.visible = true; s.seenAt = performance.now(); root.classList.add("is-in"); wake();
    }
  }

  document.querySelectorAll(".stt").forEach(init);
})();
