(() => {
  const frame = window.frameElement;
  const content = document.querySelector('main');
  if (frame && content) {
    const fit = () => {
      const height = Math.ceil(content.getBoundingClientRect().bottom + window.scrollY);
      if (height > 0 && frame.style.height !== height + 'px') frame.style.height = height + 'px';
    };
    new ResizeObserver(fit).observe(content);
    fit();
  }

  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.animate(
        [{opacity:.35,transform:'translateY(12px)'},{opacity:1,transform:'translateY(0)'}],
        {duration:460,easing:'cubic-bezier(.22,.75,.25,1)'}
      );
      observer.unobserve(entry.target);
    }
  }, {threshold:.10});
  for (const card of document.querySelectorAll('[data-module-reveal]')) observer.observe(card);
})();
