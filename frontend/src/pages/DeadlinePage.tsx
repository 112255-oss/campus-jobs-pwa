import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { supabase } from '../lib/supabase';
import type { Job } from '../hooks/useJobs';
import JobCard from '../components/JobCard';
import { JobCardSkeleton } from '../components/Skeleton';
import { daysUntil } from '../lib/sanitize';

export default function DeadlinePage() {
  const navigate = useNavigate();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchExpiringJobs = async () => {
      // 查询有截止日期的所有活跃岗位，按截止日期升序排列
      const { data, error } = await supabase
        .from('jobs')
        .select('*')
        .eq('year_tag', 2027)
        .eq('is_active', true)
        .not('deadline', 'is', null)
        .order('deadline', { ascending: true })
        .limit(100);

      if (error) {
        console.error('加载截止提醒失败:', error);
      } else {
        // 在客户端排序：即将截止的优先
        const sorted = (data || []).sort((a, b) => {
          const da = daysUntil(a.deadline) ?? 999;
          const db = daysUntil(b.deadline) ?? 999;
          return da - db;
        });
        setJobs(sorted);
      }
      setLoading(false);
    };

    fetchExpiringJobs();
  }, []);

  return (
    <div className="px-4 pt-4">
      <div className="flex justify-between items-center mb-3">
        <h1 className="text-xl font-bold text-gray-900 dark:text-gray-100">
          ⏰ 即将截止
        </h1>
      </div>
      <p className="text-xs text-gray-500 dark:text-gray-400 mb-4">
        按截止日期排序，优先显示最紧迫的岗位
      </p>

      {loading ? (
        <div>
          <JobCardSkeleton />
          <JobCardSkeleton />
          <JobCardSkeleton />
        </div>
      ) : jobs.length === 0 ? (
        <div className="text-center py-12 text-gray-400 dark:text-gray-500">
          <div className="text-5xl mb-3">📅</div>
          <p className="text-sm">暂无即将截止的岗位</p>
        </div>
      ) : (
        <div>
          {/* 紧急提醒 */}
          {jobs.filter((j) => {
            const d = daysUntil(j.deadline);
            return d !== null && d <= 3;
          }).length > 0 && (
            <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg p-3 mb-3">
              <p className="text-sm text-red-700 dark:text-red-200">
                ⚠️ 以下 <strong>{jobs.filter((j) => {
                  const d = daysUntil(j.deadline);
                  return d !== null && d <= 3;
                }).length}</strong> 个岗位将在 <strong>3天内</strong> 截止！
              </p>
            </div>
          )}

          {jobs.map((job) => (
            <JobCard key={job.id} job={job} />
          ))}
        </div>
      )}

      <div className="h-4" />
    </div>
  );
}
