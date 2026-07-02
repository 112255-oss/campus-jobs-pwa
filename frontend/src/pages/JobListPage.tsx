import { useRef, useCallback, useEffect } from 'react';
import { useJobs } from '../hooks/useJobs';
import JobCard from '../components/JobCard';
import SearchBar from '../components/SearchBar';
import { JobCardSkeleton } from '../components/Skeleton';

export default function JobListPage() {
  const { jobs, loading, hasMore, loadMore, refresh } = useJobs();
  const observerRef = useRef<IntersectionObserver | null>(null);

  // 无限滚动：监听底部元素
  const lastJobRef = useCallback(
    (node: HTMLDivElement | null) => {
      if (loading) return;
      if (observerRef.current) observerRef.current.disconnect();

      observerRef.current = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting && hasMore) {
          loadMore();
        }
      });

      if (node) observerRef.current.observe(node);
    },
    [loading, hasMore, loadMore]
  );

  return (
    <div>
      {/* 顶部标题栏 */}
      <div className="px-4 pt-2 pb-1">
        <div className="flex justify-between items-center">
          <h1 className="text-xl font-bold text-gray-900 dark:text-gray-100">
            2027 校园招聘
          </h1>
          <button
            onClick={refresh}
            className="text-sm text-primary-600 dark:text-primary-400 px-2 py-1"
          >
            刷新
          </button>
        </div>
        <p className="text-xs text-gray-500 dark:text-gray-400">
          山西大学 & 太原理工大学
        </p>
      </div>

      {/* 搜索栏 + 筛选 */}
      <SearchBar />

      {/* 岗位列表 */}
      <div className="px-4 mt-2">
        {jobs.length === 0 && !loading ? (
          <div className="text-center py-12 text-gray-400 dark:text-gray-500">
            <div className="text-5xl mb-3">📭</div>
            <p className="text-sm">暂无招聘信息</p>
            <p className="text-xs mt-1">
              2027 年招聘数据可能尚未发布，请耐心等待
            </p>
          </div>
        ) : (
          <>
            {jobs.map((job, index) => (
              <div
                key={job.id}
                ref={index === jobs.length - 1 ? lastJobRef : undefined}
              >
                <JobCard job={job} />
              </div>
            ))}

            {/* 加载更多指示器 */}
            {loading && (
              <div>
                <JobCardSkeleton />
                <JobCardSkeleton />
                <JobCardSkeleton />
              </div>
            )}

            {/* 到底提示 */}
            {!hasMore && jobs.length > 0 && (
              <div className="text-center py-6 text-xs text-gray-400 dark:text-gray-500">
                — 已加载全部 {jobs.length} 条招聘信息 —
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
