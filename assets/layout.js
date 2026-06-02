/**
 * layout.js — 全記事ページ共通レイアウト
 *
 * 以下を動的に生成・注入する:
 *   1. 言語切替 + ダークモードボタン（右上、同一 .lang-toggle に統合）
 *   2. 戻るボタン（左上）
 *   3. 読書進捗バー（ページ上端）
 *   4. TOC サイドバー（デスクトップ sticky）
 *   5. TOC FAB + ボトムシートオーバーレイ（モバイル）
 *   6. 図ライトボックス
 *   7. 見出しアンカーリンク
 *   8. 前後論文ナビゲーション
 */
(function () {
  'use strict';

  var LANG_KEY = 'tansa-lang';
  var DARK_KEY = 'tansa-dark';

  /* ============================================================
     0. FOUC 防止（DOM 操作前に class を付与）
     ============================================================ */
  var savedDark; try { savedDark = localStorage.getItem(DARK_KEY); } catch (e) {}
  if (savedDark === '1') document.documentElement.classList.add('dark');

  var savedLang; try { savedLang = localStorage.getItem(LANG_KEY); } catch (e) {}
  var initialLang = savedLang || 'ja';
  document.documentElement.classList.add('lang-' + initialLang);

  /* ============================================================
     1. 言語切替
     ============================================================ */
  function setLang(lang) {
    var html = document.documentElement;
    html.classList.remove('lang-ja', 'lang-en');
    html.classList.add('lang-' + lang);
    // data-lang 属性を持つボタンのみ active を切り替える
    document.querySelectorAll('.lang-btn[data-lang]').forEach(function (btn) {
      btn.classList.toggle('active', btn.dataset.lang === lang);
    });
    try { localStorage.setItem(LANG_KEY, lang); } catch (e) {}
  }

  /* ============================================================
     2. UI 要素を挿入
     ============================================================ */

  // 戻るボタン（左上）
  var backBtn = document.createElement('a');
  backBtn.className = 'back-btn';
  backBtn.href = '../../index.html';
  backBtn.innerHTML = '\u2190 <span class="ja-only">\u4e00\u89a7</span><span class="en-only">Index</span>';
  document.body.insertBefore(backBtn, document.body.firstChild);

  // lang-toggle コンテナ（ダークモードボタン + 言語切替ボタン）
  // ※ innerHTML を一度で組み立ててから DOM に追加し、その後 querySelector で参照を取得する
  //   （appendChild → innerHTML += はイベントリスナーを破壊するため使わない）
  var langToggle = document.createElement('div');
  langToggle.className = 'lang-toggle';
  langToggle.innerHTML =
    '<button class="lang-btn dark-btn-inner" aria-label="\u30c0\u30fc\u30af\u30e2\u30fc\u30c9\u5207\u66ff" title="\u30c0\u30fc\u30af\u30e2\u30fc\u30c9\u5207\u66ff"></button>' +
    '<button class="lang-btn" data-lang="ja">\u65e5\u672c\u8a9e</button>' +
    '<button class="lang-btn" data-lang="en">English</button>';
  document.body.insertBefore(langToggle, document.body.firstChild);

  var darkBtn = langToggle.querySelector('.dark-btn-inner');

  function applyDark(isDark) {
    document.documentElement.classList.toggle('dark', isDark);
    darkBtn.textContent = isDark ? '\u2600\ufe0f' : '\uD83C\uDF19';
    try { localStorage.setItem(DARK_KEY, isDark ? '1' : '0'); } catch (e) {}
  }
  applyDark(document.documentElement.classList.contains('dark'));
  darkBtn.addEventListener('click', function () {
    applyDark(!document.documentElement.classList.contains('dark'));
  });

  // lang ボタンにイベントを登録
  document.querySelectorAll('.lang-btn[data-lang]').forEach(function (btn) {
    btn.addEventListener('click', function () { setLang(this.dataset.lang); });
  });
  setLang(initialLang);

  /* ============================================================
     3. 読書進捗バー
     ============================================================ */
  var progressBar = document.createElement('div');
  progressBar.className = 'reading-progress';
  document.body.insertBefore(progressBar, document.body.firstChild);
  window.addEventListener('scroll', function () {
    var total = document.documentElement.scrollHeight - window.innerHeight;
    progressBar.style.width = (total > 0 ? Math.min(window.pageYOffset / total * 100, 100) : 0) + '%';
  }, { passive: true });

  /* ============================================================
     4. sections から TOC を自動生成
     ============================================================ */
  var sections = Array.from(document.querySelectorAll('section[id]'));
  if (!sections.length) return;

  function buildItems() {
    return sections.map(function (sec) {
      var h2 = sec.querySelector('h2');
      var jaEl = h2 && h2.querySelector('.ja-only');
      var enEl = h2 && h2.querySelector('.en-only');
      var jaText = jaEl ? jaEl.textContent : (h2 ? h2.textContent : sec.id);
      var enText = enEl ? enEl.textContent : jaText;
      return '<li><a href="#' + sec.id + '">' +
        '<span class="ja-only">' + jaText + '</span>' +
        '<span class="en-only">' + enText + '</span>' +
        '</a></li>';
    }).join('');
  }

  var items = buildItems();
  var tocHeading =
    '<h2><span class="ja-only">\u76ee\u6b21</span><span class="en-only">Contents</span></h2>';

  /* ============================================================
     5. TOC サイドバー（デスクトップ）
     ============================================================ */
  var sidebar = document.createElement('nav');
  sidebar.className = 'toc-sidebar';
  sidebar.innerHTML =
    '<div class="toc-sidebar-inner">' + tocHeading +
    '<ol>' + items + '</ol></div>';
  document.body.appendChild(sidebar);

  /* ============================================================
     6. TOC sticky 動作
     ============================================================ */
  var STICK_TOP = 80;
  var WIDE_BREAKPOINT = 1250;
  var cachedOriginTop = null;

  function getOriginTop() {
    if (cachedOriginTop !== null) return cachedOriginTop;
    var rect = sections[0].getBoundingClientRect();
    cachedOriginTop = rect.top + window.pageYOffset;
    return cachedOriginTop;
  }

  function updateSidebarPosition() {
    if (window.innerWidth < WIDE_BREAKPOINT) {
      sidebar.style.position = '';
      sidebar.style.top = '';
      return;
    }
    var originTop = getOriginTop();
    var scrollY = window.pageYOffset;
    if (scrollY + STICK_TOP >= originTop) {
      sidebar.style.position = 'fixed';
      sidebar.style.top = STICK_TOP + 'px';
    } else {
      sidebar.style.position = 'absolute';
      sidebar.style.top = originTop + 'px';
    }
  }

  window.addEventListener('scroll', updateSidebarPosition, { passive: true });
  window.addEventListener('resize', function () {
    cachedOriginTop = null;
    updateSidebarPosition();
  }, { passive: true });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', updateSidebarPosition);
  } else {
    updateSidebarPosition();
  }

  /* ============================================================
     7. TOC FAB + オーバーレイ（モバイル）
     ============================================================ */
  var fab = document.createElement('button');
  fab.className = 'toc-fab';
  fab.setAttribute('aria-label', '\u76ee\u6b21\u3092\u958b\u304f');
  fab.textContent = '\u2630';
  document.body.appendChild(fab);

  var overlay = document.createElement('div');
  overlay.className = 'toc-overlay';
  overlay.setAttribute('role', 'dialog');
  overlay.setAttribute('aria-modal', 'true');
  overlay.innerHTML =
    '<div class="toc-overlay-panel">' + tocHeading +
    '<ol>' + items + '</ol></div>';
  document.body.appendChild(overlay);

  fab.addEventListener('click', function () { overlay.classList.add('open'); });
  overlay.addEventListener('click', function (e) {
    if (e.target === overlay) overlay.classList.remove('open');
  });
  overlay.querySelectorAll('a').forEach(function (a) {
    a.addEventListener('click', function () { overlay.classList.remove('open'); });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      overlay.classList.remove('open');
      lightbox.classList.remove('open');
    }
  });

  /* ============================================================
     8. スクロールハイライト
     ============================================================ */
  var allLinks = Array.from(document.querySelectorAll(
    '.toc-sidebar a[href^="#"], .toc-overlay-panel a[href^="#"]'
  ));

  function setActive(id) {
    allLinks.forEach(function (a) {
      a.classList.toggle('toc-active', a.getAttribute('href').slice(1) === id);
    });
  }

  if (sections[0]) setActive(sections[0].id);

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) setActive(entry.target.id);
    });
  }, { rootMargin: '-20% 0px -65% 0px', threshold: 0 });

  sections.forEach(function (s) { observer.observe(s); });

  /* ============================================================
     9. 図ライトボックス
     ============================================================ */
  var lightbox = document.createElement('div');
  lightbox.className = 'lightbox';
  var lbImg = document.createElement('img');
  lbImg.className = 'lightbox-img';
  lbImg.alt = '';
  lightbox.appendChild(lbImg);
  document.body.appendChild(lightbox);

  document.querySelectorAll('.figure img').forEach(function (img) {
    img.addEventListener('click', function () {
      lbImg.src = this.src;
      lbImg.alt = this.alt || '';
      lightbox.classList.add('open');
    });
  });
  lightbox.addEventListener('click', function () { lightbox.classList.remove('open'); });

  /* ============================================================
     10. 見出しアンカーリンク
     ============================================================ */
  document.querySelectorAll('section[id] h2').forEach(function (h) {
    var section = h.closest('section[id]');
    if (!section) return;
    var a = document.createElement('a');
    a.className = 'heading-anchor';
    a.href = '#' + section.id;
    a.textContent = '#';
    a.setAttribute('aria-hidden', 'true');
    h.appendChild(a);
  });
  /* ============================================================
     8. 前後論文ナビ（index.html をフェッチ）
     ============================================================ */
  (function () {
    var parts = window.location.pathname.replace(/\/$/, '').split('/');
    var currentDir = parts[parts.length - 2] || '';
    if (!currentDir) return;

    function onIndexLoaded(html) {
      var parser = new DOMParser();
      var doc = parser.parseFromString(html, 'text/html');
      var cards  = Array.from(doc.querySelectorAll('.paper-card'));
      var hrefs  = cards.map(function (c) { return c.getAttribute('href') || ''; });
      var titles = cards.map(function (c) {
        return ((c.querySelector('.card-title') || {}).textContent || '').trim();
      });

      var idx = hrefs.findIndex(function (h) { return h.indexOf(currentDir + '/') !== -1; });

      var nav = document.createElement('div');
      nav.className = 'paper-nav';

      if (idx > 0) {
        nav.innerHTML +=
          '<a class="paper-nav-btn prev" href="../' + hrefs[idx - 1] + '">' +
          '<span class="paper-nav-arrow">\u2190</span>' +
          '<div><div class="paper-nav-label">' +
          '<span class="ja-only">\u524d\u306e\u8ad6\u6587</span>' +
          '<span class="en-only">Previous</span></div>' +
          '<div class="paper-nav-title">' + titles[idx - 1] + '</div></div></a>';
      } else {
        nav.innerHTML += '<div></div>';
      }

      if (idx !== -1 && idx < hrefs.length - 1) {
        nav.innerHTML +=
          '<a class="paper-nav-btn next" href="../' + hrefs[idx + 1] + '">' +
          '<div><div class="paper-nav-label">' +
          '<span class="ja-only">\u6b21\u306e\u8ad6\u6587</span>' +
          '<span class="en-only">Next</span></div>' +
          '<div class="paper-nav-title">' + titles[idx + 1] + '</div></div>' +
          '<span class="paper-nav-arrow">\u2192</span></a>';
      } else {
        nav.innerHTML += '<div></div>';
      }

      var footer = document.querySelector('footer');
      if (footer) {
        document.body.insertBefore(nav, footer);
      } else {
        document.body.appendChild(nav);
      }
    }

    function xhrLoad(url, cb) {
      var xhr = new XMLHttpRequest();
      xhr.open('GET', url, true);
      xhr.onreadystatechange = function () {
        if (xhr.readyState === 4 && (xhr.status === 200 || xhr.status === 0) && xhr.responseText) {
          cb(xhr.responseText);
        }
      };
      try { xhr.send(); } catch (e) {}
    }

    if (typeof fetch !== 'undefined') {
      fetch('../index.html')
        .then(function (r) { return r.text(); })
        .then(onIndexLoaded)
        .catch(function () { xhrLoad('../index.html', onIndexLoaded); });
    } else {
      xhrLoad('../index.html', onIndexLoaded);
    }
  })();


})();
