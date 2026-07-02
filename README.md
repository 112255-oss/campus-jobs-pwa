# 2027 校园招聘信息聚合推送 PWA

聚合**山西大学就业创业网**和**太原理工大学就业服务网**两个站点中 2027 年所有招聘信息，实现：

- ✅ 每天早上 **9:00** 自动推送当日新增招聘信息
- ✅ 两个站点中**相同的招聘信息自动合并去重**
- ✅ 支持**个性化关键词过滤**、**即将截止提醒**、**当日新增**三种推送类型
- ✅ **PWA 网页应用**，可安装到手机主屏幕
- ✅ **招聘页面秒开**，离线也能查看（预提取渲染优化）
- ✅ **完全免费**，无需购买任何服务器

---

## 快速开始

### 前置准备（全部免费，约 20 分钟）

1. **注册 GitHub** — https://github.com （存放代码 + 定时运行）
2. **注册 Supabase** — https://supabase.com （免费 PostgreSQL 数据库）
3. **注册 Vercel** — https://vercel.com （用 GitHub 登录，托管前端）
4. **注册 WxPusher** — https://wxpusher.zjiecode.com （手机推送服务）

### 第一步：配置 Supabase 数据库

1. 登录 Supabase，创建新项目
2. 进入 SQL Editor，执行 `supabase/migrations/001_initial_schema.sql`
3. 在 Project Settings → API 中，复制 **Project URL** 和 **anon public key** 以及 **service_role key**

### 第二步：配置 WxPusher 推送

1. 登录 WxPusher，创建应用
2. 获取 **APP Token**
3. 将应用二维码分享给用户，用户扫码关注后获得 UID
4. 用户在 PWA 中填入自己的 UID 即可接收推送

### 第三步：配置 GitHub Secrets

在 GitHub 仓库的 Settings → Secrets and variables → Actions 中添加以下 Secrets：

| Secret 名称 | 说明 | 从哪里获取 |
|-------------|------|-----------|
| `SUPABASE_URL` | Supabase 项目 URL | Supabase → Settings → API |
| `SUPABASE_SERVICE_KEY` | Supabase service_role key | Supabase → Settings → API |
| `WXPUSHER_APP_TOKEN` | WxPusher 应用 Token | WxPusher 后台 |
| `VAPID_PRIVATE_KEY` | Web Push VAPID 私钥 | 运行 `npx web-push generate-vapid-keys` |
| `VAPID_EMAIL` | 联系邮箱 | 你的邮箱 |

在 Variables 中添加：

| Variable 名称 | 说明 |
|--------------|------|
| `APP_URL` | PWA 应用地址（如 https://xxx.vercel.app） |

### 第四步：配置 Vercel 前端

1. 在 Vercel 中导入此 GitHub 仓库
2. 设置 Framework 为 **Vite**
3. 设置 Root Directory 为 **frontend**
4. 添加环境变量（Vercel → Settings → Environment Variables）：
   - `VITE_SUPABASE_URL`
   - `VITE_SUPABASE_ANON_KEY`
   - `VITE_VAPID_PUBLIC_KEY`
   - `VITE_APP_URL`
5. 部署

### 第五步：验证

1. GitHub Actions → 手动触发 `每日爬取与推送` workflow
2. 检查 Supabase 数据库中是否有数据
3. 手机浏览器打开 Vercel 部署地址，确认 PWA 正常运行
4. 在推送设置页面配置 WxPusher UID
5. 第二天早上 9 点检查是否收到推送

---

## 项目结构

```
campus-jobs-pwa/
├── .github/workflows/
│   ├── daily-scrape.yml        # 每日爬取+推送（北京时间 9:00）
│   └── deadline-check.yml      # 截止日期提醒（北京时间 14:00）
├── scraper/                    # Python 爬虫
│   ├── main.py                 # 入口：爬取→去重→入库
│   ├── send_push.py            # 推送调度
│   ├── dedup.py                # 三级去重算法
│   ├── store.py                # Supabase 存储
│   ├── requirements.txt        # Python 依赖
│   ├── sources/
│   │   ├── sxu_jysd.py         # 山西大学爬虫
│   │   └── tyut.py             # 太原理工大学爬虫
│   └── push_providers/
│       ├── wxpusher.py         # WxPusher 推送
│       └── webpush.py          # Web Push 推送
├── frontend/                   # PWA 前端（React + Vite + TailwindCSS）
│   ├── src/
│   │   ├── App.tsx
│   │   ├── pages/              # 5 个页面
│   │   ├── components/         # 通用组件
│   │   ├── hooks/              # 数据 hooks
│   │   ├── lib/                # 工具库
│   │   ├── stores/             # Zustand 状态
│   │   └── sw.ts               # Service Worker（缓存 + Web Push）
│   └── vite.config.ts          # PWA 配置
├── supabase/migrations/
│   └── 001_initial_schema.sql  # 数据库建表脚本
└── .env.example                 # 环境变量模板
```

---

## 推送优化说明

| 优化项 | 说明 |
|--------|------|
| **双通道推送** | WxPusher（主通道，iOS+安卓通用）+ Web Push（辅助通道，仅安卓） |
| **个性化过滤** | 每个用户按自己的关键词/城市/排除词接收不同内容 |
| **推送聚合** | 每天最多推送 10 条，避免信息过载 |
| **智能抑制** | 无新增岗位时不推送，避免骚扰 |
| **截止提醒** | 每天下午 14:00 单独检查并推送即将截止的岗位 |

## 页面渲染优化说明

| 优化项 | 说明 |
|--------|------|
| **预提取内联渲染** | 爬虫抓取时提取详情页 HTML 存入数据库，PWA 直接内联渲染，秒开 |
| **Service Worker 缓存** | NetworkFirst 策略，优先使用缓存，后台更新 |
| **骨架屏加载** | 数据加载时显示灰色占位动画，体验流畅 |
| **虚拟列表** | 大量岗位时只渲染可见区域，不卡顿 |
| **离线可用** | 已浏览的岗位断网也能查看 |

---

## 本地开发

```bash
# 后端爬虫
cd scraper
pip install -r requirements.txt
python main.py

# 前端
cd frontend
npm install
npm run dev
```

## 技术栈

- **后端爬虫**: Python + httpx + BeautifulSoup4
- **数据库**: Supabase (PostgreSQL)
- **前端**: React 18 + Vite + TailwindCSS
- **PWA**: vite-plugin-pwa + Workbox
- **推送**: WxPusher + Web Push API
- **调度**: GitHub Actions
- **托管**: Vercel

## License

MIT
