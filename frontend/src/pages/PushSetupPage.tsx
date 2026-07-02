import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { usePush } from '../hooks/usePush';
import { useAppStore } from '../stores/appStore';

export default function PushSetupPage() {
  const navigate = useNavigate();
  const { webPushSubscribed, subscribeWebPush, unsubscribeWebPush, syncFilters } = usePush();
  const wxpusherUid = useAppStore((s) => s.wxpusherUid);
  const setWxpusherUid = useAppStore((s) => s.setWxpusherUid);
  const filter = useAppStore((s) => s.filter);

  const [uidInput, setUidInput] = useState(wxpusherUid);
  const [saving, setSaving] = useState(false);

  const handleSaveUid = async () => {
    setSaving(true);
    setWxpusherUid(uidInput.trim());
    await syncFilters();
    setSaving(false);
    alert('WxPusher UID 已保存');
  };

  return (
    <div className="px-4 pt-4">
      <div className="flex justify-between items-center mb-4">
        <h1 className="text-xl font-bold text-gray-900 dark:text-gray-100">
          推送设置
        </h1>
      </div>

      {/* 说明卡片 */}
      <div className="bg-blue-50 dark:bg-blue-900/30 border border-blue-200 dark:border-blue-800 rounded-lg p-4 mb-4">
        <p className="text-sm text-blue-800 dark:text-blue-200">
          💡 <strong>推送方式说明：</strong>iOS Safari 不支持 PWA Web Push，
          建议使用 WxPusher（主通道），安卓用户可额外开启 Web Push。
        </p>
      </div>

      {/* WxPusher 设置（主通道） */}
      <div className="bg-white dark:bg-gray-800 rounded-lg p-4 mb-4 border border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-semibold mb-1">
          📱 WxPusher 推送 <span className="text-xs text-green-600">推荐 · iOS+安卓通用</span>
        </h3>
        <p className="text-xs text-gray-500 mb-3">
          通过微信接收推送通知，免费、稳定、无需科学上网
        </p>

        <div className="bg-gray-50 dark:bg-gray-700 rounded-lg p-3 mb-3">
          <p className="text-xs font-semibold mb-2">📋 配置步骤：</p>
          <ol className="text-xs text-gray-600 dark:text-gray-400 space-y-1 list-decimal list-inside">
            <li>打开 <a href="https://wxpusher.zjiecode.com" target="_blank" rel="noopener noreferrer" className="text-primary-600 underline">wxpusher.zjiecode.com</a></li>
            <li>微信扫码关注 WxPusher 公众号</li>
            <li>在公众号菜单中找到你的 <strong>UID</strong></li>
            <li>将 UID 填入下方输入框并保存</li>
          </ol>
        </div>

        <div className="flex gap-2">
          <input
            type="text"
            value={uidInput}
            onChange={(e) => setUidInput(e.target.value)}
            placeholder="输入 WxPusher UID..."
            className="flex-1 px-3 py-2 text-sm border border-gray-200 dark:border-gray-600 rounded-lg bg-gray-50 dark:bg-gray-700 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
          <button
            onClick={handleSaveUid}
            disabled={saving || !uidInput.trim()}
            className="px-4 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 disabled:opacity-50 transition-colors"
          >
            {saving ? '保存中...' : '保存'}
          </button>
        </div>
      </div>

      {/* Web Push 设置（辅助通道） */}
      <div className="bg-white dark:bg-gray-800 rounded-lg p-4 mb-4 border border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-semibold mb-1">
          🔔 PWA Web Push <span className="text-xs text-orange-600">仅安卓 Chrome/Edge</span>
        </h3>
        <p className="text-xs text-gray-500 mb-3">
          浏览器原生推送通知，仅支持 Android 设备
        </p>

        {webPushSubscribed ? (
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="w-2 h-2 rounded-full bg-green-500" />
              <span className="text-sm text-green-600 dark:text-green-400">已订阅</span>
            </div>
            <button
              onClick={unsubscribeWebPush}
              className="px-3 py-1.5 text-sm text-red-600 border border-red-200 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/30"
            >
              取消订阅
            </button>
          </div>
        ) : (
          <button
            onClick={subscribeWebPush}
            className="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors"
          >
            开启 Web Push 通知
          </button>
        )}
      </div>

      {/* 当前状态摘要 */}
      <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-semibold mb-2">📊 当前推送状态</h3>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-gray-500">推送总开关</span>
            <span className={filter.pushEnabled ? 'text-green-600' : 'text-red-500'}>
              {filter.pushEnabled ? '已开启' : '已关闭'}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">WxPusher</span>
            <span className={wxpusherUid ? 'text-green-600' : 'text-gray-400'}>
              {wxpusherUid ? '已配置 ✓' : '未配置'}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">Web Push</span>
            <span className={webPushSubscribed ? 'text-green-600' : 'text-gray-400'}>
              {webPushSubscribed ? '已订阅 ✓' : '未订阅'}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">关注关键词</span>
            <span className="text-gray-600">
              {filter.keywords.length > 0 ? `${filter.keywords.length} 个` : '未设置'}
            </span>
          </div>
        </div>
      </div>

      <div className="h-4" />
    </div>
  );
}
