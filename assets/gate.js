/* Password gate for the work pages.
   Loaded in <head>, so the page stays hidden until the password is entered.
   This keeps casual visitors out; it is not real security (the pages are public files). */
(function () {
  var KEY = 'works-unlocked';
  var HASH = '86618dead4b0d6bb47d327de127bf227236c1f7f0766d56d8dba97dadd090822';

  try {
    if (sessionStorage.getItem(KEY) === '1') return;
  } catch (e) { /* storage blocked: ask every time */ }

  var zh = (document.documentElement.lang || '').toLowerCase().indexOf('zh') === 0;
  var t = zh ? {
    title: '這個作品需要密碼',
    lead: '請輸入密碼來看作品內容。',
    label: '密碼',
    go: '進入',
    wrong: '密碼不正確，請再試一次。',
    home: '← 回首頁'
  } : {
    title: 'This project needs a password',
    lead: 'Enter the password to view this case study.',
    label: 'Password',
    go: 'Enter',
    wrong: 'That password is not correct. Please try again.',
    home: '← Back to home'
  };

  var css =
    'html.gate-locked,html.gate-locked body{overflow:hidden!important}' +
    'html.gate-locked body>*:not(#gate){display:none!important}' +
    '#gate{position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;' +
      'padding:24px;background:#F1EEE7;color:#1C1A17;' +
      "font-family:'Noto Sans','Noto Sans TC',system-ui,-apple-system,sans-serif;-webkit-font-smoothing:antialiased}" +
    '#gate *{box-sizing:border-box}' +
    '#gate form{width:100%;max-width:380px;margin:0;padding:32px 28px;background:#FBF9F5;' +
      'border:1px solid rgba(28,26,23,.13);border-radius:16px}' +
    '#gate h1{margin:0;font-size:22px;line-height:1.35;font-weight:700;color:#1C1A17}' +
    '#gate p{margin:10px 0 0;font-size:15px;line-height:1.65;color:#736D62}' +
    '#gate label{display:block;margin:22px 0 8px;font-size:13px;font-weight:700;color:#1C1A17}' +
    '#gate .row{display:flex;gap:10px}' +
    '#gate input{flex:1;min-width:0;height:48px;padding:0 14px;font:inherit;font-size:16px;color:#1C1A17;' +
      'background:#fff;border:1px solid rgba(28,26,23,.3);border-radius:10px}' +
    '#gate input:focus{outline:2px solid #B0822B;outline-offset:1px;border-color:#B0822B}' +
    '#gate button{height:48px;padding:0 20px;font:inherit;font-size:15px;font-weight:700;color:#fff;' +
      'background:#8A6420;border:0;border-radius:10px;cursor:pointer;white-space:nowrap}' +
    '#gate button:hover{background:#75551B}' +
    '#gate button:focus-visible{outline:2px solid #1C1A17;outline-offset:2px}' +
    '#gate .err{min-height:22px;margin:10px 0 0;font-size:14px;line-height:1.55;color:#A3311F}' +
    '#gate a{display:inline-block;margin-top:10px;font-size:14px;font-weight:500;color:#736D62;text-decoration:none}' +
    '#gate a:hover{color:#1C1A17;text-decoration:underline}';

  var style = document.createElement('style');
  style.textContent = css;
  document.head.appendChild(style);
  document.documentElement.classList.add('gate-locked');

  function sha256(text) {
    var bytes = new TextEncoder().encode(text);
    return crypto.subtle.digest('SHA-256', bytes).then(function (buf) {
      return Array.prototype.map.call(new Uint8Array(buf), function (b) {
        return ('0' + b.toString(16)).slice(-2);
      }).join('');
    });
  }

  function build() {
    var gate = document.createElement('div');
    gate.id = 'gate';
    gate.innerHTML =
      '<form novalidate>' +
        '<h1 id="gate-title"></h1>' +
        '<p id="gate-lead"></p>' +
        '<label for="gate-input"></label>' +
        '<div class="row">' +
          '<input id="gate-input" type="password" inputmode="numeric" autocomplete="off" ' +
            'aria-describedby="gate-err">' +
          '<button type="submit"></button>' +
        '</div>' +
        '<p class="err" id="gate-err" role="alert"></p>' +
        '<a href="../../index.html"></a>' +
      '</form>';
    gate.setAttribute('role', 'dialog');
    gate.setAttribute('aria-modal', 'true');
    gate.setAttribute('aria-labelledby', 'gate-title');
    gate.querySelector('h1').textContent = t.title;
    gate.querySelector('#gate-lead').textContent = t.lead;
    gate.querySelector('label').textContent = t.label;
    gate.querySelector('button').textContent = t.go;
    gate.querySelector('a').textContent = t.home;
    document.body.appendChild(gate);

    var input = gate.querySelector('input');
    var err = gate.querySelector('.err');
    input.focus();

    gate.querySelector('form').addEventListener('submit', function (ev) {
      ev.preventDefault();
      sha256(input.value.trim()).then(function (hex) {
        if (hex !== HASH) {
          err.textContent = t.wrong;
          input.value = '';
          input.focus();
          return;
        }
        try { sessionStorage.setItem(KEY, '1'); } catch (e) { /* ignore */ }
        // Reload so charts, videos and demos start with the page visible.
        var stored = false;
        try { stored = sessionStorage.getItem(KEY) === '1'; } catch (e) { /* ignore */ }
        if (stored) {
          location.reload();
        } else {
          document.documentElement.classList.remove('gate-locked');
          gate.remove();
          window.dispatchEvent(new Event('resize'));
        }
      });
    });
  }

  if (document.body) build();
  else document.addEventListener('DOMContentLoaded', build);
})();
