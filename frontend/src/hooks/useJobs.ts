import { useState, useEffect, useCallback } from 'react';
import { supabase } from '../lib/supabase';
import { PAGE_SIZE } from '../lib/constants';
import { useAppStore } from '../stores/appStore';

export interface Job {
  id: string;
  dedup_key_l1: string;
  title: string;
  company: string;
  location: string | null;
  job_type: string | null;
  description: string | null;
  post_date: string | null;
  deadline: string | null;
  source_urls: string[];
  source_systems: string[];
  salary: string | null;
  education_req: string | null;
  first_seen_at: string;
  last_updated_at: string;
  is_active: boolean;
  year_tag: number;
}

export function useJobs() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [hasMore, setHasMore] = useState(true);
  const [page, setPage] = useState(0);

  const sourceFilter = useAppStore((s) => s.sourceFilter);
  const searchQuery = useAppStore((s) => s.searchQuery);

  // 重置并重新加载
  const refresh = useCallback(() => {
    setJobs([]);
    setPage(0);
    setHasMore(true);
    setLoading(true);
  }, []);

  // 加载数据
  const loadMore = useCallback(async () => {
    setLoading(true);

    let query = supabase
      .from('jobs')
      .select('*')
      .eq('year_tag', 2027)
      .eq('is_active', true)
      .order('post_date', { ascending: false })
      .order('first_seen_at', { ascending: false })
      .range(page * PAGE_SIZE, (page + 1) * PAGE_SIZE - 1);

    // 来源筛选
    if (sourceFilter !== 'all') {
      query = query.contains('source_systems', [sourceFilter]);
    }

    // 搜索
    if (searchQuery) {
      query = query.or(
        `title.ilike.%${searchQuery}%,company.ilike.%${searchQuery}%`
      );
    }

    const { data, error } = await query;

    if (error) {
      console.error('加载岗位失败:', error);
      setLoading(false);
      return;
    }

    const newJobs = data || [];
    if (newJobs.length < PAGE_SIZE) {
      setHasMore(false);
    }

    setJobs((prev) => (page === 0 ? newJobs : [...prev, ...newJobs]));
    setPage((prev) => prev + 1);
    setLoading(false);
  }, [page, sourceFilter, searchQuery]);

  // 筛选条件变化时重新加载
  useEffect(() => {
    refresh();
  }, [sourceFilter, searchQuery]);

  // page 变化时加载
  useEffect(() => {
    if (page === 0 && !loading) {
      loadMore();
    }
  }, [page]);

  // 初始加载
  useEffect(() => {
    if (page === 0 && jobs.length === 0 && loading) {
      loadMore();
    }
  }, []);

  return { jobs, loading, hasMore, loadMore, refresh };
}

export function useJob(id: string | undefined) {
  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) {
      setLoading(false);
      return;
    }

    const fetchJob = async () => {
      const { data, error } = await supabase
        .from('jobs')
        .select('*')
        .eq('id', id)
        .single();

      if (error) {
        console.error('加载详情失败:', error);
      } else {
        setJob(data);
      }
      setLoading(false);
    };

    fetchJob();
  }, [id]);

  return { job, loading };
}
