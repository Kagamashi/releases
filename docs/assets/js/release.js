/* Release permalink page: share/copy buttons. */
(function () {
  'use strict';

  var node = document.getElementById('share-payload');
  if (!node) return;

  var share;
  try { share = JSON.parse(node.textContent); } catch (e) { return; }

  var feedback = document.getElementById('copy-feedback');
  var timer;

  function flash(message) {
    if (!feedback) return;
    feedback.textContent = message;
    clearTimeout(timer);
    timer = setTimeout(function () { feedback.textContent = ''; }, 2500);
  }

  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    // http:// and file:// fall back to the old API.
    return new Promise(function (resolve, reject) {
      var area = document.createElement('textarea');
      area.value = text;
      area.setAttribute('readonly', '');
      area.style.position = 'fixed';
      area.style.opacity = '0';
      document.body.appendChild(area);
      area.select();
      try { document.execCommand('copy') ? resolve() : reject(); }
      catch (e) { reject(e); }
      finally { document.body.removeChild(area); }
    });
  }

  document.querySelectorAll('[data-copy]').forEach(function (button) {
    button.addEventListener('click', function () {
      var text = share[button.dataset.copy];
      if (!text) return;
      copy(text).then(
        function () { flash('Copied'); },
        function () { flash('Copy failed — select the text manually'); }
      );
    });
  });

  var email = document.getElementById('share-email');
  if (email) {
    email.href = 'mailto:?subject=' + encodeURIComponent(share.subject) +
      '&body=' + encodeURIComponent(share.plain);
  }
})();
