/* ==========================================================================
   PARSELL — 60 FPS Sürekli Kamera Hareketli Canvas Hikâye Motoru
   - Arka plan (#scene-fixed) EKRANA SABİTTİR; yalnızca yazı kartları kayar.
   - 8 geniş açılı, kesintisiz sahne karesi + özel kamera koreografisi:
     0. Uydu yandan görünüm (0.000–0.075)
     1. Uydu eğilip içinden hızla geçerek Dünya'ya dalış (0.075–0.175, %45 geçiş)
     2. Dikey Dünya -> Anadolu havzasına kesintisiz ileri zoom-dalış (0.175–0.320)
     3. AYNI geniş çorak parsel: kuru -> fırtına + şiddetli yağmur -> güneş açışı (0.320–0.480)
     4. AYNI geniş yeşil tarla: filizlenme -> gür yeşillenme -> altınlaşma (0.480–0.640, %45 geçiş)
     5. Geniş altın olgun buğday tarlası -> sinematik yükseliş (0.640–0.770)
     6. Biçerdöver -> sağdan sola aktif takip pan'ı + altın saman (0.770–0.890)
     7. Dev altın buğday dağı -> alttan yukarı anıtsal vinç yükselişi (0.890–1.000)
   - Yukarı kaydırınca tüm kamera hareketleri ve sahneler birebir geri sarar.
   ========================================================================== */
