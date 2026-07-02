import { useNavigate } from 'react-router-dom';
import type { Job } from '../hooks/useJobs';
import { SOURCE_LABELS, SOURCE_COLORS } from '../lib/constants';
import { formatDate, daysUntil } from '../lib/sanitize';

interface JobCardProps {
  job: Job;
}

export default function JobCard({ job }: JobCardProps) {
  const navigate = useNavigate();
  const daysLeft = daysUntil(job.deadline);

  return (
    <div
      onClick={() => navigate(`/job/${job.id}`)}
      className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-100 dark:border-gray-700 p-4 mb-3 cursor-pointer active:scale-[0.98] transition-transform"
    >
      {/* 标题行 */}
      <div className="flex justify-between items-start gap-2 mb-2">
        <h3 className="text-base font-semibold text-gray-900 dark:text-gray-100 flex-1 line-clamp-2">
          {job.title}
        </h3>
        {daysLeft !== null && daysLeft <= 3 && (
          <span className="flex-shrink-0 px-2 py-0.5 text-xs font-medium rounded-full bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-200">
            {daysLeft <= 0 ? '今日截止' : `剩${daysLeft}天`}
          </span>
        )}
      </div>

      {/* 公司名 */}
      <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
        🏢 {job.company}
      </p>

      {/* 详细信息 */}
      <div className="flex flex-wrap gap-2 text-xs text-gray-500 dark:text-gray-400 mb-2">
        {job.location && <span>📍 {job.location}</span>}
        {job.salary && <span>💰 {job.salary}</span>}
        {job.education_req && <span>🎓 {job.education_req}</span>}
      </div>

      {/* 底部：来源 + 日期 */}
      <div className="flex justify-between items-center">
        <div className="flex gap-1">
          {job.source_systems?.map((sys) => (
            <span
              key={sys}
              className={`px-1.5 py-0.5 text-xs rounded-full ${SOURCE_COLORS[sys] || 'bg-gray-100 text-gray-600'}`}
            >
              {SOURCE_LABELS[sys] || sys}
            </span>
          ))}
        </div>
        <span className="text-xs text-gray-400 dark:text-gray-500">
          {formatDate(job.post_date)}
        </span>
      </div>
    </div>
  );
}
