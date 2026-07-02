-- ============================================================
-- 校园招聘信息聚合器 - 数据库初始化脚本
-- 在 Supabase SQL Editor 中执行此脚本
-- ============================================================

-- 启用 pg_trgm 扩展（用于模糊文本匹配）
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ============================================================
-- 1. 招聘信息表
-- ============================================================
CREATE TABLE IF NOT EXISTS jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dedup_key_l1    TEXT NOT NULL,
    title           TEXT NOT NULL,
    company         TEXT NOT NULL,
    location        TEXT,
    job_type        TEXT,
    description     TEXT,
    post_date       DATE,
    deadline        DATE,
    source_urls     TEXT[] NOT NULL DEFAULT '{}',
    source_systems  TEXT[] NOT NULL DEFAULT '{}',
    salary          TEXT,
    education_req   TEXT,
    raw_data        JSONB,
    first_seen_at   TIMESTAMPTZ DEFAULT NOW(),
    last_updated_at TIMESTAMPTZ DEFAULT NOW(),
    is_active       BOOLEAN DEFAULT TRUE,
    year_tag        INTEGER DEFAULT 2027
);

-- 唯一索引：L1 级别精确去重
CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_dedup_l1 ON jobs (dedup_key_l1);

-- 查询索引
CREATE INDEX IF NOT EXISTS idx_jobs_post_date ON jobs (post_date DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_deadline ON jobs (deadline) WHERE deadline IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs (company);
CREATE INDEX IF NOT EXISTS idx_jobs_year ON jobs (year_tag);
CREATE INDEX IF NOT EXISTS idx_jobs_active_date ON jobs (is_active, post_date DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs USING gin (source_systems);

-- 全文搜索索引
CREATE INDEX IF NOT EXISTS idx_jobs_search ON jobs
    USING gin (to_tsvector('simple', company || ' ' || title || ' ' || COALESCE(description, '')));

-- 模糊匹配索引（用于 L2/L3 去重）
CREATE INDEX IF NOT EXISTS idx_jobs_title_trgm ON jobs USING gin (title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_jobs_company_trgm ON jobs USING gin (company gin_trgm_ops);

-- ============================================================
-- 2. 用户过滤器表
-- ============================================================
CREATE TABLE IF NOT EXISTS user_filters (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_token      TEXT NOT NULL,
    keywords        TEXT[] NOT NULL DEFAULT '{}',
    exclude_keywords TEXT[] NOT NULL DEFAULT '{}',
    locations       TEXT[] NOT NULL DEFAULT '{}',
    push_enabled    BOOLEAN DEFAULT TRUE,
    wxpusher_uid    TEXT,
    push_subscription JSONB,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_filters_token ON user_filters (user_token);
CREATE INDEX IF NOT EXISTS idx_user_filters_wxpusher ON user_filters (wxpusher_uid) WHERE wxpusher_uid IS NOT NULL;

-- ============================================================
-- 3. PWA Web Push 订阅表
-- ============================================================
CREATE TABLE IF NOT EXISTS push_subscriptions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_token      TEXT NOT NULL,
    subscription    JSONB NOT NULL,
    browser_info    TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    last_used_at    TIMESTAMPTZ DEFAULT NOW(),
    is_active       BOOLEAN DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_push_subs_user ON push_subscriptions (user_token);
CREATE INDEX IF NOT EXISTS idx_push_subs_active ON push_subscriptions (is_active) WHERE is_active = TRUE;

-- ============================================================
-- 4. 每日统计表
-- ============================================================
CREATE TABLE IF NOT EXISTS daily_stats (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    date            DATE NOT NULL UNIQUE,
    new_jobs        INTEGER DEFAULT 0,
    sxu_count       INTEGER DEFAULT 0,
    tyut_count      INTEGER DEFAULT 0,
    dedup_skipped   INTEGER DEFAULT 0,
    scraped_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- 5. 推送日志表
-- ============================================================
CREATE TABLE IF NOT EXISTS push_log (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_token      TEXT NOT NULL,
    job_ids         UUID[] NOT NULL DEFAULT '{}',
    push_type       TEXT NOT NULL,
    channel         TEXT NOT NULL,
    sent_at         TIMESTAMPTZ DEFAULT NOW(),
    status          TEXT DEFAULT 'sent'
);

CREATE INDEX IF NOT EXISTS idx_push_log_sent ON push_log (sent_at DESC);
CREATE INDEX IF NOT EXISTS idx_push_log_user ON push_log (user_token);

-- ============================================================
-- 6. 行级安全策略（RLS）
-- ============================================================

-- jobs 表：允许匿名读取
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "允许所有人读取招聘信息" ON jobs
    FOR SELECT USING (true);

-- user_filters 表：用户只能读写自己的过滤器
ALTER TABLE user_filters ENABLE ROW LEVEL SECURITY;
CREATE POLICY "用户读取自己的过滤器" ON user_filters
    FOR SELECT USING (true);
CREATE POLICY "用户创建自己的过滤器" ON user_filters
    FOR INSERT WITH CHECK (true);
CREATE POLICY "用户更新自己的过滤器" ON user_filters
    FOR UPDATE USING (true);

-- push_subscriptions 表：同上
ALTER TABLE push_subscriptions ENABLE ROW LEVEL SECURITY;
CREATE POLICY "允许读取订阅" ON push_subscriptions
    FOR SELECT USING (true);
CREATE POLICY "允许创建订阅" ON push_subscriptions
    FOR INSERT WITH CHECK (true);
CREATE POLICY "允许删除自己的订阅" ON push_subscriptions
    FOR DELETE USING (true);
