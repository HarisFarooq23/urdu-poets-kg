/* Silsila hero: vanilla-JS port of the "SlhtteHero" React component supplied by the team.
   Layers: DOM photos -> WebGL2 liquid-ripple canvas -> wordmark -> drafting guides -> UI.
   The WebGL pass re-renders the three DOM photo rectangles in greyscale and displaces them
   with an additive field of ripples dropped by the pointer (or by touch). Without WebGL2, or
   with prefers-reduced-motion, the plain DOM photos stay visible. */
(function () {
  "use strict";

  const PASS1_VS = `#version 300 es
precision highp float;
layout(location = 0) in vec2 aQuad;
layout(location = 1) in vec2 aCenter;
layout(location = 2) in float aRadius;
layout(location = 3) in float aStrength;
layout(location = 4) in float aAngle;
uniform vec2 uRes;
out vec2 vLocal;
out float vStrength;
out float vAngle;
void main() {
  vec2 local = aQuad * 1.15;
  vec2 px = aCenter + local * aRadius;
  vec2 ndc = vec2((px.x / uRes.x) * 2.0 - 1.0, 1.0 - (px.y / uRes.y) * 2.0);
  gl_Position = vec4(ndc, 0.0, 1.0);
  vLocal = local;
  vStrength = aStrength;
  vAngle = aAngle;
}`;

  const PASS1_FS = `#version 300 es
precision highp float;
in vec2 vLocal;
in float vStrength;
in float vAngle;
out vec4 outColor;
void main() {
  float r = length(vLocal);
  float a = atan(vLocal.y, vLocal.x) + vAngle;
  float rd = r * (1.0 + 0.07 * sin(3.0 * a) + 0.05 * sin(5.0 * a + 1.7));
  float fall = 1.0 - smoothstep(0.5, 1.0, rd);
  float core = mix(0.45, 1.0, smoothstep(0.0, 0.55, rd));
  float v = fall * core * vStrength;
  outColor = vec4(v, 0.0, 0.0, 1.0);
}`;

  const PASS2_VS = `#version 300 es
precision highp float;
layout(location = 0) in vec2 aPos;
uniform vec2 uRes;
out vec2 vTexUv;
out vec2 vCss;
void main() {
  gl_Position = vec4(aPos, 0.0, 1.0);
  vTexUv = aPos * 0.5 + 0.5;
  vCss = vec2(vTexUv.x * uRes.x, (1.0 - vTexUv.y) * uRes.y);
}`;

  const PASS2_FS = `#version 300 es
precision highp float;
in vec2 vTexUv;
in vec2 vCss;
uniform sampler2D uField;
uniform sampler2D uTex0;
uniform sampler2D uTex1;
uniform sampler2D uTex2;
uniform vec4 uRect0;
uniform vec4 uRect1;
uniform vec4 uRect2;
uniform float uAspect0;
uniform float uAspect1;
uniform float uAspect2;
uniform float uScale;
out vec4 outColor;

vec3 samplePhoto(sampler2D tex, vec4 rect, float imgAspect, vec2 sp, vec2 dpx, vec2 dpy, out float alpha) {
  vec2 minB = rect.xy;
  vec2 maxB = rect.xy + rect.zw;
  float pxW = max(length(vec2(dpx.x, dpy.x)), 1e-4);
  float pxH = max(length(vec2(dpx.y, dpy.y)), 1e-4);
  float aL = clamp((sp.x - minB.x) / pxW + 0.5, 0.0, 1.0);
  float aR = clamp((maxB.x - sp.x) / pxW + 0.5, 0.0, 1.0);
  float aT = clamp((sp.y - minB.y) / pxH + 0.5, 0.0, 1.0);
  float aB = clamp((maxB.y - sp.y) / pxH + 0.5, 0.0, 1.0);
  alpha = aL * aR * aT * aB;
  vec2 local = (sp - rect.xy) / rect.zw;
  float rectAspect = rect.z / max(rect.w, 1.0);
  vec2 scaleUv = vec2(1.0);
  if (imgAspect > rectAspect) { scaleUv.x = rectAspect / imgAspect; } else { scaleUv.y = imgAspect / rectAspect; }
  vec2 uv = (local - 0.5) * scaleUv + 0.5;
  vec2 uvFactor = scaleUv / max(rect.zw, vec2(1.0));
  vec3 col = textureGrad(tex, clamp(uv, 0.0, 1.0), dpx * uvFactor, dpy * uvFactor).rgb;
  float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
  return vec3(lum);
}

void main() {
  float v = texture(uField, vTexUv).r;
  float ang = 6.28318530718 * v;
  vec2 sp = vCss + vec2(sin(ang), cos(ang)) * v * 150.0 * uScale;
  vec2 dpx = dFdx(sp);
  vec2 dpy = dFdy(sp);
  float a0, a1, a2;
  vec3 c0 = samplePhoto(uTex0, uRect0, uAspect0, sp, dpx, dpy, a0);
  vec3 c1 = samplePhoto(uTex1, uRect1, uAspect1, sp, dpx, dpy, a1);
  vec3 c2 = samplePhoto(uTex2, uRect2, uAspect2, sp, dpx, dpy, a2);
  vec3 color = vec3(0.0);
  color = mix(color, c0, a0);
  color = mix(color, c1, a1);
  color = mix(color, c2, a2);
  outColor = vec4(color, 1.0);
}`;

  function initHero(hero) {
    const $ = (sel) => hero.querySelector(sel);
    const svhProbe = document.querySelector(".hero-svh-probe");
    const canvas = $(".hero-canvas");
    const photoEls = Array.from(hero.querySelectorAll(".hero-photo"));
    const wordmark = $(".hero-wordmark");
    const wmL = $(".hero-wm-ref");
    const wmProbe = $(".hero-wm-probe");
    const guidesSvg = $(".hero-guides-svg");
    const guideXHeight = $(".hero-guide-xheight");
    const guideBaseline = $(".hero-guide-baseline");
    const navMain = $(".hero-nav-main");
    const navLang = $(".hero-nav-lang");
    const taglineEl = $(".hero-tagline");
    const linkList = $(".hero-link-list");
    const linkListInner = $(".hero-link-list-inner");
    const linkBar = $(".hero-link-bar");
    if (!svhProbe || !canvas || photoEls.length !== 3 || !wordmark || !wmL || !wmProbe || !guidesSvg ||
        !guideXHeight || !guideBaseline || !navMain || !navLang || !taglineEl || !linkList ||
        !linkListInner || !linkBar) return;

    const wmLetters = Array.from(wordmark.querySelectorAll(".hero-wm-letter"));
    const linkRows = Array.from(linkListInner.querySelectorAll(".hero-link-row"));
    const reducedMotion = typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!reducedMotion) hero.classList.add("hero-js-anim");

    const defaultActive = parseInt(hero.dataset.active || "0", 10);
    const activeRowIndex = Math.max(0, Math.min(linkRows.length - 1, defaultActive));
    let hoveredOrFocusedRow = null;
    let layoutMode = "desktop";
    let currentPhotoHeightPx = 504;
    const measureCtx = document.createElement("canvas").getContext("2d");

    const getSVH = () => { const h = svhProbe.getBoundingClientRect().height; return h > 0 ? h : window.innerHeight; };
    const clearInline = (el) => {
      ["left", "right", "top", "bottom", "width", "height", "fontSize", "transform"].forEach((k) => (el.style[k] = ""));
    };

    const updateGuides = () => {
      const svgRect = guidesSvg.getBoundingClientRect();
      if (svgRect.width <= 0 || svgRect.height <= 0) return;
      const probeRect = wmProbe.getBoundingClientRect();
      const lStyle = window.getComputedStyle(wmL);
      const fontSize = parseFloat(lStyle.fontSize) || 100;
      let xHeightPx = fontSize * 0.54;
      if (measureCtx) {
        measureCtx.font = `400 ${fontSize}px ${lStyle.fontFamily}`;
        const m = measureCtx.measureText("x");
        if (m.actualBoundingBoxAscent > 0) xHeightPx = m.actualBoundingBoxAscent;
      }
      const baselineY = probeRect.top;
      const scaleY = 900 / svgRect.height;
      const baseSvgY = (baselineY - svgRect.top) * scaleY;
      const xhSvgY = (baselineY - xHeightPx - svgRect.top) * scaleY;
      guideBaseline.setAttribute("y1", baseSvgY.toFixed(2));
      guideBaseline.setAttribute("y2", baseSvgY.toFixed(2));
      guideXHeight.setAttribute("y1", xhSvgY.toFixed(2));
      guideXHeight.setAttribute("y2", xhSvgY.toFixed(2));
    };

    const positionLinkBar = (index, instant) => {
      const row = linkRows[index] || linkRows[activeRowIndex];
      if (!row) return;
      const x = row.offsetLeft, y = row.offsetTop + 2, w = row.offsetWidth, h = Math.max(4, row.offsetHeight - 4);
      const prev = linkBar.style.transition;
      if (instant) linkBar.style.transition = "none";
      linkBar.style.width = `${w}px`;
      linkBar.style.height = `${h}px`;
      linkBar.style.transform = `translate3d(${x}px, ${y}px, 0)`;
      if (instant) { void linkBar.offsetWidth; linkBar.style.transition = prev; }
    };

    const applyLayout = () => {
      const vw = hero.clientWidth || document.documentElement.clientWidth, svh = getSVH(), vh = window.innerHeight;
      const portrait = vw <= vh;
      if (portrait && vw < 600) layoutMode = "phone";
      else if (portrait) layoutMode = "tablet";
      else if (vh <= 540) layoutMode = "landscape-short";
      else layoutMode = "desktop";
      hero.dataset.mode = layoutMode;

      photoEls.forEach(clearInline);
      [wordmark, guidesSvg, taglineEl, linkList].forEach(clearInline);
      const heroRect = hero.getBoundingClientRect();
      const H = heroRect.height || svh;

      if (layoutMode === "desktop") {
        currentPhotoHeightPx = photoEls[0].getBoundingClientRect().height || 504;
      } else if (layoutMode === "landscape-short") {
        const targetH = Math.max(80, svh - 142);
        let photoH = targetH, photoW = (photoH * 396) / 504, gap = (photoW * 102) / 396;
        const maxRowW = vw - 32, rawRowW = photoW * 3 + gap * 2;
        if (rawRowW > maxRowW && rawRowW > 0) { const s = maxRowW / rawRowW; photoW *= s; photoH *= s; gap *= s; }
        const topY = 44 + (targetH - photoH) / 2;
        const startX = (vw - (photoW * 3 + gap * 2)) / 2;
        photoEls.forEach((img, i) => {
          img.style.width = `${photoW}px`; img.style.height = `${photoH}px`;
          img.style.top = `${topY}px`; img.style.left = `${startX + i * (photoW + gap)}px`;
        });
        const wmCenterY = topY + photoH / 2;
        wordmark.style.left = "50%"; wordmark.style.top = `${wmCenterY}px`; wordmark.style.fontSize = `${photoH * 0.42}px`;
        const u = Math.min(vw / 1440, svh / 900);
        guidesSvg.style.width = `${1440 * u}px`; guidesSvg.style.height = `${900 * u}px`;
        guidesSvg.style.left = "50%"; guidesSvg.style.top = `${wmCenterY}px`;
        currentPhotoHeightPx = photoH;
      } else if (layoutMode === "phone") {
        const p = Math.min(vw / 390, H / 844);
        const rowH = Math.max(24, 23 * p), margin = Math.max(16, 18 * p);
        const navRect = navMain.getBoundingClientRect();
        const topBottom = Math.max(navRect.bottom - heroRect.top, margin + rowH * 5);
        const bottomTop = linkList.getBoundingClientRect().top - heroRect.top;
        const freeArea = Math.max(160, bottomTop - topBottom);
        let photoH = freeArea * 0.475, photoW = photoH / 1.27;
        const maxHForGap = (freeArea - 18 - 16) / 2;
        if (photoH > maxHForGap) { photoH = Math.max(90, maxHForGap); photoW = photoH / 1.27; }
        const maxW = (vw - margin * 2 - 12) * 0.56;
        if (photoW > maxW) { photoW = maxW; photoH = photoW * 1.27; }
        const zigH = photoH * 2 + 18, zigTop = topBottom + (freeArea - zigH) / 2;
        const leftX = margin, rightX = vw - margin - photoW, midY = zigTop + (zigH - photoH) / 2;
        const place = [[leftX, zigTop], [rightX, midY], [leftX, zigTop + photoH + 18]];
        photoEls.forEach((img, i) => {
          img.style.width = `${photoW}px`; img.style.height = `${photoH}px`;
          img.style.left = `${place[i][0]}px`; img.style.top = `${place[i][1]}px`;
        });
        const wmCenterY = zigTop + zigH / 2;
        wordmark.style.left = "50%"; wordmark.style.top = `${wmCenterY}px`;
        wordmark.style.fontSize = `${Math.min(vw * 0.25, photoH * 0.62)}px`;
        const guideW = (vw * 1440) / 880, guideH = (guideW * 900) / 1440;
        guidesSvg.style.width = `${guideW}px`; guidesSvg.style.height = `${guideH}px`;
        guidesSvg.style.left = "50%"; guidesSvg.style.top = `${wmCenterY}px`;
        currentPhotoHeightPx = photoH;
      } else {
        const p = Math.min(vw / 768, H / 1024);
        const rowH = Math.max(24, 23 * p), margin = Math.max(16, 18 * p);
        const navRect = navMain.getBoundingClientRect();
        const topBottom = Math.max(navRect.bottom - heroRect.top, margin + rowH * 5);
        const bottomTop = linkList.getBoundingClientRect().top - heroRect.top;
        const freeArea = Math.max(180, bottomTop - topBottom);
        const gap = vw * 0.034;
        let photoW = (vw - margin * 2 - gap * 2) / 3, photoH = photoW * 1.42;
        if (photoH > freeArea - 24) { photoH = Math.max(120, freeArea - 24); photoW = photoH / 1.42; }
        const startX = (vw - (photoW * 3 + gap * 2)) / 2;
        const rowTop = topBottom + (freeArea - photoH) / 2;
        photoEls.forEach((img, i) => {
          img.style.width = `${photoW}px`; img.style.height = `${photoH}px`;
          img.style.left = `${startX + i * (photoW + gap)}px`; img.style.top = `${rowTop}px`;
        });
        const wmCenterY = rowTop + photoH / 2;
        wordmark.style.left = "50%"; wordmark.style.top = `${wmCenterY}px`; wordmark.style.fontSize = `${vw * 0.18}px`;
        const guideW = (vw * 1440) / 880, guideH = (guideW * 900) / 1440;
        guidesSvg.style.width = `${guideW}px`; guidesSvg.style.height = `${guideH}px`;
        guidesSvg.style.left = "50%"; guidesSvg.style.top = `${wmCenterY}px`;
        currentPhotoHeightPx = photoH;
      }
      updateGuides();
      positionLinkBar(hoveredOrFocusedRow !== null ? hoveredOrFocusedRow : activeRowIndex, true);
    };

    // hover dimming of sibling links
    const bindHoverDim = (container) => {
      const links = Array.from(container.querySelectorAll("a"));
      const update = () => container.classList.toggle("hero-hovering",
        links.some((a) => a.matches(":hover") || a === document.activeElement));
      links.forEach((a) => ["pointerenter", "pointerleave", "focus", "blur"].forEach((ev) => a.addEventListener(ev, update)));
      container.addEventListener("pointerleave", () => container.classList.remove("hero-hovering"));
    };
    bindHoverDim(navMain);
    bindHoverDim(navLang);

    // quick-links sliding bar
    linkRows.forEach((row, idx) => {
      const onEnter = () => { hoveredOrFocusedRow = idx; positionLinkBar(idx, false); };
      row.addEventListener("pointerenter", onEnter);
      row.addEventListener("focus", onEnter);
    });
    linkListInner.addEventListener("pointerleave", () => {
      if (!linkListInner.contains(document.activeElement)) { hoveredOrFocusedRow = null; positionLinkBar(activeRowIndex, false); }
    });
    linkListInner.addEventListener("focusout", (e) => {
      if (!linkListInner.contains(e.relatedTarget)) { hoveredOrFocusedRow = null; positionLinkBar(activeRowIndex, false); }
    });

    // ---------------------------------------------------------------- WebGL2 liquid ripples
    const MAX_RIPPLES = 160, RIPPLE_LIFE = 2.6, DROP_MIN_DIST = 1, DROP_MIN_INTERVAL = 15;
    let gl = null, webglReady = false, contextLost = false;
    let pass1Prog = null, pass2Prog = null, quadBuf = null, instBuf = null, quadVao1 = null, quadVao2 = null;
    let fieldFbo = null, fieldTex = null, fieldW = 1, fieldH = 1, canvasW = 1, canvasH = 1, cssW = 1, cssH = 1;
    const photoTextures = [null, null, null];
    const photoAspects = [1050 / 1406, 1050 / 1406, 1050 / 1406];
    let u1Res = null, u2 = {};
    const instData = new Float32Array(MAX_RIPPLES * 5);
    const ripples = [];
    let nextAngle = 0, rafId = 0, resizeRaf = 0, lastDropTime = -Infinity, lastPointer = null;
    const activeTouches = new Map();
    let sweepStartTime = 0, sweepActive = false, lastSweepDrop = -Infinity;
    const sweepDuration = 1300;
    let safetyTimerId = 0, entranceStarted = false, photosDecoded = false;

    const getRippleScale = () => Math.max(0.45, Math.min(1.8, currentPhotoHeightPx / 500));

    const compileShader = (type, src) => {
      const s = gl.createShader(type);
      if (!s) return null;
      gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { gl.deleteShader(s); return null; }
      return s;
    };
    const linkProgram = (vsSrc, fsSrc) => {
      const vs = compileShader(gl.VERTEX_SHADER, vsSrc), fs = compileShader(gl.FRAGMENT_SHADER, fsSrc);
      if (!vs || !fs) return null;
      const p = gl.createProgram();
      gl.attachShader(p, vs); gl.attachShader(p, fs); gl.linkProgram(p);
      gl.deleteShader(vs); gl.deleteShader(fs);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { gl.deleteProgram(p); return null; }
      return p;
    };

    const createFieldTarget = (w, h) => {
      if (fieldTex) gl.deleteTexture(fieldTex);
      if (fieldFbo) gl.deleteFramebuffer(fieldFbo);
      fieldW = Math.max(1, Math.round(w * 0.5)); fieldH = Math.max(1, Math.round(h * 0.5));
      fieldTex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, fieldTex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      fieldFbo = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, fieldFbo);
      const configs = [[gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT], [gl.R16F, gl.RED, gl.HALF_FLOAT], [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE]];
      let ok = false;
      for (const [internalFormat, format, type] of configs) {
        gl.texImage2D(gl.TEXTURE_2D, 0, internalFormat, fieldW, fieldH, 0, format, type, null);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, fieldTex, 0);
        if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) { ok = true; break; }
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return ok;
    };

    const resizeCanvas = () => {
      if (!gl || contextLost) return;
      const rect = hero.getBoundingClientRect();
      cssW = Math.max(1, rect.width); cssH = Math.max(1, rect.height);
      let dpr = Math.min(window.devicePixelRatio || 1, 2);
      if (cssW * dpr > 3000) dpr = 3000 / cssW;
      canvasW = Math.max(1, Math.round(cssW * dpr)); canvasH = Math.max(1, Math.round(cssH * dpr));
      if (canvas.width !== canvasW || canvas.height !== canvasH) { canvas.width = canvasW; canvas.height = canvasH; }
      const tw = Math.max(1, Math.round(cssW * 0.5)), th = Math.max(1, Math.round(cssH * 0.5));
      if (!fieldFbo || fieldW !== tw || fieldH !== th) createFieldTarget(cssW, cssH);
    };

    const uploadTexture = (img, idx) => {
      if (photoTextures[idx]) gl.deleteTexture(photoTextures[idx]);
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const aniso = gl.getExtension("EXT_texture_filter_anisotropic");
      if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT,
        Math.min(4, gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
      photoTextures[idx] = tex;
      if (img.naturalWidth > 0 && img.naturalHeight > 0) photoAspects[idx] = img.naturalWidth / img.naturalHeight;
    };

    const sampleSweepPoint = (progress) => {
      const heroRect = hero.getBoundingClientRect();
      const c = photoEls.map((el) => {
        const r = el.getBoundingClientRect();
        return { x: r.left - heroRect.left + r.width * 0.5, y: r.top - heroRect.top + r.height * 0.5, h: r.height };
      });
      const [p0, p1, p2] = c;
      const ctrlX = 2 * p1.x - 0.5 * (p0.x + p2.x), ctrlY = 2 * p1.y - 0.5 * (p0.y + p2.y);
      const isRow = layoutMode !== "phone";
      const t = isRow ? -0.06 + progress * 1.12 : progress, omt = 1 - t;
      const x = omt * omt * p0.x + 2 * omt * t * ctrlX + t * t * p2.x;
      let y = omt * omt * p0.y + 2 * omt * t * ctrlY + t * t * p2.y;
      if (isRow) y += Math.sin(6.8 * progress) * 0.22 * ((p0.h + p1.h + p2.h) / 3);
      return { x, y };
    };

    const renderFrame = (now) => {
      if (!gl || !webglReady || contextLost) return;
      if (sweepActive) {
        const elapsed = now - sweepStartTime, progress = Math.min(1, elapsed / sweepDuration);
        if (now - lastSweepDrop >= DROP_MIN_INTERVAL || elapsed === 0) {
          const pt = sampleSweepPoint(progress);
          if (ripples.length >= MAX_RIPPLES) ripples.shift();
          ripples.push({ cx: pt.x, cy: pt.y, birth: now, startAngle: nextAngle });
          nextAngle += 2.4; lastSweepDrop = now;
        }
        if (progress >= 1) sweepActive = false;
      }
      const scale = getRippleScale();
      let count = 0;
      for (let i = ripples.length - 1; i >= 0; i--) {
        const rp = ripples[i], t = (now - rp.birth) * 0.001;
        if (t >= RIPPLE_LIFE) { ripples.splice(i, 1); continue; }
        let fade = 1;
        if (t >= 2.0) { const u = Math.min(1, (t - 2.0) / 0.6); fade = 1 - u * u * (3 - 2 * u); }
        const base = count * 5;
        instData[base] = rp.cx; instData[base + 1] = rp.cy;
        instData[base + 2] = (600 - 410 * Math.exp(-t / 0.9)) * scale * 0.5;
        instData[base + 3] = 0.5 * Math.exp(-t / 0.33) * fade;
        instData[base + 4] = rp.startAngle + 0.5 * t;
        count++;
      }
      // pass 1: half-resolution additive ripple field
      gl.bindFramebuffer(gl.FRAMEBUFFER, fieldFbo);
      gl.viewport(0, 0, fieldW, fieldH);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      if (count > 0) {
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
        gl.useProgram(pass1Prog); gl.uniform2f(u1Res, cssW, cssH);
        gl.bindVertexArray(quadVao1);
        gl.bindBuffer(gl.ARRAY_BUFFER, instBuf);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, instData.subarray(0, count * 5));
        gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, count);
        gl.disable(gl.BLEND);
      }
      // pass 2: distort the real DOM photo rectangles
      const heroRect = hero.getBoundingClientRect();
      const rs = photoEls.map((el) => el.getBoundingClientRect());
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, canvasW, canvasH);
      gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(pass2Prog);
      gl.uniform2f(u2.uRes, cssW, cssH);
      gl.uniform1f(u2.uScale, scale);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, fieldTex); gl.uniform1i(u2.uField, 0);
      for (let i = 0; i < 3; i++) {
        gl.activeTexture(gl.TEXTURE1 + i); gl.bindTexture(gl.TEXTURE_2D, photoTextures[i]);
        gl.uniform1i(u2["uTex" + i], 1 + i);
        gl.uniform4f(u2["uRect" + i], rs[i].left - heroRect.left, rs[i].top - heroRect.top, rs[i].width, rs[i].height);
        gl.uniform1f(u2["uAspect" + i], photoAspects[i]);
      }
      gl.bindVertexArray(quadVao2);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
      gl.bindVertexArray(null);
    };

    const tick = (now) => {
      rafId = 0;
      renderFrame(now);
      if (ripples.length > 0 || sweepActive) rafId = requestAnimationFrame(tick);
    };
    const scheduleFrame = () => { if (!rafId && webglReady && !contextLost) rafId = requestAnimationFrame(tick); };
    const dropRipple = (cx, cy, now) => {
      if (!webglReady || contextLost || reducedMotion) return;
      if (ripples.length >= MAX_RIPPLES) ripples.shift();
      ripples.push({ cx, cy, birth: now, startAngle: nextAngle });
      nextAngle += 2.4;
      scheduleFrame();
    };

    const initWebGL = () => {
      if (reducedMotion) return false;
      try {
        gl = canvas.getContext("webgl2", { antialias: false, alpha: false, depth: false, stencil: false,
          premultipliedAlpha: false, preserveDrawingBuffer: false });
      } catch (e) { gl = null; }
      if (!gl) return false;
      gl.getExtension("EXT_color_buffer_float");
      gl.getExtension("EXT_color_buffer_half_float");
      pass1Prog = linkProgram(PASS1_VS, PASS1_FS);
      pass2Prog = linkProgram(PASS2_VS, PASS2_FS);
      if (!pass1Prog || !pass2Prog) return false;
      u1Res = gl.getUniformLocation(pass1Prog, "uRes");
      u2 = {};
      ["uRes", "uField", "uTex0", "uTex1", "uTex2", "uRect0", "uRect1", "uRect2", "uAspect0", "uAspect1", "uAspect2", "uScale"]
        .forEach((n) => (u2[n] = gl.getUniformLocation(pass2Prog, n)));
      const quadVerts = new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]);
      quadVao1 = gl.createVertexArray();
      gl.bindVertexArray(quadVao1);
      quadBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
      gl.bufferData(gl.ARRAY_BUFFER, quadVerts, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      instBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, instBuf);
      gl.bufferData(gl.ARRAY_BUFFER, instData.byteLength, gl.DYNAMIC_DRAW);
      const stride = 20;
      [[1, 2, 0], [2, 1, 8], [3, 1, 12], [4, 1, 16]].forEach(([loc, size, off]) => {
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, size, gl.FLOAT, false, stride, off);
        gl.vertexAttribDivisor(loc, 1);
      });
      quadVao2 = gl.createVertexArray();
      gl.bindVertexArray(quadVao2);
      gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.bindVertexArray(null);
      resizeCanvas();
      if (!fieldFbo) return false;
      for (let i = 0; i < 3; i++) {
        try { uploadTexture(photoEls[i], i); } catch (e) { return false; }
      }
      webglReady = true; contextLost = false;
      hero.classList.add("hero-webgl-ready");
      renderFrame(performance.now());
      return true;
    };

    const startEntrance = (allowSweep) => {
      if (entranceStarted) return;
      entranceStarted = true;
      applyLayout();
      if (reducedMotion) return;
      const easing = "cubic-bezier(0.2, 0.7, 0.2, 1)", duration = 900;
      wmLetters.forEach((el, i) => {
        const delay = 100 + i * 45;
        el.style.transition = `opacity ${duration}ms ${easing} ${delay}ms, transform ${duration}ms ${easing} ${delay}ms`;
        el.style.opacity = "1";
        el.style.transform = "translate3d(0, 0, 0)";
        el.addEventListener("transitionend", () => { el.style.transition = ""; el.style.willChange = "auto"; }, { once: true });
      });
      Array.from(hero.querySelectorAll(".hero-enter-item")).forEach((el, i) => {
        const delay = 200 + i * 22;
        el.style.transition = `opacity ${duration}ms ${easing} ${delay}ms, transform ${duration}ms ${easing} ${delay}ms`;
        el.style.opacity = "1";
        el.style.transform = "translate3d(0, 0, 0)";
        if (el === linkRows[activeRowIndex]) {
          const ez = "450ms cubic-bezier(0.22, 1, 0.36, 1)";
          linkBar.style.transition = `opacity ${duration}ms ${easing} ${delay}ms, transform ${ez}, width ${ez}, height ${ez}`;
          linkBar.style.opacity = "1";
        }
        el.addEventListener("transitionend", () => {
          el.style.transition = el.classList.contains("hero-dim-target") ? "opacity 250ms ease" : "";
        }, { once: true });
      });
      if (allowSweep && webglReady && !contextLost) {
        window.setTimeout(() => {
          if (!webglReady || contextLost) return;
          sweepStartTime = performance.now(); sweepActive = true; lastSweepDrop = -Infinity;
          scheduleFrame();
        }, 900);
      }
    };

    const waitForImage = (img) => {
      if (img.complete && img.naturalWidth > 0) return img.decode ? img.decode().catch(() => {}) : Promise.resolve();
      return new Promise((resolve) => {
        img.addEventListener("load", () => (img.decode ? img.decode().catch(() => {}).finally(resolve) : resolve()), { once: true });
        img.addEventListener("error", () => resolve(), { once: true });
      });
    };

    const local = (clientX, clientY) => {
      const r = hero.getBoundingClientRect();
      return { x: clientX - r.left, y: clientY - r.top, inside: clientY >= r.top && clientY <= r.bottom };
    };
    window.addEventListener("pointermove", (e) => {
      if (e.pointerType === "touch" || reducedMotion || !webglReady || contextLost) return;
      const now = performance.now();
      const { x, y, inside } = local(e.clientX, e.clientY);
      if (!inside) return;
      if (lastPointer && Math.hypot(x - lastPointer.x, y - lastPointer.y) <= DROP_MIN_DIST) return;
      if (now - lastDropTime < DROP_MIN_INTERVAL) return;
      lastPointer = { x, y }; lastDropTime = now;
      dropRipple(x, y, now);
    });
    window.addEventListener("touchstart", (e) => {
      if (reducedMotion || !webglReady || contextLost) return;
      const now = performance.now();
      for (const t of e.changedTouches) {
        const { x, y } = local(t.clientX, t.clientY);
        activeTouches.set(t.identifier, { x, y });
        if (now - lastDropTime >= DROP_MIN_INTERVAL) { lastDropTime = now; dropRipple(x, y, now); }
      }
    }, { passive: true });
    window.addEventListener("touchmove", (e) => {
      if (reducedMotion || !webglReady || contextLost) return;
      const now = performance.now();
      for (const t of e.changedTouches) {
        const { x, y } = local(t.clientX, t.clientY);
        const prev = activeTouches.get(t.identifier);
        if (prev && Math.hypot(x - prev.x, y - prev.y) <= DROP_MIN_DIST) continue;
        if (now - lastDropTime < DROP_MIN_INTERVAL) continue;
        activeTouches.set(t.identifier, { x, y }); lastDropTime = now;
        dropRipple(x, y, now);
      }
    }, { passive: true });
    const onTouchEnd = (e) => { for (const t of e.changedTouches) activeTouches.delete(t.identifier); };
    window.addEventListener("touchend", onTouchEnd, { passive: true });
    window.addEventListener("touchcancel", onTouchEnd, { passive: true });
    window.addEventListener("resize", () => {
      if (resizeRaf) return;
      resizeRaf = requestAnimationFrame(() => {
        resizeRaf = 0;
        applyLayout(); resizeCanvas();
        if (webglReady && !contextLost) renderFrame(performance.now());
      });
    });
    canvas.addEventListener("webglcontextlost", (e) => {
      e.preventDefault(); contextLost = true; webglReady = false;
      if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
      hero.classList.remove("hero-webgl-ready");
    });
    canvas.addEventListener("webglcontextrestored", () => { if (photosDecoded && !reducedMotion) initWebGL(); });

    applyLayout();
    safetyTimerId = window.setTimeout(() => startEntrance(false), 4000);
    const fontsReady = document.fonts ? document.fonts.ready : Promise.resolve();
    const photosReady = Promise.all(photoEls.map(waitForImage));
    fontsReady.then(() => { applyLayout(); updateGuides(); });
    Promise.all([fontsReady, photosReady]).then(() => {
      window.clearTimeout(safetyTimerId);
      photosDecoded = photoEls.every((img) => img.complete && img.naturalWidth > 0);
      applyLayout();
      if (photosDecoded && !reducedMotion) initWebGL();
      startEntrance(photosDecoded);
    });
  }

  document.querySelectorAll(".hero").forEach(initHero);
})();
