/** 应用常量配置 */

// 应用地址
export const APP_URL = import.meta.env.VITE_APP_URL || window.location.origin;

// VAPID 公钥（用于 Web Push 订阅）
export const VAPID_PUBLIC_KEY = import.meta.env.VITE_VAPID_PUBLIC_KEY || '';

// 页面大小
export const PAGE_SIZE = 30;

// 来源标签映射
export const SOURCE_LABELS: Record<string, string> = {
  sxu_jysd: '山西大学',
  tyut: '太原理工大学',
};

// 来源颜色映射
export const SOURCE_COLORS: Record<string, string> = {
  sxu_jysd: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
  tyut: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
};

// 推送类型映射
export const PUSH_TYPE_LABELS: Record<string, string> = {
  daily_new: '当日新增',
  deadline: '即将截止',
  keyword_match: '关键词匹配',
};
