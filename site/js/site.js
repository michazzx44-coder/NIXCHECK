/* Кровавые капли на фоне */
(function () {
  const container = document.getElementById('bloodDrops');
  if (!container) return;

  for (let i = 0; i < 18; i++) {
    const drop = document.createElement('div');
    drop.className = 'blood-drop';
    const left   = Math.random() * 100;
    const height = 40 + Math.random() * 80;
    const dur    = 3 + Math.random() * 5;
    const delay  = Math.random() * 8;
    const width  = 2 + Math.random() * 3;
    drop.style.cssText =
      `left:${left}%;height:${height}px;width:${width}px;` +
      `animation-duration:${dur}s;animation-delay:${delay}s`;
    container.appendChild(drop);
  }
})();

/* Анимация появления секций */
(function () {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.style.opacity = '1';
        e.target.style.transform = 'translateY(0)';
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll(
    '.feat-card,.game-card,.dl-card,.price-card,.doc-card,.sbar-item'
  ).forEach(el => {
    el.style.opacity    = '0';
    el.style.transform  = 'translateY(20px)';
    el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
    observer.observe(el);
  });
})();

/* Плавный скролл по якорям */
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const target = document.querySelector(a.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth' });
    }
  });
});
