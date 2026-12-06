/* Lavish Furniture & Interior — interactions
   - Scroll-controlled hero video (currentTime tied to scroll progress via GSAP ScrollTrigger)
   - Text panels synchronised to the video timeline
   - Reveal-on-scroll, horizontal showroom gallery, lightbox, enquiry form
*/
(() => {
  'use strict';
  const SCRIPT_SRC = (document.currentScript && document.currentScript.src) || location.href;

  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
  const mqReduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const reduceMotion = mqReduce.matches;
  const isSmall = window.matchMedia('(max-width: 900px)').matches;
  const isPortraitPhone = window.matchMedia('(max-width: 900px) and (orientation: portrait)').matches;
  const hasGsap = typeof window.gsap !== 'undefined' && typeof window.ScrollTrigger !== 'undefined';

  if (hasGsap) {
    gsap.registerPlugin(ScrollTrigger);
    ScrollTrigger.config({ ignoreMobileResize: true });
  }

  /* =====================================================
     1. HERO — scroll-scrubbed video
     ===================================================== */
  const hero = $('.hero');
  const video = $('#hero-video');
  const panels = $$('.hero__panel', hero);
  const bar = $('.hero__bar', hero);
  const chapterNum = $('[data-chapter-num]', hero);
  const chapterLabel = $('[data-chapter-label]', hero);
  const timeEl = $('[data-time]', hero);
  const loaderPct = $('[data-loader-pct]', hero);

  // Text windows, in scroll progress (0–1). Video is 10 s, so 0.1 ≈ 1 s of footage.
  //  0.00–0.20  dusk entrance            → "Where Craftsmanship Meets Comfort"
  //  0.24–0.50  showroom revealed        → "Thoughtfully Designed. Beautifully Crafted."
  //  0.53–0.79  sofa / dining pieces     → "Furniture That Makes a House Feel Like Home."
  //  0.82–1.00  bedroom, closing         → "Explore the World of Lavish…" + CTA
  const WINDOWS = [
    { inA: -1, inB: 0, outA: 0.15, outB: 0.22 },
    { inA: 0.24, inB: 0.31, outA: 0.45, outB: 0.51 },
    { inA: 0.53, inB: 0.60, outA: 0.73, outB: 0.79 },
    { inA: 0.82, inB: 0.89, outA: 9, outB: 9 },
  ];
  const CHAPTERS = [
    [0.23, '01', 'The Entrance'],
    [0.52, '02', 'The Showroom'],
    [0.80, '03', 'The Collection'],
    [1.01, '04', 'Welcome'],
  ];

  const panelParts = panels.map((p) => ({
    el: p,
    kicker: $('.hero__kicker', p),
    lines: $$('.hero__line > span', p),
    extra: $$('.hero__sub, .hero__actions', p),
    visible: p.classList.contains('is-visible'),
  }));

  let duration = 10;
  let videoReady = false;
  let target = 0;      // scroll progress
  let current = 0;     // smoothed progress
  let intro = reduceMotion ? 1 : 0; // intro animation for first panel
  let lastChapter = -1;
  let lastTime = -1;

  function heroProgressManual() {
    const r = hero.getBoundingClientRect();
    const total = hero.offsetHeight - window.innerHeight;
    return total > 0 ? clamp(-r.top / total) : 0;
  }

  if (hasGsap) {
    ScrollTrigger.create({
      trigger: hero,
      start: 'top top',
      end: 'bottom bottom',
      onUpdate: (self) => { target = self.progress; },
      onRefresh: (self) => { target = self.progress; },
    });
  } else {
    window.addEventListener('scroll', () => { target = heroProgressManual(); }, { passive: true });
    target = heroProgressManual();
  }

  function renderPanels(p) {
    let maxAlpha = 0;
    panelParts.forEach((pp, i) => {
      const w = WINDOWS[i];
      const aIn = i === 0 ? intro : smooth(w.inA, w.inB, p);
      const aOut = smooth(w.outA, w.outB, p);
      const alpha = aIn * (1 - aOut);
      maxAlpha = Math.max(maxAlpha, alpha);
      const show = alpha > 0.002;
      if (show !== pp.visible) { pp.el.classList.toggle('is-visible', show); pp.visible = show; }
      if (!show) return;
      pp.el.style.opacity = alpha.toFixed(3);
      if (reduceMotion) return;
      pp.el.style.transform = `translate3d(0, ${(-aOut * 40).toFixed(1)}px, 0)`;
      if (pp.kicker) pp.kicker.style.transform = `translate3d(0, ${((1 - aIn) * 24).toFixed(1)}px, 0)`;
      pp.lines.forEach((ln, j) => {
        const y = (1 - aIn) * (105 + j * 30);
        ln.style.transform = `translate3d(0, ${y.toFixed(1)}%, 0)`;
      });
      pp.extra.forEach((ex) => {
        ex.style.opacity = smooth(0.4, 1, aIn).toFixed(3);
        ex.style.transform = `translate3d(0, ${((1 - aIn) * 30).toFixed(1)}px, 0)`;
      });
    });
    return maxAlpha;
  }

  function renderChrome(p, t) {
    bar.style.setProperty('--p', p.toFixed(4));
    const ci = CHAPTERS.findIndex((c) => p < c[0]);
    if (ci !== lastChapter) {
      lastChapter = ci;
      chapterNum.textContent = CHAPTERS[ci][1];
      chapterLabel.textContent = CHAPTERS[ci][2];
    }
    const sec = Math.round(t);
    if (sec !== lastTime) { lastTime = sec; timeEl.textContent = String(sec).padStart(2, '0'); }
    hero.classList.toggle('is-scrolled', p > 0.02);
  }

  let lastFrame = performance.now();
  let heroInView = true;
  function tick(now) {
    const dt = Math.min(64, now - lastFrame);
    lastFrame = now;
    if (heroInView || Math.abs(target - current) > 0.0005) {
      const k = reduceMotion ? 1 : 1 - Math.pow(1 - 0.12, dt / 16.67);
      current += (target - current) * k;
      if (Math.abs(target - current) < 0.0004) current = target;
      const t = current * duration;

      if (videoReady && !video.seeking) {
        const vt = Math.min(t, duration - 0.04);
        if (Math.abs(video.currentTime - vt) > 0.008) video.currentTime = vt;
      }

      const alpha = renderPanels(current);
      renderChrome(current, t);
      hero.style.setProperty('--hero-dim', (alpha * 0.1).toFixed(3));
    }
    requestAnimationFrame(tick);
  }

  if ('IntersectionObserver' in window) {
    new IntersectionObserver((e) => { heroInView = e[0].isIntersecting; }).observe(hero);
  }

  // Intro animation for the first headline
  if (!reduceMotion) {
    const start = performance.now() + 250;
    const dur = 1500;
    const run = (now) => {
      const x = clamp((now - start) / dur);
      intro = 1 - Math.pow(1 - x, 4);
      if (x < 1) requestAnimationFrame(run);
    };
    requestAnimationFrame(run);
  }

  // ---- Video loading -------------------------------------------------
  function onVideoReady() {
    if (videoReady) return;
    duration = video.duration && isFinite(video.duration) ? video.duration : 10;
    video.pause();
    video.currentTime = Math.min(current * duration, duration - 0.04);
    videoReady = true;
    hero.classList.add('is-video-ready');
  }

  function primeAndReady() {
    // iOS Safari only paints seeked frames after the element has been "activated" once.
    const p = video.play();
    if (p && p.then) p.then(() => { video.pause(); onVideoReady(); }).catch(onVideoReady);
    else onVideoReady();
  }

  function attach(src) {
    video.addEventListener('loadeddata', primeAndReady, { once: true });
    video.addEventListener('error', () => { $('.hero__loader', hero).style.display = 'none'; }, { once: true });
    video.src = src;
    video.load();
  }

  function loadVideo() {
    const src = isPortraitPhone ? video.dataset.srcMobile : video.dataset.srcDesktop;
    const conn = navigator.connection || {};
    const saveData = conn.saveData || /(^|-)2g/.test(conn.effectiveType || '');

    // Fetching the whole (small, all-keyframe) file into memory makes seeking instant and
    // avoids range-request stalls while scrubbing. Falls back to streaming when unavailable.
    if (saveData || !window.fetch || !window.ReadableStream || !window.URL || !URL.createObjectURL) {
      video.preload = 'auto';
      attach(src);
      return;
    }
    fetch(src).then((res) => {
      if (!res.ok || !res.body) throw new Error('fetch failed');
      const total = +res.headers.get('Content-Length') || 0;
      const reader = res.body.getReader();
      const chunks = [];
      let received = 0;
      const pump = () => reader.read().then(({ done, value }) => {
        if (done) return;
        chunks.push(value);
        received += value.length;
        if (total && loaderPct) loaderPct.textContent = Math.round((received / total) * 100) + '%';
        return pump();
      });
      return pump().then(() => {
        const blob = new Blob(chunks, { type: 'video/mp4' });
        video.preload = 'auto';
        attach(URL.createObjectURL(blob));
      });
    }).catch(() => { video.preload = 'auto'; attach(src); });
  }

  // Start loading after first paint so the poster + headline render immediately.
  if (document.readyState === 'complete') loadVideo();
  else window.addEventListener('load', loadVideo, { once: true });

  requestAnimationFrame(tick);

  /* =====================================================
     1b. SIGNATURE PIECES — 3D furniture drop (lazy-loaded)
     ===================================================== */
  const pieces = $('#signature');
  if (pieces) {
    const canvas = $('[data-pieces-canvas]', pieces);
    const tagsEl = $('[data-pieces-tags]', pieces);
    const items = $$('.pieces__list li', pieces);
    const setLanded = (i, on) => { if (items[i]) items[i].classList.toggle('is-landed', on); };
    let ctrl = null;
    let pProg = 0;
    let inView = false;

    const useStatic = () => { pieces.classList.add('no-webgl'); items.forEach((li) => li.classList.add('is-landed')); };
    const hasWebGL = (() => {
      try { const c = document.createElement('canvas'); return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl'))); }
      catch (e) { return false; }
    })();

    const update = (p) => { pProg = p; if (ctrl) ctrl.setProgress(p); };
    if (hasGsap) {
      ScrollTrigger.create({ trigger: pieces, start: 'top top', end: 'bottom bottom', onUpdate: (st) => update(st.progress), onRefresh: (st) => update(st.progress) });
    } else {
      const manual = () => {
        const r = pieces.getBoundingClientRect();
        const total = pieces.offsetHeight - window.innerHeight;
        update(total > 0 ? clamp(-r.top / total) : 0);
      };
      window.addEventListener('scroll', manual, { passive: true });
    }

    if (!hasWebGL || !('IntersectionObserver' in window)) {
      useStatic();
    } else {
      let loading = false;
      const load = () => {
        if (loading) return;
        loading = true;
        import(new URL('furniture3d.min.js', SCRIPT_SRC).href).then((m) => {
          ctrl = m.createFurnitureScene(canvas, {
            reducedMotion: reduceMotion,
            labelsEl: tagsEl,
            onLand: (i) => setLanded(i, true),
            onLeave: (i) => setLanded(i, false),
          });
          ctrl.setProgress(pProg);
          if (inView) ctrl.start();
        }).catch((err) => { console.warn('3D scene unavailable:', err); useStatic(); });
      };
      // Start downloading well before the section arrives...
      new IntersectionObserver((e) => { if (e[0].isIntersecting) load(); }, { rootMargin: '150% 0px' }).observe(pieces);
      // ...and only render while it is on screen.
      new IntersectionObserver((e) => {
        inView = e[0].isIntersecting;
        if (!ctrl) return;
        if (inView) ctrl.start(); else ctrl.stop();
      }).observe(pieces);
    }
  }

  /* =====================================================
     2. NAVIGATION
     ===================================================== */
  const nav = $('#nav');
  const toggle = $('.nav__toggle');
  const menu = $('#mobile-menu');
  const actionbar = $('.actionbar');

  function onScroll() {
    const heroEnd = hero.offsetTop + hero.offsetHeight - nav.offsetHeight - 2;
    const y = window.scrollY;
    nav.classList.toggle('is-solid', y > heroEnd || nav.classList.contains('is-open'));
    if (actionbar) actionbar.classList.toggle('is-visible', y > hero.offsetHeight * 0.3);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  function setMenu(open) {
    nav.classList.toggle('is-open', open);
    menu.classList.toggle('is-open', open);
    menu.setAttribute('aria-hidden', String(!open));
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    document.body.style.overflow = open ? 'hidden' : '';
    if (open) nav.classList.remove('is-solid');
    onScroll();
  }
  toggle.addEventListener('click', () => setMenu(!nav.classList.contains('is-open')));
  $$('a', menu).forEach((a) => a.addEventListener('click', () => setMenu(false)));
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && nav.classList.contains('is-open')) setMenu(false); });

  // Active section highlighting
  const navLinks = $$('.nav__links a');
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        navLinks.forEach((a) => a.classList.toggle('is-active', a.getAttribute('href') === '#' + en.target.id));
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    ['about', 'collections', 'showroom', 'reviews', 'visit'].forEach((id) => { const s = document.getElementById(id); if (s) io.observe(s); });
  }

  /* =====================================================
     3. REVEALS, PARALLAX, MARQUEE, GALLERY
     ===================================================== */
  const reveals = $$('[data-reveal]');
  if ('IntersectionObserver' in window && !reduceMotion) {
    const rio = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        en.target.classList.add('is-in');
        // Masked children are clipped to nothing, so IntersectionObserver can't see them: reveal with parent.
        $$('[data-reveal="mask"]', en.target).forEach((m) => m.classList.add('is-in'));
        rio.unobserve(en.target);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
    reveals.filter((el) => !(el.dataset.reveal === 'mask' && el.parentElement.closest('[data-reveal]')))
      .forEach((el) => rio.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add('is-in'));
  }

  const galleryPin = $('[data-gallery]');
  const galleryTrack = $('[data-gallery-track]');

  if (hasGsap) {
    const mm = gsap.matchMedia();
    mm.add('(prefers-reduced-motion: no-preference)', () => {
      const img = $('[data-parallax]');
      if (img) {
        gsap.fromTo(img, { yPercent: -14 }, {
          yPercent: 0, ease: 'none',
          scrollTrigger: { trigger: img.closest('.welcome__frame'), start: 'top bottom', end: 'bottom top', scrub: true },
        });
      }
      const mq = $('[data-marquee]');
      if (mq) {
        gsap.fromTo(mq, { xPercent: 0 }, {
          xPercent: -30, ease: 'none',
          scrollTrigger: { trigger: mq.parentElement, start: 'top bottom', end: 'bottom top', scrub: 0.5 },
        });
      }
    });

    mm.add('(min-width: 901px) and (prefers-reduced-motion: no-preference)', () => {
      const dist = () => Math.max(0, galleryTrack.scrollWidth - window.innerWidth);
      gsap.to(galleryTrack, {
        x: () => -dist(), ease: 'none',
        scrollTrigger: {
          trigger: galleryPin, start: 'center center', end: () => '+=' + dist(),
          pin: true, scrub: 0.6, invalidateOnRefresh: true, anticipatePin: 1,
        },
      });
      galleryPin.classList.remove('is-scrollable');
      return () => galleryPin.classList.add('is-scrollable');
    });
    mm.add('(min-width: 901px) and (prefers-reduced-motion: reduce)', () => { galleryPin.classList.add('is-scrollable'); });

    window.addEventListener('load', () => ScrollTrigger.refresh());
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => ScrollTrigger.refresh());
  } else {
    galleryPin.classList.add('is-scrollable');
  }

  /* =====================================================
     4. LIGHTBOX
     ===================================================== */
  const lightbox = $('#lightbox');
  const lbBody = $('[data-lightbox-body]', lightbox);
  function openLightbox(node, caption) {
    lbBody.innerHTML = '';
    lbBody.appendChild(node);
    if (caption) {
      const c = document.createElement('p');
      c.className = 'lightbox__cap';
      c.textContent = caption;
      lbBody.appendChild(c);
    }
    if (typeof lightbox.showModal === 'function') lightbox.showModal();
    else lightbox.setAttribute('open', '');
  }
  function closeLightbox() {
    const v = $('video', lbBody);
    if (v) v.pause();
    if (typeof lightbox.close === 'function') lightbox.close(); else lightbox.removeAttribute('open');
    lbBody.innerHTML = '';
  }
  $('[data-close]', lightbox).addEventListener('click', closeLightbox);
  lightbox.addEventListener('click', (e) => { if (e.target === lightbox) closeLightbox(); });
  lightbox.addEventListener('close', () => { lbBody.innerHTML = ''; });

  $$('.shot').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.dataset.video) {
        const v = document.createElement('video');
        v.src = btn.dataset.video;
        v.controls = true; v.playsInline = true; v.muted = true; v.preload = 'auto';
        v.setAttribute('aria-label', 'Showroom walkthrough video');
        openLightbox(v, 'Showroom walkthrough — visualisation');
        v.play().catch(() => {});
      } else {
        const img = btn.querySelector('img');
        const full = document.createElement('img');
        full.src = btn.dataset.full || img.currentSrc || img.src;
        full.alt = img.alt;
        const cap = btn.querySelector('.shot__cap');
        openLightbox(full, cap ? cap.textContent : '');
      }
    });
  });

  /* =====================================================
     5. ENQUIRY FORM
     ===================================================== */
  const form = $('#enquiry-form');
  const select = $('#f-req');
  const statusEl = $('[data-form-status]', form);
  const setupEl = $('[data-form-setup]', form);
  const endpoint = (form.dataset.endpoint || '').trim();
  const PHONE_DISPLAY = '063983 93843';

  if (!endpoint) setupEl.hidden = false;

  const syncSelect = () => select.classList.toggle('has-value', !!select.value);
  select.addEventListener('change', syncSelect);
  syncSelect();

  // Collection cards / footer links pre-select the requirement
  $$('[data-requirement]').forEach((a) => {
    a.addEventListener('click', () => {
      const val = a.dataset.requirement;
      const opt = Array.from(select.options).find((o) => o.text === val);
      if (opt) { select.value = opt.value || opt.text; syncSelect(); }
      setTimeout(() => $('#f-name').focus({ preventScroll: true }), 700);
    });
  });

  function setError(input, msg) {
    const field = input.closest('.field');
    const err = $('.field__error', field);
    field.classList.toggle('is-invalid', !!msg);
    input.setAttribute('aria-invalid', msg ? 'true' : 'false');
    if (err) { err.textContent = msg || ''; if (err.id) input.setAttribute('aria-describedby', err.id); }
  }

  function validate() {
    let ok = true;
    const name = $('#f-name'); const phone = $('#f-phone'); const email = $('#f-email');
    if (name.value.trim().length < 2) { setError(name, 'Please enter your name.'); ok = false; } else setError(name, '');
    const digits = phone.value.replace(/[\s\-().]/g, '');
    if (!/^(\+?91|0)?[6-9]\d{9}$/.test(digits)) { setError(phone, 'Please enter a valid 10-digit mobile number.'); ok = false; } else setError(phone, '');
    if (email.value.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email.value.trim())) { setError(email, 'Please enter a valid email address.'); ok = false; } else setError(email, '');
    if (!select.value) { setError(select, 'Please choose a furniture requirement.'); ok = false; } else setError(select, '');
    return ok;
  }

  function showStatus(html, isError) {
    statusEl.innerHTML = html;
    statusEl.classList.toggle('is-error', !!isError);
    statusEl.hidden = false;
  }

  $$('input, select, textarea', form).forEach((el) => {
    el.addEventListener('blur', () => { if (el.closest('.field.is-invalid')) validate(); });
  });

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    statusEl.hidden = true;
    if (!validate()) {
      const first = $('.field.is-invalid input, .field.is-invalid select', form);
      if (first) first.focus();
      return;
    }
    if (form.elements._gotcha && form.elements._gotcha.value) { form.reset(); syncSelect(); return; }

    if (!endpoint) {
      showStatus(`Online enquiries are not connected yet, so this message has <strong>not</strong> been sent. Please call us on <a href="tel:+916398393843">${PHONE_DISPLAY}</a>.`, true);
      return;
    }

    const btn = $('button[type="submit"]', form);
    btn.disabled = true;
    const original = btn.innerHTML;
    btn.textContent = 'Sending…';
    fetch(endpoint, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } })
      .then((res) => {
        if (!res.ok) throw new Error('Request failed');
        form.reset(); syncSelect();
        showStatus('Thank you — your enquiry has been sent. We will get back to you soon.', false);
      })
      .catch(() => {
        showStatus(`Sorry, your enquiry could not be sent. Please try again or call us on <a href="tel:+916398393843">${PHONE_DISPLAY}</a>.`, true);
      })
      .finally(() => { btn.disabled = false; btn.innerHTML = original; });
  });

  /* =====================================================
     6. MISC
     ===================================================== */
  $$('a[data-placeholder]').forEach((a) => {
    a.setAttribute('aria-disabled', 'true');
    a.title = 'Link coming soon';
    a.addEventListener('click', (e) => e.preventDefault());
  });
  const year = $('[data-year]');
  if (year) year.textContent = new Date().getFullYear();

  // Smooth anchor scrolling (native), honouring reduced motion
  if (!reduceMotion) document.documentElement.style.scrollBehavior = 'smooth';
})();
