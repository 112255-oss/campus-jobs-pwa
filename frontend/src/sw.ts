// 自定义 Service Worker（用于 PWA Web Push）
// vite-plugin-pwa 使用 injectManifest 策略

/// <reference lib="webworker" />

import { clientsClaim } from 'workbox-core';
import { precacheAndRoute, createHandlerBoundToURL } from 'workbox-precaching';
import { registerRoute, NavigationRoute } from 'workbox-routing';
import { NetworkFirst, CacheFirst } from 'workbox-strategies';
import { ExpirationPlugin } from 'workbox-expiration';

declare let self: ServiceWorkerGlobalScope;

clientsClaim();

// 预缓存
precacheAndRoute(self.__WB_MANIFEST);

// 导航请求：NetworkFirst
const handler = createHandlerBoundToURL('/index.html');
const navigationRoute = new NavigationRoute(handler, {
  denylist: [/^\/api\//, /^\/rest\//],
});
registerRoute(navigationRoute);

// API 缓存（Supabase）
registerRoute(
  /^https:\/\/.*\.supabase\.co\/rest\/v1\/.*/i,
  new NetworkFirst({
    cacheName: 'api-cache',
    plugins: [
      new ExpirationPlugin({
        maxEntries: 200,
        maxAgeSeconds: 60 * 60, // 1 小时
      }),
    ],
    networkTimeoutSeconds: 10,
  })
);

// 图片缓存
registerRoute(
  /\.(png|jpg|jpeg|svg|gif|webp|ico)$/,
  new CacheFirst({
    cacheName: 'image-cache',
    plugins: [
      new ExpirationPlugin({
        maxEntries: 50,
        maxAgeSeconds: 7 * 24 * 60 * 60, // 7 天
      }),
    ],
  })
);

// ============================================================
// Web Push 事件处理（仅 Android Chrome/Edge 生效）
// ============================================================
self.addEventListener('push', (event: PushEvent) => {
  if (!event.data) return;

  try {
    const payload = event.data.json();
    const { title, body, icon, badge, data, requireInteraction } = payload;

    const options: NotificationOptions = {
      body: body || '',
      icon: icon || '/icon-192.png',
      badge: badge || '/icon-192.png',
      data: data || {},
      requireInteraction: requireInteraction || false,
      vibrate: [200, 100, 200],
      tag: data?.type || 'job-notification',
    };

    event.waitUntil(
      self.registration.showNotification(title || '校园招聘通知', options)
    );
  } catch {
    // 纯文本消息
    event.waitUntil(
      self.registration.showNotification('校园招聘通知', {
        body: event.data.text(),
        icon: '/icon-192.png',
        badge: '/icon-192.png',
      })
    );
  }
});

// 点击通知 → 打开 PWA
self.addEventListener('notificationclick', (event: NotificationEvent) => {
  event.notification.close();

  const urlToOpen = event.notification.data?.url || '/';

  event.waitUntil(
    self.clients.matchAll({ type: 'window' }).then((clientsArr) => {
      // 如果已有打开的窗口，聚焦它
      const existingClient = clientsArr.find((c) => c.url.includes(self.location.origin));
      if (existingClient) {
        existingClient.focus();
        existingClient.navigate(urlToOpen);
      } else {
        self.clients.openWindow(urlToOpen);
      }
    })
  );
});
