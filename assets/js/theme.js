/* Loaded in <head> without `defer`: it sets the theme before the first paint, so there is
   no flash of the wrong palette. */
(function () {
  try {
    var stored = localStorage.getItem('rf-theme');
    if (stored === 'light' || stored === 'dark') document.documentElement.dataset.theme = stored;
  } catch (e) {}
})();
