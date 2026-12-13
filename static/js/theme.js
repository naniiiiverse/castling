/* Dark-mode toggle; remembers the choice locally, no account needed. */
(function () {
  var KEY = 'castling-theme';
  var root = document.documentElement;
  var saved = localStorage.getItem(KEY);
  if (saved === 'dark' || saved === 'light') root.dataset.theme = saved;

  function isDark() {
    return root.dataset.theme === 'dark' ||
      (!root.dataset.theme && window.matchMedia('(prefers-color-scheme: dark)').matches);
  }
  function toggle() {
    var next = isDark() ? 'light' : 'dark';
    root.dataset.theme = next;
    localStorage.setItem(KEY, next);
  }
  document.addEventListener('DOMContentLoaded', function () {
    var button = document.getElementById('theme-toggle');
    if (button) button.addEventListener('click', toggle);
  });
})();
