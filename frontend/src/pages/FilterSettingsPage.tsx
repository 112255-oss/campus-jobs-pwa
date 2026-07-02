import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppStore } from '../stores/appStore';
import { usePush } from '../hooks/usePush';

export default function FilterSettingsPage() {
  const navigate = useNavigate();
  const filter = useAppStore((s) => s.filter);
  const addKeyword = useAppStore((s) => s.addKeyword);
  const removeKeyword = useAppStore((s) => s.removeKeyword);
  const addExcludeKeyword = useAppStore((s) => s.addExcludeKeyword);
  const removeExcludeKeyword = useAppStore((s) => s.removeExcludeKeyword);
  const addLocation = useAppStore((s) => s.addLocation);
  const removeLocation = useAppStore((s) => s.removeLocation);
  const togglePush = useAppStore((s) => s.togglePush);
  const { syncFilters } = usePush();

  const [newKeyword, setNewKeyword] = useState('');
  const [newExclude, setNewExclude] = useState('');
  const [newLocation, setNewLocation] = useState('');

  const handleSave = async () => {
    await syncFilters();
    navigate('/');
  };

  return (
    <div className="px-4 pt-4">
      <div className="flex justify-between items-center mb-4">
        <h1 className="text-xl font-bold text-gray-900 dark:text-gray-100">
          筛选设置
        </h1>
        <button
          onClick={handleSave}
          className="px-4 py-1.5 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors"
        >
          保存
        </button>
      </div>

      {/* 推送开关 */}
      <div className="bg-white dark:bg-gray-800 rounded-lg p-4 mb-4 border border-gray-200 dark:border-gray-700">
        <div className="flex justify-between items-center">
          <div>
            <h3 className="text-sm font-semibold">🔔 推送通知</h3>
            <p className="text-xs text-gray-500 mt-0.5">接收每日新增岗位推送</p>
          </div>
          <button
            onClick={togglePush}
            className={`relative w-12 h-6 rounded-full transition-colors ${
              filter.pushEnabled ? 'bg-primary-600' : 'bg-gray-300 dark:bg-gray-600'
            }`}
          >
            <span
              className={`absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-transform ${
                filter.pushEnabled ? 'translate-x-6' : 'translate-x-0.5'
              }`}
            />
          </button>
        </div>
      </div>

      {/* 关键词 */}
      <div className="bg-white dark:bg-gray-800 rounded-lg p-4 mb-4 border border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-semibold mb-2">🎯 关注关键词</h3>
        <p className="text-xs text-gray-500 mb-3">
          包含这些关键词的岗位会优先推送
        </p>
        <div className="flex gap-2 mb-2">
          <input
            type="text"
            value={newKeyword}
            onChange={(e) => setNewKeyword(e.target.value)}
            placeholder="例如：算法工程师"
            className="flex-1 px-3 py-2 text-sm border border-gray-200 dark:border-gray-600 rounded-lg bg-gray-50 dark:bg-gray-700 focus:outline-none focus:ring-1 focus:ring-primary-500"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && newKeyword.trim()) {
                addKeyword(newKeyword.trim());
                setNewKeyword('');
              }
            }}
          />
          <button
            onClick={() => {
              if (newKeyword.trim()) {
                addKeyword(newKeyword.trim());
                setNewKeyword('');
              }
            }}
            className="px-3 py-2 bg-primary-600 text-white text-sm rounded-lg"
          >
            添加
          </button>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {filter.keywords.map((kw) => (
            <span
              key={kw}
              className="inline-flex items-center gap-1 px-2.5 py-1 text-xs rounded-full bg-primary-100 dark:bg-primary-900 text-primary-700 dark:text-primary-200"
            >
              {kw}
              <button onClick={() => removeKeyword(kw)} className="ml-0.5 hover:text-red-500">
                ✕
              </button>
            </span>
          ))}
        </div>
      </div>

      {/* 排除关键词 */}
      <div className="bg-white dark:bg-gray-800 rounded-lg p-4 mb-4 border border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-semibold mb-2">🚫 排除关键词</h3>
        <p className="text-xs text-gray-500 mb-3">不接收包含这些关键词的岗位</p>
        <div className="flex gap-2 mb-2">
          <input
            type="text"
            value={newExclude}
            onChange={(e) => setNewExclude(e.target.value)}
            placeholder="例如：销售"
            className="flex-1 px-3 py-2 text-sm border border-gray-200 dark:border-gray-600 rounded-lg bg-gray-50 dark:bg-gray-700 focus:outline-none focus:ring-1 focus:ring-primary-500"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && newExclude.trim()) {
                addExcludeKeyword(newExclude.trim());
                setNewExclude('');
              }
            }}
          />
          <button
            onClick={() => {
              if (newExclude.trim()) {
                addExcludeKeyword(newExclude.trim());
                setNewExclude('');
              }
            }}
            className="px-3 py-2 bg-red-500 text-white text-sm rounded-lg"
          >
            添加
          </button>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {filter.excludeKeywords.map((kw) => (
            <span
              key={kw}
              className="inline-flex items-center gap-1 px-2.5 py-1 text-xs rounded-full bg-red-100 dark:bg-red-900 text-red-700 dark:text-red-200"
            >
              {kw}
              <button onClick={() => removeExcludeKeyword(kw)} className="ml-0.5 hover:text-red-500">
                ✕
              </button>
            </span>
          ))}
        </div>
      </div>

      {/* 意向城市 */}
      <div className="bg-white dark:bg-gray-800 rounded-lg p-4 mb-4 border border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-semibold mb-2">📍 意向城市</h3>
        <p className="text-xs text-gray-500 mb-3">仅接收这些城市的岗位</p>
        <div className="flex gap-2 mb-2">
          <input
            type="text"
            value={newLocation}
            onChange={(e) => setNewLocation(e.target.value)}
            placeholder="例如：太原"
            className="flex-1 px-3 py-2 text-sm border border-gray-200 dark:border-gray-600 rounded-lg bg-gray-50 dark:bg-gray-700 focus:outline-none focus:ring-1 focus:ring-primary-500"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && newLocation.trim()) {
                addLocation(newLocation.trim());
                setNewLocation('');
              }
            }}
          />
          <button
            onClick={() => {
              if (newLocation.trim()) {
                addLocation(newLocation.trim());
                setNewLocation('');
              }
            }}
            className="px-3 py-2 bg-primary-600 text-white text-sm rounded-lg"
          >
            添加
          </button>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {filter.locations.map((loc) => (
            <span
              key={loc}
              className="inline-flex items-center gap-1 px-2.5 py-1 text-xs rounded-full bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-200"
            >
              {loc}
              <button onClick={() => removeLocation(loc)} className="ml-0.5 hover:text-red-500">
                ✕
              </button>
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
