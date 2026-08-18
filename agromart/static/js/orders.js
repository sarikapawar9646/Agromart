document.addEventListener('click', function (e) {
  if (e.target && e.target.matches('.items-toggle')) {
    var id = e.target.dataset.order;
    var el = document.getElementById('items-' + id);
    if (!el) return;
    var hidden = window.getComputedStyle(el).display === 'none';
    el.style.display = hidden ? '' : 'none';
    e.target.textContent = hidden ? 'Hide Items' : 'Show Items';
  }
});

// On load, set button text appropriately based on viewport
function setInitialToggleText() {
  var toggles = document.querySelectorAll('.items-toggle');
  toggles.forEach(function (btn) {
    var id = btn.dataset.order;
    var el = document.getElementById('items-' + id);
    if (!el) return;
    if (window.innerWidth <= 900) {
      el.style.display = 'none';
      btn.textContent = 'Show Items';
    } else {
      el.style.display = '';
      btn.textContent = 'Hide Items';
    }
  });
}

window.addEventListener('resize', setInitialToggleText);
window.addEventListener('load', setInitialToggleText);
