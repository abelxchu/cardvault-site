// 名片夾 CardVault 官網共用腳本：語言切換。
// 中英文是各自獨立的網址（/ 與 /en/），由 build.py 從 _src/ 拆出來。
(function(){
  var isEn = document.documentElement.lang === 'en';
  var link = document.querySelector('a.lang[data-set-lang]');
  if (!link) return;
  var other = link.getAttribute('data-set-lang');
  var save = function(l){ try { localStorage.setItem('cardvault_lang', l); } catch (e) {} };
  var saved = null, q = null;
  try { q = new URLSearchParams(location.search).get('lang'); } catch (e) {}
  try { saved = localStorage.getItem('cardvault_lang'); } catch (e) {}
  if (q === 'en' || q === 'zh') { save(q); saved = q; }
  // 只有舊的 ?lang= 連結，或訪客自己選過語言，才會轉頁；不依瀏覽器語言轉（否則 Google 只看得到英文）
  if (saved === other) { location.replace(link.getAttribute('href') + location.hash); return; }
  Array.prototype.forEach.call(document.querySelectorAll('a.lang[data-set-lang]'), function(a){
    a.addEventListener('click', function(){ save(other); });
  });
  // 瀏覽器不是中文的訪客，在中文頁上方提示有英文版
  if (!isEn && !saved && (navigator.language || '').toLowerCase().indexOf('zh') !== 0) {
    var bar = document.createElement('a');
    bar.className = 'lang-bar'; bar.lang = 'en'; bar.href = link.getAttribute('href');
    bar.textContent = 'View this page in English →';
    bar.addEventListener('click', function(){ save('en'); });
    document.body.insertBefore(bar, document.body.firstChild);
  }
})();
