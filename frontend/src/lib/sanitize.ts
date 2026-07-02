import DOMPurify from 'dompurify';

/**
 * 清洗 HTML 内容，防止 XSS 攻击
 * 用于安全地渲染爬虫提取的招聘描述 HTML
 */
export function sanitizeHtml(html: string): string {
  if (!html) return '';

  return DOMPurify.sanitize(html, {
    ALLOWED_TAGS: [
      'p', 'br', 'b', 'i', 'u', 'em', 'strong', 'span', 'div',
      'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
      'ul', 'ol', 'li', 'dl', 'dt', 'dd',
      'table', 'thead', 'tbody', 'tr', 'th', 'td',
      'a', 'img', 'hr', 'pre', 'code', 'blockquote',
      'font', 'sub', 'sup',
    ],
    ALLOWED_ATTR: ['href', 'src', 'alt', 'title', 'width', 'height', 'class', 'style', 'target', 'colspan', 'rowspan'],
    ALLOW_DATA_ATTR: false,
  });
}

/**
 * 截断文本
 */
export function truncate(text: string, maxLen: number = 100): string {
  if (!text || text.length <= maxLen) return text || '';
  return text.slice(0, maxLen) + '...';
}

/**
 * 格式化日期显示
 */
export function formatDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  });
}

/**
 * 计算截止剩余天数
 */
export function daysUntil(deadline: string | null | undefined): number | null {
  if (!deadline) return null;
  const d = new Date(deadline);
  if (isNaN(d.getTime())) return null;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  d.setHours(0, 0, 0, 0);
  return Math.ceil((d.getTime() - today.getTime()) / (1000 * 60 * 60 * 24));
}

/**
 * 生成匿名用户标识
 */
export function getUserToken(): string {
  const key = 'campus_jobs_user_token';
  let token = localStorage.getItem(key);
  if (!token) {
    token = 'u_' + Math.random().toString(36).substring(2, 15) + Date.now().toString(36);
    localStorage.setItem(key, token);
  }
  return token;
}
