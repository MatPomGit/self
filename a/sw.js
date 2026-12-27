'use strict';
// Notification-only worker. Never intercept page requests or cache documents.
self.addEventListener('push', event => {
  let payload;
  try { payload = event.data.json(); } catch { payload = {}; }
  if (!payload || typeof payload !== 'object') payload = {};
  const decisions = Number.isSafeInteger(payload.decisions) && payload.decisions >= 0
    ? payload.decisions : 0;
  const tasks = Number.isSafeInteger(payload.tasks) && payload.tasks >= 0
    ? payload.tasks : 0;
  const items = Array.isArray(payload.items) ? payload.items.filter(id =>
    typeof id === 'string' && /^[A-Z0-9-]{3,48}$/.test(id)).slice(0, 3) : [];
  const body = payload.test === true
    ? 'Test powiadomień zakończony pomyślnie. Dotknij, aby otworzyć dashboard.'
    : `Decyzje do podjęcia: ${decisions}. Pilne zadania: ${tasks}.${items.length ? " " + items.join(", ") + "." : ""}`;
  event.waitUntil(self.registration.showNotification('MatPom · artykuły', {
    body, tag: 'matpom-articles', renotify: false,
    data: { section: decisions ? 'owner-decisions-title' : 'tasks-list' }
  }));
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  const section = event.notification.data?.section === 'tasks-list'
    ? 'tasks-list' : 'owner-decisions-title';
  const url = new URL('/a/#' + section, self.location.origin).href;
  event.waitUntil((async () => {
    const windows = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    for (const client of windows) {
      const current = new URL(client.url);
      if (current.origin === self.location.origin && current.pathname === '/a/') {
        await client.navigate(url);
        return client.focus();
      }
    }
    return self.clients.openWindow(url);
  })());
});
