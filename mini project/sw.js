// ─── PharmacyQR Service Worker ────────────────────────────
// Handles persistent medicine reminder notifications

const ALARMS = [];   // { medName, timeStr, id }

self.addEventListener('install', () => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
});

// ─── Listen for alarm messages from the page ──────────────
self.addEventListener('message', (event) => {
  const data = event.data;

  if (data.type === 'SCHEDULE_ALARM') {
    scheduleAlarm(data.medName, data.timeStr, data.id);
  }

  if (data.type === 'SCHEDULE_ALL_ALARMS') {
    data.alarms.forEach(a => {
      scheduleAlarm(a.medName, a.timeStr, a.id);
    });
  }
});

function scheduleAlarm(medName, timeStr, id) {
  const [h, m] = timeStr.split(':').map(Number);
  const now = new Date();
  const alarmTime = new Date();
  alarmTime.setHours(h, m, 0, 0);

  // If the time has already passed today, schedule for tomorrow
  if (alarmTime <= now) {
    alarmTime.setDate(alarmTime.getDate() + 1);
  }

  const delay = alarmTime.getTime() - now.getTime();

  setTimeout(() => {
    self.registration.showNotification('💊 PharmacyQR Reminder', {
      body: `Time to take ${medName}!`,
      icon: '/favicon.ico',
      tag: `med-${id || medName}-${timeStr}`,
      requireInteraction: true,
      vibrate: [200, 100, 200, 100, 200],
      actions: [
        { action: 'taken', title: '✅ Taken' },
        { action: 'snooze', title: '⏰ Snooze 10min' }
      ]
    });
  }, delay);
}

// ─── Handle notification clicks ───────────────────────────
self.addEventListener('notificationclick', (event) => {
  event.notification.close();

  if (event.action === 'snooze') {
    // Snooze for 10 minutes
    const parts = event.notification.tag.split('-');
    const medName = parts.slice(1, -1).join('-');
    setTimeout(() => {
      self.registration.showNotification('💊 PharmacyQR Reminder (Snoozed)', {
        body: `Time to take ${medName}! (snoozed reminder)`,
        icon: '/favicon.ico',
        tag: event.notification.tag + '-snooze',
        requireInteraction: true,
        vibrate: [200, 100, 200]
      });
    }, 10 * 60 * 1000);
  } else {
    // Open the schedule page
    event.waitUntil(
      self.clients.matchAll({ type: 'window' }).then(clients => {
        if (clients.length > 0) {
          clients[0].focus();
        } else {
          self.clients.openWindow('/');
        }
      })
    );
  }
});
