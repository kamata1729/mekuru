/**
 * toc.js — サイドバー TOC のアクティブハイライト＋モバイル FAB オーバーレイ
 */
(function () {
  'use strict';

  var sections = Array.from(document.querySelectorAll('section[id]'));
  if (!sections.length) return;

  var allLinks = Array.from(document.querySelectorAll(
    '.toc-sidebar a[href^="#"], .toc-overlay-panel a[href^="#"]'
  ));

  // --- アクティブリンクを更新 ---
  function setActive(id) {
    allLinks.forEach(function (a) {
      var href = a.getAttribute('href').slice(1);
      a.classList.toggle('toc-active', href === id);
    });
  }

  // --- IntersectionObserver でセクションを監視 ---
  var activeId = sections[0] ? sections[0].id : null;
  setActive(activeId);

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        activeId = entry.target.id;
        setActive(activeId);
      }
    });
  }, {
    // ビューポートの上端から20%〜下端70%の範囲に入ったらアクティブ
    rootMargin: '-20% 0px -65% 0px',
    threshold: 0
  });

  sections.forEach(function (s) { observer.observe(s); });

  // --- モバイル FAB / オーバーレイ ---
  var fab = document.querySelector('.toc-fab');
  var overlay = document.querySelector('.toc-overlay');
  var overlayLinks = document.querySelectorAll('.toc-overlay-panel a');

  if (fab && overlay) {
    // FABをタップ → オーバーレイを開く
    fab.addEventListener('click', function () {
      overlay.classList.add('open');
    });

    // 背景タップ → 閉じる
    overlay.addEventListener('click', function (e) {
      if (e.target === overlay) overlay.classList.remove('open');
    });

    // リンククリック → スクロール後に閉じる
    overlayLinks.forEach(function (a) {
      a.addEventListener('click', function () {
        overlay.classList.remove('open');
      });
    });

    // ESCキーでも閉じる
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') overlay.classList.remove('open');
    });
  }
})();
