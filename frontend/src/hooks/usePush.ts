import { useState, useEffect } from 'react';
import { supabase } from '../lib/supabase';
import { getUserToken } from '../lib/sanitize';
import { useAppStore } from '../stores/appStore';

/**
 * 推送订阅管理 hook
 */
export function usePush() {
  const userToken = getUserToken();
  const wxpusherUid = useAppStore((s) => s.wxpusherUid);
  const setWxpusherUid = useAppStore((s) => s.setWxpusherUid);
  const [webPushSubscribed, setWebPushSubscribed] = useState(false);
  const [loading, setLoading] = useState(true);

  // 检查 Web Push 订阅状态
  useEffect(() => {
    const checkSubscription = async () => {
      try {
        if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
          setWebPushSubscribed(false);
          setLoading(false);
          return;
        }

        const registration = await navigator.serviceWorker.ready;
        const subscription = await registration.pushManager.getSubscription();
        setWebPushSubscribed(!!subscription);
      } catch (e) {
        console.error('检查推送订阅失败:', e);
        setWebPushSubscribed(false);
      }
      setLoading(false);
    };

    checkSubscription();
  }, []);

  // 订阅 Web Push
  const subscribeWebPush = async () => {
    try {
      const registration = await navigator.serviceWorker.ready;
      const vapidKey = import.meta.env.VITE_VAPID_PUBLIC_KEY || '';

      if (!vapidKey) {
        alert('VAPID 公钥未配置');
        return false;
      }

      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(vapidKey),
      });

      // 存储订阅到数据库
      await supabase.from('push_subscriptions').insert({
        user_token: userToken,
        subscription: subscription.toJSON(),
        browser_info: navigator.userAgent,
      });

      // 同时更新用户过滤器（关联 user_token）
      await supabase.from('user_filters').upsert(
        {
          user_token: userToken,
          push_subscription: subscription.toJSON(),
        },
        { onConflict: 'user_token' }
      );

      setWebPushSubscribed(true);
      return true;
    } catch (e) {
      console.error('Web Push 订阅失败:', e);
      return false;
    }
  };

  // 取消 Web Push 订阅
  const unsubscribeWebPush = async () => {
    try {
      const registration = await navigator.serviceWorker.ready;
      const subscription = await registration.pushManager.getSubscription();
      if (subscription) {
        await subscription.unsubscribe();
      }
      await supabase
        .from('push_subscriptions')
        .update({ is_active: false })
        .eq('user_token', userToken);
      setWebPushSubscribed(false);
    } catch (e) {
      console.error('取消订阅失败:', e);
    }
  };

  // 更新用户过滤器到数据库
  const syncFilters = async () => {
    const store = useAppStore.getState();
    try {
      await supabase.from('user_filters').upsert(
        {
          user_token: userToken,
          keywords: store.filter.keywords,
          exclude_keywords: store.filter.excludeKeywords,
          locations: store.filter.locations,
          push_enabled: store.filter.pushEnabled,
          wxpusher_uid: wxpusherUid || null,
        },
        { onConflict: 'user_token' }
      );
    } catch (e) {
      console.error('同步过滤器失败:', e);
    }
  };

  return {
    loading,
    webPushSubscribed,
    subscribeWebPush,
    unsubscribeWebPush,
    syncFilters,
  };
}

// 工具函数：Base64 URL 转 Uint8Array
function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}
