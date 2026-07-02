import { useParams, useNavigate } from 'react-router-dom';
import { useJob } from '../hooks/useJobs';
import { sanitizeHtml, formatDate, daysUntil } from '../lib/sanitize';
import { SOURCE_LABELS, SOURCE_COLORS } from '../lib/constants';
import { JobDetailSkeleton } from '../components/Skeleton';

export default function JobDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { job, loading } = useJob(id);

  if (loading) {
    return (
      <div>
        <div className="px-4 pt-2 pb-1">
          <button onClick={() => navigate(-1)} className="text-primary-600 text-sm">
            ← 返回
          </button>
        </div>
        <JobDetailSkeleton />
      </div>
    );
  }

  if (!job) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-400">岗位信息未找到</p>
        <button onClick={() => navigate('/')} className="text-primary-600 text-sm mt-2">
          返回列表
        </button>
      </div>
    );
  }

  const daysLeft = daysUntil(job.deadline);

  return (
    <div>
      {/* 顶部导航 */}
      <div className="px-4 pt-2 pb-1 flex justify-between items-center">
        <button onClick={() => navigate(-1)} className="text-primary-600 dark:text-primary-400 text-sm">
          ← 返回
        </button>
        <span className="text-xs text-gray-400">
          {formatDate(job.post_date)}
        </span>
      </div>

      {/* 基本信息 */}
      <div className="px-4">
        <h1 className="text-lg font-bold text-gray-900 dark:text-gray-100 mb-2">
          {job.title}
        </h1>

        <p className="text-base text-gray-700 dark:text-gray-300 mb-3">
          🏢 {job.company}
        </p>

        {/* 标签 */}
        <div className="flex flex-wrap gap-2 mb-3">
          {job.location && (
            <span className="px-2 py-1 text-xs rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300">
              📍 {job.location}
            </span>
          )}
          {job.job_type && (
            <span className="px-2 py-1 text-xs rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300">
              💼 {job.job_type}
            </span>
          )}
          {job.salary && (
            <span className="px-2 py-1 text-xs rounded-full bg-blue-50 dark:bg-blue-900 text-blue-700 dark:text-blue-200">
              💰 {job.salary}
            </span>
          )}
          {job.education_req && (
            <span className="px-2 py-1 text-xs rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300">
              🎓 {job.education_req}
            </span>
          )}
        </div>

        {/* 截止日期 */}
        {job.deadline && (
          <div className={`mb-3 p-3 rounded-lg ${daysLeft !== null && daysLeft <= 3 ? 'bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800' : 'bg-gray-50 dark:bg-gray-800'}`}>
            <p className="text-sm">
              ⏰ 截止日期：<span className="font-semibold">{formatDate(job.deadline)}</span>
              {daysLeft !== null && (
                <span className={`ml-2 text-xs px-2 py-0.5 rounded-full ${daysLeft <= 3 ? 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-200' : 'bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300'}`}>
                  {daysLeft <= 0 ? '今日截止' : `剩余 ${daysLeft} 天`}
                </span>
              )}
            </p>
          </div>
        )}
      </div>

      {/* 分隔线 */}
      <div className="border-t border-gray-200 dark:border-gray-700 my-1" />

      {/* 招聘描述（内联渲染） */}
      <div className="px-4 py-3">
        <h2 className="text-sm font-semibold text-gray-900 dark:text-gray-100 mb-3">
          📝 招聘详情
        </h2>
        {job.description ? (
          <div
            className="job-description text-gray-700 dark:text-gray-300"
            dangerouslySetInnerHTML={{ __html: sanitizeHtml(job.description) }}
          />
        ) : (
          <p className="text-sm text-gray-400">暂无详细描述，请查看原始页面</p>
        )}
      </div>

      {/* 来源链接 */}
      <div className="px-4 pb-6">
        <h3 className="text-sm font-semibold text-gray-900 dark:text-gray-100 mb-2">
          🔗 查看原始页面
        </h3>
        <div className="space-y-1.5">
          {job.source_urls?.map((url, idx) => {
            const source = job.source_systems?.[idx] || '';
            return (
              <a
                key={idx}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className={`block px-3 py-2.5 rounded-lg text-sm ${SOURCE_COLORS[source] || 'bg-gray-100 text-gray-700'} hover:opacity-80 transition-opacity`}
              >
                在 {SOURCE_LABELS[source] || '原始网站'} 查看 →
              </a>
            );
          })}
        </div>

        {/* 首次出现时间 */}
        <p className="text-xs text-gray-400 dark:text-gray-500 mt-4">
          首次收录：{formatDate(job.first_seen_at)}
        </p>
      </div>
    </div>
  );
}
