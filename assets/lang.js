/**
 * Tansa – 言語切替 + ダークモード（JA / EN）
 * index.html で共通利用。html 要素に lang-ja / lang-en / dark を付与する。
 */
(function () {
  'use strict';
  var LANG_KEY = 'tansa-lang';
  var DARK_KEY = 'tansa-dark';

  /* --- ダークモード FOUC 防止 --- */
  var savedDark; try { savedDark = localStorage.getItem(DARK_KEY); } catch (e) {}
  if (savedDark === '1') document.documentElement.classList.add('dark');

  function setLang(lang) {
    var html = document.documentElement;
    html.classList.remove('lang-ja', 'lang-en');
    html.classList.add('lang-' + lang);
    document.querySelectorAll('.lang-btn[data-lang]').forEach(function (btn) {
      btn.classList.toggle('active', btn.dataset.lang === lang);
    });
    try { localStorage.setItem(LANG_KEY, lang); } catch (e) {}
  }

  // 保存済みの言語を復元
  var saved; try { saved = localStorage.getItem(LANG_KEY); } catch (e) {}
  setLang(saved || 'ja');

  function applyDark(isDark) {
    document.documentElement.classList.toggle('dark', isDark);
    var btn = document.querySelector('.dark-btn-inner');
    if (btn) btn.textContent = isDark ? '\u2600\ufe0f' : '\uD83C\uDF19';
    try { localStorage.setItem(DARK_KEY, isDark ? '1' : '0'); } catch (e) {}
  }

  function setup() {
    document.querySelectorAll('.lang-btn[data-lang]').forEach(function (btn) {
      btn.addEventListener('click', function () { setLang(this.dataset.lang); });
    });
    var darkBtn = document.querySelector('.dark-btn-inner');
    if (darkBtn) {
      darkBtn.textContent = document.documentElement.classList.contains('dark') ? '\u2600\ufe0f' : '\uD83C\uDF19';
      darkBtn.addEventListener('click', function () {
        applyDark(!document.documentElement.classList.contains('dark'));
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', setup);
  } else {
    setup();
  }
})();
