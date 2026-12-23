// rapidseo.me 공통 스크립트. 이 파일이 없어도 내용은 모두 보인다.
(function () {
  var root = document.documentElement;
  window.__site = true;

  // 메일 주소: 수집기가 긁지 못하게 여기서 조립한다
  var mail = atob('a2ltaW4wMHNlb0BnbWFpbC5jb20=');
  document.querySelectorAll('[data-mail]').forEach(function (a) { a.href = 'mailto:' + mail; });
  document.querySelectorAll('[data-mail-text]').forEach(function (el) { el.textContent = mail; });

  // 테마: 시스템(기기 설정) · 라이트 · 다크. 고른 값만 기억한다
  var modes = ['system', 'light', 'dark'];
  var names = { system: '시스템', light: '라이트', dark: '다크' };
  var toggle = document.querySelector('[data-theme-toggle]');
  var picks = document.querySelectorAll('[data-set-theme]');
  function setMode(m) {
    if (m === 'system') delete root.dataset.theme; else root.dataset.theme = m;
    root.dataset.mode = m;
    try { if (m === 'system') localStorage.removeItem('theme'); else localStorage.setItem('theme', m); } catch (e) {}
    showMode();
  }
  function showMode() {
    var m = root.dataset.mode || 'system';
    if (toggle) { toggle.setAttribute('aria-label', '화면 테마: ' + names[m] + '. 누르면 바뀝니다'); toggle.title = '테마: ' + names[m]; }
    picks.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-set-theme') === m ? 'true' : 'false'); });
  }
  if (toggle) toggle.addEventListener('click', function () { setMode(modes[(modes.indexOf(root.dataset.mode || 'system') + 1) % 3]); });
  picks.forEach(function (b) { b.addEventListener('click', function () { setMode(b.getAttribute('data-set-theme')); }); });
  showMode();

  // 머리: 내려가면 밑줄이 생긴다
  var hd = document.querySelector('.hd');
  if (hd) {
    var stuck = function () { hd.classList.toggle('is-stuck', window.scrollY > 4); };
    stuck();
    window.addEventListener('scroll', stuck, { passive: true });
  }

  // 스크롤하면 차례로 나타난다
  var rv = document.querySelectorAll('[data-rv]');
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!('IntersectionObserver' in window) || still) {
    rv.forEach(function (el) { el.classList.add('is-in'); });
  } else {
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add('is-in');
        seen.unobserve(e.target);
      });
    }, { rootMargin: '0px 0px -6% 0px' });
    rv.forEach(function (el) { seen.observe(el); });
  }

  // 히어로의 프로젝트 창: 탭 위의 줄이 다 차면 다음으로 넘어간다
  document.querySelectorAll('[data-show]').forEach(function (box) {
    var slides = box.querySelectorAll('.slide');
    var tabs = box.querySelectorAll('.show-tabs button');
    function go(i) {
      slides.forEach(function (s, k) { s.classList.toggle('is-on', k === i); });
      tabs.forEach(function (t, k) {
        t.classList.toggle('is-on', k === i);
        t.setAttribute('aria-pressed', k === i ? 'true' : 'false');
      });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { go(i); });
      t.addEventListener('animationend', function () { go((i + 1) % tabs.length); });
    });
  });
})();
