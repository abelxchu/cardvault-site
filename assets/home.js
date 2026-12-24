// 首頁「使用者評價」：把同一排名片複製到夠長，讓它可以無縫往左滾。
(function(){
  var belt = document.querySelector('.belt'), ul = belt && belt.querySelector('ul');
  if (!ul || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var w = ul.getBoundingClientRect().width;
  // 至少蓋住 3840px 寬的螢幕，視窗拉大也不會露出空白
  for (var i = Math.ceil(3840 / w); i > 0; i--) {
    var c = ul.cloneNode(true);
    c.setAttribute('aria-hidden', 'true');
    belt.appendChild(c);
  }
  belt.style.setProperty('--t', Math.round(w / 38) + 's');
  belt.classList.add('go');
})();
