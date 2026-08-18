document.addEventListener('DOMContentLoaded', function () {
  document.body.classList.add('is-carousel-active');

  const carousels = Array.from(document.querySelectorAll('.product-carousel'));
  carousels.forEach(carousel => {
    const track = carousel.querySelector('.carousel-track');
    const items = Array.from(track.querySelectorAll('.carousel-item'));
    const prevBtn = carousel.querySelector('.carousel-control.prev');
    const nextBtn = carousel.querySelector('.carousel-control.next');

    let index = 0;

    function visibleCount() {
      const wrapper = carousel.querySelector('.carousel-track-wrapper');
      const item = items[0];
      if (!item) return 1;
      return Math.max(1, Math.floor(wrapper.clientWidth / item.getBoundingClientRect().width));
    }

    function scrollToIndex(i, smooth = true) {
      const wrapper = carousel.querySelector('.carousel-track-wrapper');
      const target = items[i];
      if (!target) return;
      const x = target.offsetLeft;
      wrapper.scrollTo({ left: x, behavior: smooth ? 'smooth' : 'auto' });
    }

    function clampIndex(i) {
      return Math.max(0, Math.min(i, Math.max(0, items.length - visibleCount())));
    }

    prevBtn && prevBtn.addEventListener('click', function () {
      index = clampIndex(index - visibleCount());
      scrollToIndex(index);
    });

    nextBtn && nextBtn.addEventListener('click', function () {
      index = clampIndex(index + visibleCount());
      scrollToIndex(index);
    });

    // keyboard navigation and focusability
    carousel.setAttribute('tabindex', '0');
    carousel.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') prevBtn && prevBtn.click();
      if (e.key === 'ArrowRight') nextBtn && nextBtn.click();
    });

    // resize: ensure index remains valid
    window.addEventListener('resize', function () {
      index = clampIndex(index);
      scrollToIndex(index, false);
    });

    // Enable dragging / swipe for the wrapper (basic) - graceful simple implementation
    const wrapper = carousel.querySelector('.carousel-track-wrapper');
    let isDown = false; let startX = 0; let scrollLeft = 0;
    wrapper.addEventListener('mousedown', (e) => {
      isDown = true; wrapper.classList.add('dragging'); startX = e.pageX - wrapper.offsetLeft; scrollLeft = wrapper.scrollLeft;
    });
    wrapper.addEventListener('mouseleave', () => { isDown = false; wrapper.classList.remove('dragging'); });
    wrapper.addEventListener('mouseup', () => { isDown = false; wrapper.classList.remove('dragging'); });
    wrapper.addEventListener('mousemove', (e) => { if (!isDown) return; e.preventDefault(); const x = e.pageX - wrapper.offsetLeft; const walk = (x - startX); wrapper.scrollLeft = scrollLeft - walk; });

    // touch support
    wrapper.addEventListener('touchstart', (e) => { startX = e.touches[0].pageX - wrapper.offsetLeft; scrollLeft = wrapper.scrollLeft; });
    wrapper.addEventListener('touchmove', (e) => { const x = e.touches[0].pageX - wrapper.offsetLeft; const walk = (x - startX); wrapper.scrollLeft = scrollLeft - walk; });

    // Initialize
    scrollToIndex(0, false);
  });
});