# Auto-Income Hub (`D:\auto-income-hub`)

基于 `agentusecases.ai` 模式搭建的 **全自动 AI Agent 实战案例收集 + 静态导航站 + 每日社媒文案生成流水线**（纯 Python 标准库实现，零第三方依赖、零模型 Token 消耗）。

## 目录结构

```text
D:\auto-income-hub\
├── scripts\
│   ├── fetch_cases.py     # 自动抓取 Hacker News & GitHub AI Agent 案例并分类去重
│   ├── build_site.py      # 生成 dist/index.html 静态站点与 output/daily_posts.md 日报文案
│   └── run_pipeline.py    # 串联抓取 + 建站 + 写入 logs/pipeline.log
├── data\
│   └── cases.json         # 持久化的去重案例库
├── dist\
│   └── index.html         # 可直接托管上线的暗黑风格交互式案例站
├── output\
│   └── daily_posts.md     # 每日小红书 / X / 公众号可直接发布的文案草稿
├── logs\
│   └── pipeline.log       # 每次定时运行的日志记录
└── run_daily.bat          # Windows 一键运行 / 任务计划程序入口
```

## 本地运行与定时自动化

- **PyCharm 打开**：直接打开 `D:\auto-income-hub` 即可编辑与调试。
- **手动运行一次**：
  ```powershell
  python D:\auto-income-hub\scripts\run_pipeline.py
  ```
- **Windows 每天自动运行（任务计划程序）**：
  在 PowerShell 执行以下命令，每天早上 09:00 自动跑一次（或用图形界面绑定 `D:\auto-income-hub\run_daily.bat`）：
  ```powershell
  schtasks /create /tn "AutoIncomeHubDaily" /tr "D:\auto-income-hub\run_daily.bat" /sc daily /st 09:00 /f
  ```

## 免费上线部署（0 服务器成本）

只需将 `D:\auto-income-hub\dist\` 目录部署到以下任意免费静态托管平台：
1. **Cloudflare Pages**（推荐，国内访问较快、无限带宽）：登录 Cloudflare Dashboard -> Workers & Pages -> Create -> Direct Upload 上传 `dist` 文件夹（或绑定 GitHub 仓库自动部署）。
2. **Vercel / Netlify**：拖入 `dist` 文件夹即可获得公网 HTTPS 域名。

## 变现接入清单（需要你提供账号/链接的位置）

1. **工具返佣（Affiliate）**：编辑 `scripts/build_site.py` 中的 `AFFILIATE_PICKS` 列表，将 `#affiliate-*` 替换为你的真实返佣链接（如 n8n / Make / 代理服务 / SaaS 联盟计划）。
2. **首页赞助广告位（Sponsor Slot）**：在 `scripts/build_site.py` 的 `.sponsor-banner` 区块替换你的联系方式或收款/购买链接（参考 `agentusecases.ai` 按周出售）。
3. **代做/定制服务引流（Custom Service CTA）**：将 `#custom-service` 中的 `mailto:contact@example.com` 替换为你的真实邮箱、微信二维码页或飞书表单链接。
4. **每日发文变现**：复制 `output/daily_posts.md` 中的小红书 / X / 公众号草稿定时发布，引流到站点或承接自动化脚本外包单。
