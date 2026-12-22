/* Trustia Partners: shared behaviour for subpages.
   Header state, mobile menu, sticky CTA, reveals, in-page nav, contact form. */
/* Language: Japanese in markup, English in [data-en]; attributes via data-en-<attr>.
   Shares the choice with the top page through localStorage. */
const EN = () => document.documentElement.lang === 'en';
(function () {
  const KEY = 'trustia-lang', ATTRS = ['aria-label', 'alt', 'content', 'title', 'placeholder'];
  const ja = new WeakMap(), jaAttr = new WeakMap();
  const textNodes = [...document.querySelectorAll('[data-en]')];
  textNodes.forEach((n) => ja.set(n, n.innerHTML));
  const attrNodes = [...document.querySelectorAll(ATTRS.map((a) => `[data-en-${a}]`).join(','))];
  attrNodes.forEach((n) => { const s = {}; ATTRS.forEach((a) => { if (n.hasAttribute(`data-en-${a}`)) s[a] = n.getAttribute(a) || ''; }); jaAttr.set(n, s); });
  function apply(lang) {
    const en = lang === 'en';
    document.documentElement.lang = en ? 'en' : 'ja';
    textNodes.forEach((n) => { n.innerHTML = en ? n.dataset.en : ja.get(n); });
    attrNodes.forEach((n) => { const s = jaAttr.get(n); Object.keys(s).forEach((a) => n.setAttribute(a, en ? n.getAttribute(`data-en-${a}`) : s[a])); });
    document.querySelectorAll('[data-lang]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
    try { localStorage.setItem(KEY, lang); } catch (e) {}
  }
  let start = 'ja';
  try { start = localStorage.getItem(KEY) || 'ja'; } catch (e) {}
  const asked = new URLSearchParams(location.search).get('lang');
  if (asked === 'en' || asked === 'ja') start = asked;
  document.querySelectorAll('[data-lang]').forEach((b) => b.addEventListener('click', () => apply(b.dataset.lang)));
  apply(start);
})();

(function () {
  const header = document.querySelector('.site');
  const band = document.querySelector('.phero');
  const sticky = document.querySelector('.stickycta');

  const onScroll = () => {
    const h = band ? band.offsetHeight : 0, y = scrollY;
    header.classList.toggle('solid', y > h - 90);
    if (sticky) sticky.classList.toggle('on', y > Math.max(240, h * 0.6));
  };
  addEventListener('scroll', onScroll, { passive: true }); onScroll();

  /* mobile menu */
  const btn = document.querySelector('.menu-btn'), drawer = document.getElementById('drawer');
  if (btn && drawer) {
    const set = (open) => {
      btn.setAttribute('aria-expanded', String(open));
      btn.setAttribute('aria-label', EN() ? (open ? 'Close menu' : 'Open menu') : (open ? 'メニューを閉じる' : 'メニューを開く'));
      drawer.classList.toggle('on', open);
      header.classList.toggle('open', open);
      document.documentElement.style.overflow = open ? 'hidden' : '';
      drawer.inert = !open;
    };
    drawer.inert = true;
    btn.addEventListener('click', () => set(btn.getAttribute('aria-expanded') !== 'true'));
    drawer.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
    addEventListener('keydown', (e) => { if (e.key === 'Escape' && drawer.classList.contains('on')) { set(false); btn.focus(); } });
  }

  /* reveals */
  const io = new IntersectionObserver((es) => es.forEach((e) => {
    if (!e.isIntersecting) return;
    e.target.classList.add('on'); io.unobserve(e.target);
  }), { rootMargin: '0px 0px -8% 0px' });
  document.querySelectorAll('.rv').forEach((el) => io.observe(el));

  /* in-page nav: mark the section being read */
  const links = [...document.querySelectorAll('.pnav a, .faq-side a')];
  if (links.length) {
    const secs = links.map((a) => [a, document.getElementById(a.getAttribute('href').slice(1))]).filter(([, s]) => s);
    let last = null, queued = false;
    const spy = () => {
      queued = false;
      let cur = null;
      for (const [a, s] of secs) if (s.getBoundingClientRect().top < 180) cur = a;
      if (cur === last) return;
      last = cur;
      links.forEach((a) => a.classList.toggle('on', a === cur));
      const bar = cur && cur.closest('.pnav .in');
      if (bar) bar.scrollTo({ left: cur.offsetLeft - 20, behavior: 'smooth' });
    };
    addEventListener('scroll', () => { if (!queued) { queued = true; requestAnimationFrame(spy); } }, { passive: true });
    spy();
  }

  /* contact form: validates, then posts to data-endpoint when one is set.
     Without an endpoint (preview) it goes to the thank-you page in demo mode. */
  const form = document.querySelector('form.form');
  if (form) {
    const msg = (el, text) => {
      const box = el.closest('.field, .agree-wrap').querySelector('.err');
      if (box) box.textContent = text;
      if (el.setAttribute) el.setAttribute('aria-invalid', text ? 'true' : 'false');
    };
    const check = () => {
      let first = null;
      form.querySelectorAll('[required]').forEach((el) => {
        let bad = '';
        if (el.type === 'radio') {
          if (!form.querySelector(`[name="${el.name}"]:checked`)) bad = EN() ? 'Please choose one.' : '選択してください。';
        } else if (el.type === 'checkbox') {
          if (!el.checked) bad = EN() ? 'Please agree to how we handle personal information.' : '個人情報の取り扱いへの同意が必要です。';
        } else if (!el.value.trim()) bad = EN() ? 'Please fill this in.' : '入力してください。';
        else if (el.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(el.value)) bad = EN() ? 'Please check the email address.' : 'メールアドレスの形式をご確認ください。';
        else if (el.type === 'tel' && !/^[0-9+\-() ]{9,}$/.test(el.value)) bad = EN() ? 'Please check the phone number.' : '電話番号の形式をご確認ください。';
        msg(el, bad);
        if (bad && !first) first = el;
      });
      return first;
    };
    form.addEventListener('input', (e) => { if (e.target.getAttribute('aria-invalid') === 'true') check(); });
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const bad = check();
      if (bad) { bad.focus(); return; }
      const endpoint = form.dataset.endpoint, next = form.dataset.next;
      const submit = form.querySelector('[type=submit]');
      if (!endpoint) { location.href = next + '?demo=1'; return; }
      submit.disabled = true; const label = submit.innerHTML; submit.textContent = EN() ? 'Sending…' : '送信中…';
      try {
        const r = await fetch(endpoint, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } });
        if (!r.ok) throw new Error(r.status);
        location.href = next;
      } catch (err) {
        submit.disabled = false; submit.innerHTML = label;
        form.querySelector('.send-err').hidden = false;
      }
    });
  }

  /* demo note on the thank-you page */
  if (new URLSearchParams(location.search).get('demo')) {
    const d = document.querySelector('.demo-note'); if (d) d.hidden = false;
  }
})();
