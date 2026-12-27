/* Pair a single personal Android browser with the owner-only Actions secret. */
(() => {
  'use strict';
  const state = document.getElementById('push-state');
  const pair = document.getElementById('push-pair');
  const disable = document.getElementById('push-disable');
  const setup = document.getElementById('push-setup');
  const copy = document.getElementById('push-copy');
  let registration;
  // Configuration is held only in this page's memory until copied by the owner.
  let pending = null;

  function base64url(bytes) {
    return btoa(String.fromCharCode(...new Uint8Array(bytes)))
      .replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  async function refresh() {
    const subscription = await registration.pushManager.getSubscription();
    pair.disabled = Notification.permission === 'denied';
    pair.textContent = subscription ? 'Powiąż ponownie' : 'Włącz na tym urządzeniu';
    disable.hidden = !subscription;
    state.textContent = Notification.permission === 'denied'
      ? 'Powiadomienia zablokowane. Zmień uprawnienia witryny w przeglądarce.'
      : subscription
        ? 'Urządzenie zasubskrybowane. Wysyłkę potwierdź testem GitHub Actions.'
        : 'Powiadomienia wyłączone.';
  }

  if (!isSecureContext || !('serviceWorker' in navigator) || !('PushManager' in window) ||
      !('Notification' in window) || !crypto.subtle || !navigator.clipboard) {
    state.textContent = 'Ta przeglądarka nie obsługuje konfiguracji Web Push. Użyj Chrome na Androidzie przez HTTPS.';
    return;
  }

  // Register only this route, without a fetch listener or a cache.
  navigator.serviceWorker.register('./sw.js', { scope: './' })
    .then(() => navigator.serviceWorker.ready)
    .then(async ready => {
      if (new URL(ready.scope).pathname !== '/a/') throw new Error('Unexpected scope');
      registration = ready;
      await refresh();
    })
    .catch(() => { state.textContent = 'Nie można przygotować powiadomień w tej przeglądarce.'; });

  pair.addEventListener('click', async () => {
    pair.disabled = true;
    disable.disabled = true;
    pending = null;
    setup.hidden = true;
    try {
      if (await Notification.requestPermission() !== 'granted') {
        await refresh();
        return;
      }
      const keys = await crypto.subtle.generateKey(
        { name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']
      );
      const publicKey = await crypto.subtle.exportKey('raw', keys.publicKey);
      const privateKey = (await crypto.subtle.exportKey('jwk', keys.privateKey)).d;
      const previous = await registration.pushManager.getSubscription();
      if (previous && !await previous.unsubscribe()) throw new Error('Unsubscribe failed');
      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true, applicationServerKey: publicKey
      });
      pending = JSON.stringify({
        subscription: subscription.toJSON(), publicKey: base64url(publicKey), privateKey
      });
      setup.hidden = false;
      await refresh();
      state.textContent = 'Konfiguracja gotowa. Skopiuj ją do sekretu GitHub, następnie uruchom test.';
    } catch {
      await refresh().catch(() => {});
      state.textContent = 'Nie udało się powiązać urządzenia. Spróbuj ponownie.';
    } finally {
      disable.disabled = false;
      pair.disabled = Notification.permission === 'denied';
    }
  });

  copy.addEventListener('click', async () => {
    if (!pending) return;
    try {
      await navigator.clipboard.writeText(pending);
      state.textContent = 'Skopiowano. Wklej tylko do sekretu ARTICLES_PUSH_CONFIG na GitHub.';
    } catch {
      state.textContent = 'Nie udało się skopiować. Sprawdź uprawnienia schowka.';
    }
  });

  disable.addEventListener('click', async () => {
    pair.disabled = true;
    disable.disabled = true;
    pending = null;
    setup.hidden = true;
    try {
      const current = await registration.pushManager.getSubscription();
      if (current && !await current.unsubscribe()) throw new Error('Unsubscribe failed');
      await refresh();
      state.textContent = 'Subskrypcja usunięta. Możesz również usunąć sekret ARTICLES_PUSH_CONFIG.';
    } catch {
      state.textContent = 'Nie udało się wyłączyć subskrypcji. Spróbuj ponownie.';
    } finally {
      disable.disabled = false;
      pair.disabled = Notification.permission === 'denied';
    }
  });
})();