(function () {
  "use strict";

  const SCENES = [
    { src: "assets/story/01_satellite.jpg",        start: 0.000, end: 0.075, blendZone: 0.38 },
    { src: "assets/story/01b_satellite_tilt.jpg",  start: 0.075, end: 0.175, blendZone: 0.45 },
    { src: "assets/story/02_earth_top.jpg",        start: 0.175, end: 0.320, blendZone: 0.32 },
    { src: "assets/story/03_barren.jpg",           start: 0.320, end: 0.480, blendZone: 0.30 },
    { src: "assets/story/05_sprout_field.jpg",     start: 0.480, end: 0.640, blendZone: 0.45 },
    { src: "assets/story/07_wheat_field.jpg",      start: 0.640, end: 0.770, blendZone: 0.30 },
    { src: "assets/story/08_harvester.jpg",        start: 0.770, end: 0.890, blendZone: 0.28 },
    { src: "assets/story/09_mountain.jpg",         start: 0.890, end: 1.000, blendZone: 0.00 },
  ];

  const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
  const lerp = (a, b, t) => a + (b - a) * t;
  const smooth = (t) => {
    t = clamp01(t);
    return t * t * (3 - 2 * t);
  };
  const easeInOut = (t) => {
    t = clamp01(t);
    return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  };
  const range = (p, a, b) => clamp01((p - a) / (b - a));

  let images = [];
  let loaded = [];
  let poster = null;
  let posterHidden = false;
  let dots = [];
  let acts = [];
  let canvas = null;
  let ctx = null;
  let width = 0;
  let height = 0;
  let dpr = 1;
  let active = true;
  let rafId = null;
  let targetP = 0;
  let currentP = 0;
  let clock = 0;
  let lastTime = 0;

  // Sabit seed'li parçacıklar (her yüklemede deterministik ve akıcı)
  function rng(seed) {
    return function () {
      seed = (seed * 1664525 + 1013904223) % 4294967296;
      return seed / 4294967296;
    };
  }
  const r = rng(20261220);
  const stars = Array.from({ length: 160 }, () => ({
    x: r(), y: r(), s: 0.5 + r() * 1.6, ph: r() * 6.28, sp: 0.6 + r() * 1.9,
  }));
  const clouds = Array.from({ length: 10 }, () => ({
    x: r(), y: r(), rad: 0.14 + r() * 0.22, a: 0.06 + r() * 0.09, sp: 0.015 + r() * 0.02,
  }));
  const drops = Array.from({ length: 240 }, () => ({
    x: r(), y: r(), len: 22 + r() * 44, sp: 1.2 + r() * 1.2, a: 0.22 + r() * 0.45,
  }));
  const splashes = Array.from({ length: 48 }, () => ({
    x: r(), y: 0.58 + r() * 0.39, ph: r() * 6.28, sp: 2.2 + r() * 2.5, rad: 4 + r() * 10,
  }));
  const chaff = Array.from({ length: 48 }, () => ({
    x: r(), y: r(), len: 5 + r() * 11, sp: 0.22 + r() * 0.55, ph: r() * 6.28,
  }));
  const motes = Array.from({ length: 65 }, () => ({
    x: r(), y: r(), rad: 0.9 + r() * 2.3, ph: r() * 6.28, sp: 0.06 + r() * 0.16, a: 0.18 + r() * 0.35,
  }));

  function resize() {
    if (!canvas || !ctx) return;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    canvas.style.width = width + "px";
    canvas.style.height = height + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function readProgress() {
    if (!active) return;
    const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    targetP = clamp01(window.scrollY / max);
  }

  function getLoadedImage(idx) {
    if (loaded[idx] && images[idx].naturalWidth > 0) return images[idx];
    for (let d = 1; d < SCENES.length; d++) {
      if (idx - d >= 0 && loaded[idx - d] && images[idx - d].naturalWidth > 0) return images[idx - d];
      if (idx + d < SCENES.length && loaded[idx + d] && images[idx + d].naturalWidth > 0) return images[idx + d];
    }
    return null;
  }

  // Her sahneye özel kamera koreografisi ve canlı renk tonlaması
  function sceneCamera(idx, t) {
    const e = easeInOut(t);
    switch (idx) {
      case 0: // Uydu yandan görünüm -> eğilme başlangıcı
        return {
          scale: lerp(1.02, 1.14, e),
          panX: lerp(-0.01, 0.01, e),
          panY: lerp(0.0, 0.015, e),
          rotDeg: lerp(0, 4, e),
          filter: "none",
        };
      case 1: { // Eğilmiş uydu içinden hızla geçerek Dünya'ya dalış (fly-through)
        const accel = Math.pow(t, 1.55);
        return {
          scale: lerp(1.06, 2.85, accel),
          panX: lerp(-0.01, 0.02, e),
          panY: lerp(0.01, 0.08, e),
          rotDeg: lerp(4, 10, e),
          filter: "none",
        };
      }
      case 2: // Dikey Dünya -> kesintisiz ileri zoom-dalışla parsele iniş
        return {
          scale: lerp(1.08, 2.45, Math.pow(t, 1.15)),
          panX: lerp(0.0, -0.02, e),
          panY: lerp(0.0, 0.02, e),
          rotDeg: lerp(-2, 1, e),
          filter: "none",
        };
      case 3: { // AYNI geniş çorak parsel: kuru -> fırtına/yağmur -> güneş
        // t 0.00–0.31: kuru, 0.31–0.69: yağmur & fırtına, 0.69–1.00: güneş açışı
        const rainPhase = smooth(range(t, 0.25, 0.42)) * (1 - smooth(range(t, 0.64, 0.80)));
        const sunPhase = smooth(range(t, 0.66, 0.90));
        const br = 1.0 - 0.28 * rainPhase + 0.08 * sunPhase;
        const ct = 1.0 + 0.14 * rainPhase + 0.06 * sunPhase;
        const sat = 1.0 - 0.25 * rainPhase + 0.12 * sunPhase;
        return {
          scale: lerp(1.03, 1.14, e),
          panX: 0,
          panY: lerp(0.02, -0.015, e),
          rotDeg: 0,
          filter: `brightness(${br.toFixed(3)}) contrast(${ct.toFixed(3)}) saturate(${sat.toFixed(3)})`,
        };
      }
      case 4: { // AYNI geniş yeşil tarla: yeşerme ve canlılaşma -> sararmış tarlaya geçiş
        const sat = lerp(0.92, 1.28, e);
        const br = lerp(0.98, 1.05, e);
        return {
          scale: lerp(1.02, 1.14, e),
          panX: 0,
          panY: lerp(0.02, -0.015, e),
          rotDeg: 0,
          filter: `saturate(${sat.toFixed(3)}) brightness(${br.toFixed(3)})`,
        };
      }
      case 5: // Geniş altın sarısı olgun buğday tarlası -> sinematik yükseliş
        return {
          scale: lerp(1.04, 1.17, e),
          panX: lerp(-0.012, 0.012, e),
          panY: lerp(0.035, -0.028, e),
          rotDeg: 0,
          filter: "none",
        };
      case 6: // Biçerdöver -> sağdan sola aktif takip pan'ı
        return {
          scale: lerp(1.12, 1.25, e),
          panX: lerp(0.065, -0.065, t),
          panY: lerp(0.015, -0.01, e),
          rotDeg: 0,
          filter: "none",
        };
      case 7: // Dev altın buğday dağı -> alttan yukarı anıtsal vinç yükselişi
      default:
        return {
          scale: lerp(1.38, 1.04, e),
          panX: 0,
          panY: lerp(0.08, -0.025, e),
          rotDeg: 0,
          filter: "none",
        };
    }
  }

  function drawCover(img, cam, alpha) {
    if (!img || alpha <= 0.004) return;
    const iw = img.naturalWidth || 16;
    const ih = img.naturalHeight || 9;
    const baseScale = Math.max(width / iw, height / ih);
    const drawW = iw * baseScale * cam.scale;
    const drawH = ih * baseScale * cam.scale;

    ctx.save();
    ctx.globalAlpha = clamp01(alpha);
    ctx.filter = cam.filter && cam.filter !== "none" ? cam.filter : "none";
    ctx.translate(width * 0.5 + cam.panX * width, height * 0.5 + cam.panY * height);
    if (cam.rotDeg) ctx.rotate((cam.rotDeg * Math.PI) / 180);
    ctx.drawImage(img, -drawW * 0.5, -drawH * 0.5, drawW, drawH);
    ctx.filter = "none";
    ctx.restore();
  }

  function renderScenes(p) {
    let idx = SCENES.length - 1;
    for (let i = 0; i < SCENES.length; i++) {
      if (p <= SCENES[i].end) {
        idx = i;
        break;
      }
    }
    const sc = SCENES[idx];
    const span = Math.max(0.0001, sc.end - sc.start);
    const local = clamp01((p - sc.start) / span);

    const hasNext = idx < SCENES.length - 1 && sc.blendZone > 0;
    const blendT = hasNext ? smooth(range(local, 1 - sc.blendZone, 1.0)) : 0;

    // 1) Ana sahne
    const imgA = getLoadedImage(idx);
    const camA = sceneCamera(idx, local);
    if (imgA) {
      drawCover(imgA, camA, 1.0);
      if (!posterHidden && poster) {
        poster.style.display = "none";
        posterHidden = true;
      }
    }

    // 2) Geçiş yapılan sonraki sahne (aynı ileri zoom ivmesiyle)
    if (hasNext && blendT > 0.004) {
      const imgB = getLoadedImage(idx + 1);
      const nextProgress = idx === 1 ? blendT * 0.22 : blendT * 0.16;
      const camB = sceneCamera(idx + 1, nextProgress);
      if (imgB) drawCover(imgB, camB, blendT);
    }

    document.documentElement.style.setProperty("--story-p", p.toFixed(4));
  }

  function drawAtmosphere(p) {
    // 1. Uzayda yıldız parıltıları (0.00–0.18)
    const starA = 1 - smooth(range(p, 0.11, 0.185));
    if (starA > 0.01) {
      stars.forEach((s) => {
        const tw = 0.45 + 0.55 * Math.sin(clock * s.sp + s.ph);
        ctx.fillStyle = `rgba(255,248,232,${(0.65 * tw * starA).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(s.x * width, s.y * height * 0.85, s.s * 0.78, 0, 6.2832);
        ctx.fill();
      });
    }

    // 2. Uydu içinden geçip dikey Dünya'ya dalarken hızla geçen bulut katmanı (0.14–0.32)
    const cloudA = smooth(range(p, 0.14, 0.20)) * (1 - smooth(range(p, 0.28, 0.33)));
    if (cloudA > 0.01) {
      const diveT = range(p, 0.14, 0.32);
      clouds.forEach((c) => {
        const cx = (c.x + Math.sin(clock * c.sp + c.y * 5) * 0.04) * width;
        const cy = ((c.y + clock * c.sp * 0.12) % 1) * height;
        const rad = c.rad * Math.max(width, height) * (0.75 + diveT * 0.95);
        const g = ctx.createRadialGradient(cx, cy, rad * 0.05, cx, cy, rad);
        g.addColorStop(0, `rgba(255,255,255,${(c.a * cloudA).toFixed(3)})`);
        g.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(cx, cy, rad, 0, 6.2832);
        ctx.fill();
      });
    }

    // 3. AYNI çorak parselde fırtına bulutu kararması (0.36–0.44)
    const storm = smooth(range(p, 0.355, 0.39)) * (1 - smooth(range(p, 0.425, 0.455)));
    if (storm > 0.01) {
      const sg = ctx.createLinearGradient(0, 0, 0, height);
      sg.addColorStop(0, `rgba(14,24,36,${(0.46 * storm).toFixed(3)})`);
      sg.addColorStop(0.55, `rgba(18,28,38,${(0.28 * storm).toFixed(3)})`);
      sg.addColorStop(1, `rgba(12,18,22,${(0.32 * storm).toFixed(3)})`);
      ctx.fillStyle = sg;
      ctx.fillRect(0, 0, width, height);
    }

    // 4. AYNI çorak parselde ani şiddetli gümüş yağmur ve zemin sıçramaları (0.365–0.445)
    const rain = smooth(range(p, 0.365, 0.39)) * (1 - smooth(range(p, 0.425, 0.45)));
    if (rain > 0.01) {
      ctx.lineCap = "round";
      ctx.lineWidth = 1.5;
      drops.forEach((d) => {
        const y = ((d.y + clock * d.sp * 1.3) % 1.08) * height;
        const x = ((d.x - clock * 0.085 + 6) % 1) * width + (y / height) * -36;
        ctx.strokeStyle = `rgba(218,236,254,${(d.a * rain).toFixed(3)})`;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x - 8, y + d.len);
        ctx.stroke();
      });
      ctx.lineWidth = 1.15;
      splashes.forEach((sp) => {
        const phase = (clock * sp.sp + sp.ph) % 1;
        const sx = sp.x * width;
        const sy = sp.y * height;
        const rad = sp.rad * phase;
        ctx.strokeStyle = `rgba(225,242,255,${((1 - phase) * 0.42 * rain).toFixed(3)})`;
        ctx.beginPath();
        ctx.ellipse(sx, sy, rad * 1.65, rad * 0.46, 0, 0, 6.2832);
        ctx.stroke();
      });
    }

    // 5. Yağmur sonrası sıcak altın güneş örtüsü (0.43–0.51)
    const warmWash = smooth(range(p, 0.428, 0.46)) * (1 - smooth(range(p, 0.49, 0.54)));
    if (warmWash > 0.01) {
      const wg = ctx.createRadialGradient(width * 0.8, height * 0.12, 20, width * 0.72, height * 0.25, Math.max(width, height) * 0.9);
      wg.addColorStop(0, `rgba(255,222,135,${(0.28 * warmWash).toFixed(3)})`);
      wg.addColorStop(0.6, `rgba(255,210,120,${(0.10 * warmWash).toFixed(3)})`);
      wg.addColorStop(1, "rgba(255,210,120,0)");
      ctx.fillStyle = wg;
      ctx.fillRect(0, 0, width, height);
    }

    // 6. Güneş ışınları: yağmur sonrası (0.43–0.70) ve dev buğday dağı (0.89–1.00)
    const sunField = smooth(range(p, 0.425, 0.47)) * (1 - smooth(range(p, 0.68, 0.76)));
    const sunPeak = smooth(range(p, 0.885, 0.945));
    const sun = Math.max(sunField, sunPeak * 0.95);
    if (sun > 0.01) {
      const sx = width * (sunPeak > sunField ? 0.5 : 0.88);
      const sy = -height * 0.1;
      ctx.save();
      ctx.translate(sx, sy);
      const pulse = 0.88 + 0.12 * Math.sin(clock * 0.65);
      for (let i = 0; i < 10; i++) {
        const spread = sunPeak > sunField ? 0.25 + i * 0.056 : 0.54 + i * 0.055;
        const ang = Math.PI * spread + Math.sin(clock * 0.25 + i) * 0.018;
        ctx.save();
        ctx.rotate(ang - Math.PI / 2);
        const g = ctx.createLinearGradient(0, 0, 0, height * 1.45);
        g.addColorStop(0, `rgba(255,232,158,${(0.22 * sun * pulse).toFixed(3)})`);
        g.addColorStop(1, "rgba(255,232,158,0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.moveTo(-8, 0);
        ctx.lineTo(-56 - i * 4, height * 1.45);
        ctx.lineTo(56 + i * 4, height * 1.45);
        ctx.lineTo(8, 0);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }
      ctx.restore();
    }

    // 7. Biçerdöver hasadında uçuşan arkadan aydınlatılmış altın saman (0.76–0.90)
    const hv = smooth(range(p, 0.76, 0.80)) * (1 - smooth(range(p, 0.87, 0.91)));
    if (hv > 0.01) {
      ctx.lineCap = "round";
      ctx.lineWidth = 1.75;
      chaff.forEach((c) => {
        const x = ((c.x - clock * c.sp * 0.12 + 10) % 1) * width;
        const y = (0.35 + ((c.y + Math.sin(clock * c.sp + c.ph) * 0.06 + 1) % 0.6)) * height;
        ctx.strokeStyle = `rgba(255,224,142,${(0.58 * hv).toFixed(3)})`;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + c.len * Math.cos(clock * c.sp + c.ph), y + c.len * Math.sin(clock * c.sp + c.ph));
        ctx.stroke();
      });
    }

    // 8. Altın ışık tozları (tarla, hasat ve dev buğday dağı)
    const dustA = smooth(range(p, 0.45, 0.58)) * 0.55 + smooth(range(p, 0.85, 0.95)) * 0.45;
    if (dustA > 0.02) {
      motes.forEach((m) => {
        const x = ((m.x + Math.sin(clock * m.sp * 2.5 + m.ph) * 0.025 + 1) % 1) * width;
        const y = ((m.y - clock * m.sp * 0.06 + 12) % 1) * height;
        const tw = 0.45 + 0.55 * Math.sin(clock * 1.4 + m.ph);
        ctx.fillStyle = `rgba(255,228,150,${(m.a * tw * dustA).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(x, y, m.rad, 0, 6.2832);
        ctx.fill();
      });
    }
  }

  function updateDots() {
    if (!acts.length || !dots.length) return;
    const mid = window.scrollY + window.innerHeight * 0.5;
    let best = 0;
    acts.forEach((a, i) => {
      if (a.offsetTop <= mid) best = i;
    });
    dots.forEach((d, i) => d.classList.toggle("active", i === best));
  }

  function updateActZoom() {
    if (!acts.length) return;
    const vh = window.innerHeight || 1;
    const lastIdx = acts.length - 1;
    acts.forEach((act, i) => {
      const card = act.querySelector(".reveal-card");
      if (!card) return;
      const rect = act.getBoundingClientRect();
      const centerOffset = (rect.top + rect.height * 0.5 - vh * 0.5) / vh;

      let scale = 1;
      let opacity = 1;
      let blur = 0;

      if (i === 0) {
        // Yalnızca Giriş (Hero): ortadan yukarı kaydırınca Wellspin gibi büyüyerek açılır
        if (centerOffset < 0) {
          const t = clamp01(-centerOffset / 0.55);
          const e = t * t;
          scale = 1 + 1.65 * e;
          opacity = 1 - smooth(range(t, 0.12, 0.92));
          blur = 8 * smooth(range(t, 0.25, 0.95));
        }
      } else if (i === lastIdx) {
        // Final CTA: sade ve okunaklı giriş (zoom-out yok)
        if (centerOffset > 0.18) {
          const t = clamp01((centerOffset - 0.18) / 0.50);
          const s = smooth(t);
          opacity = 1 - s;
          blur = 5 * s;
        }
      } else {
        // Ara bölümler: sade, net fade + hafif blur-to-sharp (zoom-out yok)
        if (centerOffset > 0.22) {
          const t = clamp01((centerOffset - 0.22) / 0.48);
          const s = smooth(t);
          opacity = 1 - s;
          blur = 5 * s;
        } else if (centerOffset < -0.26) {
          const t = clamp01((-centerOffset - 0.26) / 0.48);
          const s = smooth(t);
          opacity = 1 - s;
          blur = 5 * s;
        }
      }

      card.style.transform = i === 0 ? `scale(${scale.toFixed(4)})` : "none";
      card.style.opacity = opacity.toFixed(3);
      card.style.filter = blur > 0.15 ? `blur(${blur.toFixed(1)}px)` : "none";
      card.style.pointerEvents = opacity < 0.25 ? "none" : "auto";
    });
  }

  function loop() {
    if (!active) {
      rafId = null;
      return;
    }
    const now = performance.now();
    const dt = lastTime ? Math.min(0.05, (now - lastTime) / 1000) : 0.016;
    lastTime = now;
    clock += dt;

    currentP += (targetP - currentP) * Math.min(1, dt * 7.5);
    const p = clamp01(currentP);

    ctx.clearRect(0, 0, width, height);
    renderScenes(p);
    drawAtmosphere(p);
    updateActZoom();
    updateDots();

    rafId = requestAnimationFrame(loop);
  }

  function start() {
    if (!active || rafId !== null) return;
    lastTime = performance.now();
    rafId = requestAnimationFrame(loop);
  }

  function setActive(on) {
    active = !!on;
    document.body.classList.toggle("on-home", active);
    if (active) {
      resize();
      readProgress();
      currentP = targetP;
      updateActZoom();
      start();
    } else if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  function preloadImages() {
    images = SCENES.map(() => new Image());
    loaded = SCENES.map(() => false);
    images.forEach((img, idx) => {
      img.decoding = "async";
      img.onload = () => {
        loaded[idx] = true;
      };
      img.src = SCENES[idx].src;
    });
  }

  function init() {
    canvas = document.getElementById("scene-canvas");
    poster = document.getElementById("scene-poster");
    dots = Array.from(document.querySelectorAll(".scrolly-dot"));
    acts = Array.from(document.querySelectorAll(".scrolly-act"));
    if (!canvas) return;
    ctx = canvas.getContext("2d");

    dots.forEach((dot, i) => {
      dot.addEventListener("click", () => {
        if (acts[i]) window.scrollTo({ top: acts[i].offsetTop, behavior: "smooth" });
      });
    });

    preloadImages();
    resize();
    window.addEventListener("resize", () => {
      if (active) {
        resize();
        updateActZoom();
      }
    });
    window.addEventListener("scroll", readProgress, { passive: true });
    readProgress();
    currentP = targetP;
    updateActZoom();
    start();
  }

  window.Scrolly = { setActive };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
