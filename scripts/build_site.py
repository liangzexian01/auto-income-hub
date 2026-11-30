"""Build the static Agent Use-Case Directory site and daily social post drafts."""

from __future__ import annotations

import html
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "cases.json"
CONFIG_FILE = BASE_DIR / "config" / "monetization.json"
DIST_HTML = BASE_DIR / "dist" / "index.html"
POSTER_HTML = BASE_DIR / "dist" / "daily_poster.html"
POSTS_FILE = BASE_DIR / "output" / "daily_posts.md"

DEFAULT_MONETIZATION: dict[str, Any] = {
    "site_title": "Auto-Income Hub | AI Agent 实战赚钱案例库",
    "site_url": "[Insert Your Deployed URL]",
    "sponsor": {
        "badge": "Sponsor Slot Available / 首页赞助位招租",
        "text": "面向 AI 开发者与自动化从业者精准曝光（参考定价：¥999/周 或 $149/周）",
        "cta_text": "投放赞助 / 联系合作",
        "cta_url": "#custom-service",
    },
    "custom_service": {
        "title": "需要定制自动化脚本 / AI Agent 获客流水线？",
        "desc": "支持网页爬虫、数据清洗、飞书/Webhook 通知、自动外联与独立站部署，最快 24 小时交付可用版本。",
        "cta_text": "预约 1v1 需求沟通",
        "cta_url": "mailto:contact@example.com?subject=Automation%20Custom%20Request",
    },
    "affiliate_picks": [
        {
            "name": "Make / n8n Cloud Automation",
            "tag": "Workflow Engine",
            "desc": "Zero-code & hybrid webhook workflows for lead scraping, CRM sync, and auto-reporting.",
            "cta": "Replace with your Affiliate URL",
            "url": "#affiliate-n8n",
        },
        {
            "name": "Cloudflare Pages + Workers",
            "tag": "Free Edge Hosting",
            "desc": "Deploy static AI directories & serverless API proxies at $0 base cost with global CDN.",
            "cta": "Replace with your Referral URL",
            "url": "#affiliate-cloudflare",
        },
        {
            "name": "Scrape / Proxy Infrastructure",
            "tag": "Data Pipeline",
            "desc": "Residential proxies & headless browser APIs for reliable daily market intelligence.",
            "cta": "Replace with your Affiliate URL",
            "url": "#affiliate-proxy",
        },
    ],
}


def load_monetization() -> dict[str, Any]:
    """Load monetization config from config/monetization.json with safe fallbacks."""
    cfg = dict(DEFAULT_MONETIZATION)
    if not CONFIG_FILE.exists():
        return cfg
    try:
        loaded = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            for key in ("site_title", "site_url", "wechat_id", "pay_qr_path", "sponsor", "custom_service", "affiliate_picks"):
                if key in loaded and loaded[key]:
                    cfg[key] = loaded[key]
    except (json.JSONDecodeError, OSError):
        pass
    return cfg


def load_cases() -> tuple[list[dict[str, Any]], str]:
    """Read cases and timestamp from data/cases.json."""
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Missing data file: {DATA_FILE}. Run fetch_cases.py first.")
    raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    cases = raw.get("cases", [])
    updated_at = raw.get("updated_at") or datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    return cases, updated_at


def render_card(case: dict[str, Any]) -> str:
    """Render a single case card with strict HTML escaping."""
    title = html.escape(str(case.get("title", "Untitled")))
    url = html.escape(str(case.get("url", "#")), quote=True)
    source = html.escape(str(case.get("source", "Web")))
    category = html.escape(str(case.get("category", "General")))
    score_label = html.escape(str(case.get("score_label") or f"{case.get('score', 0)}"))
    summary = html.escape(str(case.get("summary", "")))
    search_blob = html.escape(f"{case.get('title', '')} {case.get('summary', '')} {case.get('category', '')} {case.get('source', '')}".lower(), quote=True)
    source_cls = "badge-gh" if case.get("source") == "GitHub" else "badge-hn"

    return f"""
      <article class="card" data-category="{category}" data-search="{search_blob}">
        <div class="card-top">
          <span class="badge {source_cls}">{source}</span>
          <span class="badge badge-cat">{category}</span>
          <span class="score">{score_label}</span>
        </div>
        <h3 class="card-title"><a href="{url}" target="_blank" rel="noopener noreferrer">{title}</a></h3>
        <p class="card-summary">{summary}</p>
        <div class="card-footer">
          <a class="visit-link" href="{url}" target="_blank" rel="noopener noreferrer">查看原项目 / 案例 &rarr;</a>
        </div>
      </article>"""


def build_html(cases: list[dict[str, Any]], updated_at: str, cfg: dict[str, Any]) -> str:
    """Build complete self-contained HTML for dist/index.html."""
    cat_counts = Counter(str(c.get("category", "General")) for c in cases)
    ordered_cats = ["Sales & Marketing", "Work & Operations", "DevOps & Coding", "Money & Finance", "General"]
    filter_buttons = ['<button class="filter-btn active" data-filter="ALL">全部 ({})</button>'.format(len(cases))]
    for cat in ordered_cats:
        count = cat_counts.get(cat, 0)
        if count > 0:
            safe_cat = html.escape(cat, quote=True)
            filter_buttons.append(f'<button class="filter-btn" data-filter="{safe_cat}">{html.escape(cat)} ({count})</button>')

    cards_html = "\n".join(render_card(c) for c in cases) if cases else '<p class="empty">暂无案例数据，请先运行抓取脚本。</p>'

    affiliate_picks = cfg.get("affiliate_picks") or DEFAULT_MONETIZATION["affiliate_picks"]
    affiliates_html = "\n".join(
        f"""
        <a class="aff-card" href="{html.escape(str(item.get('url', '#')), quote=True)}" target="_blank" rel="noopener noreferrer">
          <div class="aff-tag">{html.escape(str(item.get('tag', '')))}</div>
          <div class="aff-name">{html.escape(str(item.get('name', '')))}</div>
          <p class="aff-desc">{html.escape(str(item.get('desc', '')))}</p>
          <span class="aff-cta">{html.escape(str(item.get('cta', '查看详情')))} &rarr;</span>
        </a>"""
        for item in affiliate_picks
    )

    sponsor = cfg.get("sponsor") or DEFAULT_MONETIZATION["sponsor"]
    custom_svc = cfg.get("custom_service") or DEFAULT_MONETIZATION["custom_service"]
    safe_site_title = html.escape(str(cfg.get("site_title", DEFAULT_MONETIZATION["site_title"])))
    safe_sponsor_badge = html.escape(str(sponsor.get("badge", "")))
    safe_sponsor_text = html.escape(str(sponsor.get("text", "")))
    safe_sponsor_cta_text = html.escape(str(sponsor.get("cta_text", "")))
    safe_sponsor_cta_url = html.escape(str(sponsor.get("cta_url", "#custom-service")), quote=True)
    safe_svc_title = html.escape(str(custom_svc.get("title", "")))
    safe_svc_desc = html.escape(str(custom_svc.get("desc", "")))
    safe_svc_cta_text = html.escape(str(custom_svc.get("cta_text", "")))
    safe_svc_cta_url = html.escape(str(custom_svc.get("cta_url", "#")), quote=True)
    safe_wechat_id = html.escape(str(cfg.get("wechat_id", "l727283uhdikjvwiih6")))
    safe_qr_path = html.escape(str(cfg.get("pay_qr_path", "./wechat-pay.jpg")), quote=True)

    safe_updated = html.escape(updated_at)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_site_title}</title>
  <style>
    :root {{
      --bg: #0b0f17;
      --panel: #121826;
      --panel-hover: #182032;
      --border: #232d42;
      --text: #e6edf7;
      --muted: #93a1b8;
      --accent: #38bdf8;
      --accent-2: #a855f7;
      --green: #22c55e;
      --amber: #f59e0b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
      background: radial-gradient(circle at top, #131b2e 0%, var(--bg) 55%);
      color: var(--text);
      line-height: 1.55;
    }}
    a {{ color: inherit; text-decoration: none; }}
    .container {{ max-width: 1180px; margin: 0 auto; padding: 24px 20px 64px; }}
    .sponsor-banner {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 12px 18px;
      border-radius: 12px;
      background: linear-gradient(90deg, rgba(56,189,248,0.14), rgba(168,85,247,0.14));
      border: 1px solid rgba(56,189,248,0.35);
      margin-bottom: 24px;
      font-size: 14px;
    }}
    .sponsor-pill {{
      background: rgba(245,158,11,0.18);
      color: #fcd34d;
      border: 1px solid rgba(245,158,11,0.4);
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      margin-right: 8px;
    }}
    .sponsor-cta {{
      background: var(--accent);
      color: #06101c;
      font-weight: 700;
      padding: 7px 14px;
      border-radius: 8px;
      font-size: 13px;
    }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      margin-bottom: 24px;
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: clamp(26px, 4vw, 38px);
      letter-spacing: -0.02em;
    }}
    .subtitle {{ color: var(--muted); margin: 0; font-size: 15px; }}
    .stats-box {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .stat-chip {{
      background: var(--panel);
      border: 1px solid var(--border);
      padding: 8px 14px;
      border-radius: 10px;
      font-size: 13px;
      color: var(--muted);
    }}
    .stat-chip strong {{ color: var(--text); }}
    .controls {{
      display: flex;
      flex-direction: column;
      gap: 14px;
      margin-bottom: 24px;
    }}
    .search-input {{
      width: 100%;
      padding: 13px 16px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--panel);
      color: var(--text);
      font-size: 15px;
      outline: none;
    }}
    .search-input:focus {{ border-color: var(--accent); }}
    .filters {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .filter-btn {{
      background: var(--panel);
      color: var(--muted);
      border: 1px solid var(--border);
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 13px;
      cursor: pointer;
      transition: all 0.15s ease;
    }}
    .filter-btn:hover {{ color: var(--text); border-color: #3a4a6b; }}
    .filter-btn.active {{
      background: var(--accent);
      color: #06101c;
      border-color: var(--accent);
      font-weight: 700;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 16px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      transition: transform 0.15s ease, border-color 0.15s ease, background 0.15s ease;
    }}
    .card:hover {{
      transform: translateY(-2px);
      border-color: #3a4f75;
      background: var(--panel-hover);
    }}
    .card.hidden {{ display: none; }}
    .card-top {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      font-size: 12px;
    }}
    .badge {{
      padding: 3px 9px;
      border-radius: 999px;
      font-weight: 600;
    }}
    .badge-hn {{ background: rgba(245,158,11,0.16); color: #fbbf24; }}
    .badge-gh {{ background: rgba(56,189,248,0.16); color: #7dd3fc; }}
    .badge-cat {{ background: rgba(168,85,247,0.16); color: #d8b4fe; }}
    .score {{ margin-left: auto; color: var(--green); font-weight: 700; }}
    .card-title {{ margin: 2px 0 0; font-size: 17px; line-height: 1.35; }}
    .card-title a:hover {{ color: var(--accent); }}
    .card-summary {{ margin: 0; color: var(--muted); font-size: 14px; flex: 1; }}
    .card-footer {{ padding-top: 6px; border-top: 1px solid rgba(35,45,66,0.7); }}
    .visit-link {{ font-size: 13px; color: var(--accent); font-weight: 600; }}
    .section-block {{ margin-top: 44px; }}
    .section-title {{ font-size: 20px; margin: 0 0 14px; }}
    .aff-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
    }}
    .aff-card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .aff-card:hover {{ border-color: var(--accent); }}
    .aff-tag {{ font-size: 12px; color: var(--amber); font-weight: 700; }}
    .aff-name {{ font-size: 16px; font-weight: 700; }}
    .aff-desc {{ margin: 0; font-size: 13px; color: var(--muted); flex: 1; }}
    .aff-cta {{ font-size: 13px; color: var(--accent); font-weight: 600; }}
    .service-cta {{
      margin-top: 32px;
      padding: 24px;
      border-radius: 16px;
      background: linear-gradient(135deg, #131c31, #19162e);
      border: 1px solid #2e3a59;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }}
    .service-cta h2 {{ margin: 0 0 6px; font-size: 20px; }}
    .service-cta p {{ margin: 0; color: var(--muted); font-size: 14px; }}
    .service-btn {{
      background: var(--green);
      color: #05140b;
      font-weight: 700;
      padding: 11px 18px;
      border-radius: 10px;
      font-size: 14px;
    }}
    .empty-state {{ display: none; text-align: center; color: var(--muted); padding: 36px 0; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="sponsor-banner" id="sponsor-slot">
      <div>
        <span class="sponsor-pill">{safe_sponsor_badge}</span>
        <span>{safe_sponsor_text}</span>
      </div>
      <a class="sponsor-cta" href="{safe_sponsor_cta_url}">{safe_sponsor_cta_text}</a>
    </div>

    <header>
      <div>
        <h1>Auto-Income Hub</h1>
        <p class="subtitle">全自动采集全球高价值 AI Agent 实战工作流与开源自动化项目</p>
      </div>
      <div class="stats-box">
        <div class="stat-chip">已收录案例：<strong id="total-count">{len(cases)}</strong></div>
        <div class="stat-chip">最近更新：<strong>{safe_updated}</strong></div>
      </div>
    </header>

    <section class="controls">
      <input id="search-box" class="search-input" type="search" placeholder="搜索关键词（如：outreach, scraping, github, mcp, workflow...）" />
      <div class="filters" id="filter-bar">
        {"".join(filter_buttons)}
      </div>
    </section>

    <section class="grid" id="cases-grid">
      {cards_html}
    </section>
    <div id="empty-state" class="empty-state">没有匹配当前筛选条件的案例，请尝试清空搜索词或切换分类。</div>

    <section class="section-block" id="pricing-tiers">
      <h2 class="section-title">标准化自动化代做套餐（明码标价 · 24h 交付）</h2>
      <div class="aff-grid">
        <a class="aff-card" href="#pay-modal">
          <div class="aff-tag">入门效率版 · ¥299</div>
          <div class="aff-name">单任务爬虫 / 数据清洗脚本</div>
          <p class="aff-desc">指定网站抓取、Excel/PDF 批量处理、定时导出 CSV/JSON，附完整源码与运行脚本。</p>
          <span class="aff-cta">扫码下单（备注：基础版） &rarr;</span>
        </a>
        <a class="aff-card" href="#pay-modal" style="border-color:rgba(56,189,248,0.5);">
          <div class="aff-tag">热门实战版 · ¥599</div>
          <div class="aff-name">全自动监控 + 飞书/Webhook 推送</div>
          <p class="aff-desc">7x24 小时竞品/热点/价格监控，异常自动推送到飞书/企微/邮箱，含 GitHub Actions 部署。</p>
          <span class="aff-cta">扫码下单（备注：监控版） &rarr;</span>
        </a>
        <a class="aff-card" href="#pay-modal">
          <div class="aff-tag">商业获客版 · ¥1299</div>
          <div class="aff-name">AI Agent 获客与内容矩阵流水线</div>
          <p class="aff-desc">多源采集 + AI 自动改写摘要 + 静态站/日报自动生成 + 1v1 定制部署调试。</p>
          <span class="aff-cta">扫码下单（备注：获客版） &rarr;</span>
        </a>
      </div>
    </section>

    <section class="section-block" id="affiliate-picks">
      <h2 class="section-title">效率工具推荐（Affiliate Tool Picks）</h2>
      <div class="aff-grid">
        {affiliates_html}
      </div>
    </section>

    <section class="service-cta" id="custom-service">
      <div>
        <h2>{safe_svc_title}</h2>
        <p>{safe_svc_desc}</p>
      </div>
      <a class="service-btn" href="{safe_svc_cta_url}">{safe_svc_cta_text}</a>
    </section>
  </div>

  <div id="pay-modal" style="display:none;position:fixed;inset:0;background:rgba(5,8,15,0.82);z-index:999;align-items:center;justify-content:center;padding:20px;">
    <div style="background:#121826;border:1px solid #2e3a59;border-radius:16px;max-width:380px;width:100%;padding:22px;text-align:center;position:relative;">
      <button id="close-pay-modal" type="button" style="position:absolute;top:12px;right:14px;background:transparent;border:none;color:#93a1b8;font-size:20px;cursor:pointer;">&times;</button>
      <h3 style="margin:0 0 8px;font-size:18px;">微信扫码下单 / 1v1 定制沟通</h3>
      <p style="margin:0 0 14px;font-size:13px;color:#93a1b8;">付款后请添加微信并发送付款截图，确认收款后立即安排交付。</p>
      <img src="{safe_qr_path}" alt="微信收款码" style="width:220px;max-width:100%;border-radius:12px;border:1px solid #232d42;background:#fff;" />
      <div style="margin-top:14px;padding:10px;border-radius:10px;background:#0b0f17;border:1px solid #232d42;font-size:13px;">
        微信号：<strong id="wechat-id-text">{safe_wechat_id}</strong>
        <button id="copy-wechat-btn" type="button" style="margin-left:8px;background:#38bdf8;color:#06101c;border:none;border-radius:6px;padding:4px 10px;font-weight:700;cursor:pointer;">复制</button>
      </div>
    </div>
  </div>

  <script>
    (function () {{
      const searchBox = document.getElementById("search-box");
      const filterBar = document.getElementById("filter-bar");
      const cards = Array.from(document.querySelectorAll("#cases-grid .card"));
      const emptyState = document.getElementById("empty-state");
      let activeCategory = "ALL";

      function applyFilter() {{
        const q = (searchBox.value || "").trim().toLowerCase();
        let visible = 0;
        for (const card of cards) {{
          const cat = card.getAttribute("data-category") || "";
          const hay = card.getAttribute("data-search") || "";
          const matchCat = activeCategory === "ALL" || cat === activeCategory;
          const matchQuery = !q || hay.includes(q);
          if (matchCat && matchQuery) {{
            card.classList.remove("hidden");
            visible += 1;
          }} else {{
            card.classList.add("hidden");
          }}
        }}
        emptyState.style.display = visible === 0 ? "block" : "none";
      }}

      searchBox.addEventListener("input", applyFilter);
      filterBar.addEventListener("click", function (e) {{
        const btn = e.target.closest(".filter-btn");
        if (!btn) return;
        filterBar.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeCategory = btn.getAttribute("data-filter") || "ALL";
        applyFilter();
      }});

      const payModal = document.getElementById("pay-modal");
      const closePayModal = document.getElementById("close-pay-modal");
      const copyWechatBtn = document.getElementById("copy-wechat-btn");
      const wechatIdText = document.getElementById("wechat-id-text");
      document.querySelectorAll('a[href="#pay-modal"]').forEach((el) => {{
        el.addEventListener("click", function (e) {{
          e.preventDefault();
          payModal.style.display = "flex";
        }});
      }});
      if (closePayModal) {{
        closePayModal.addEventListener("click", () => {{ payModal.style.display = "none"; }});
      }}
      if (payModal) {{
        payModal.addEventListener("click", (e) => {{ if (e.target === payModal) payModal.style.display = "none"; }});
      }}
      if (copyWechatBtn && wechatIdText) {{
        copyWechatBtn.addEventListener("click", () => {{
          navigator.clipboard.writeText(wechatIdText.textContent || "").then(() => {{
            copyWechatBtn.textContent = "已复制";
            setTimeout(() => {{ copyWechatBtn.textContent = "复制"; }}, 1800);
          }});
        }});
      }}
    }})();
  </script>
</body>
</html>
"""


def build_daily_posts(cases: list[dict[str, Any]], updated_at: str, cfg: dict[str, Any]) -> str:
    """Generate ready-to-publish Xiaohongshu / WeChat / X drafts from top 3 cases."""
    top3 = cases[:3]
    site_url = str(cfg.get("site_url") or "[Insert Your Deployed URL]")
    lines: list[str] = [
        f"# 每日 AI Agent 赚钱案例精选（生成时间：{updated_at}）",
        "",
        "说明：以下内容由 `build_site.py` 根据当日抓取的最高热度项目自动生成，可直接复制微调后发布。",
        "",
        "---",
        "",
        "## 1. 小红书图文文案（偏搞钱/效率痛点）",
        "",
        "**标题备选**：",
        "- 别再手动搬砖了！今天全网爆火的 3 个 AI 自动干活神器",
        "- 别人用 AI Agent 日夜自动跑流程，这 3 个开源项目建议直接收藏",
        "",
        "**正文**：",
        "最近整理全球自动化案例库时，发现这 3 个工具/讨论热度飙升，非常适合用来提效或接单交付：",
        "",
    ]
    for idx, c in enumerate(top3, start=1):
        lines.append(f"{idx}. **{c['title']}**（{c['source']} · {c['score_label']} · {c['category']}）")
        lines.append(f"   - 亮点：{c['summary']}")
        lines.append(f"   - 链接：{c['url']}")
    lines.extend(
        [
            "",
            "想看更多每日更新的 AI 自动化实战案例，或者需要代做爬虫/数据清洗/自动工作流，评论区扣【自动化】。",
            "#AI工具 #AI自动化 #副业搞钱 #效率神器 #AIAgent",
            "",
            "---",
            "",
            "## 2. X (Twitter) Thread 草稿（英文出海版）",
            "",
            "1/ Today's top 3 AI Agent & automation workflows I just tracked for my directory:",
            "",
        ]
    )
    for idx, c in enumerate(top3, start=1):
        lines.append(f"{idx + 1}/ **{c['title']}** ({c['score_label']} on {c['source']})")
        lines.append(f"{c['summary']}")
        lines.append(f"Link: {c['url']}")
        lines.append("")
    lines.extend(
        [
            f"{len(top3) + 2}/ Full searchable directory updated daily -> {site_url}",
            "",
            "---",
            "",
            "## 3. 公众号 / 飞书群日报摘要",
            "",
            f"今日共归档 **{len(cases)}** 条 AI Agent 案例，重点关注以下 3 个高热度方向：",
            "",
        ]
    )
    for idx, c in enumerate(top3, start=1):
        lines.append(f"- **[{c['category']}] {c['title']}**（{c['score_label']}）：{c['summary']}（{c['url']}）")
    lines.append("")
    return "\n".join(lines)


def build_daily_poster(cases: list[dict[str, Any]], updated_at: str, cfg: dict[str, Any]) -> str:
    """Generate a 3:4 Xiaohongshu-ready HTML poster for today's top 3 cases."""
    top3 = cases[:3]
    site_url = html.escape(str(cfg.get("site_url") or "https://liangzexian01.github.io/auto-income-hub/"))
    wechat_id = html.escape(str(cfg.get("wechat_id") or "l727283uhdikjvwiih6"))
    items_html = "\n".join(
        f"""
        <div style="background:#151d2e;border:1px solid #26334d;border-radius:14px;padding:16px;margin-bottom:14px;">
          <div style="font-size:12px;color:#38bdf8;font-weight:700;margin-bottom:4px;">TOP {idx} · {html.escape(str(c.get('source', '')))} · {html.escape(str(c.get('score_label', '')))}</div>
          <div style="font-size:17px;font-weight:700;color:#f1f5f9;margin-bottom:6px;">{html.escape(str(c.get('title', '')))}</div>
          <div style="font-size:13px;color:#94a3b8;line-height:1.5;">{html.escape(str(c.get('summary', '')))}</div>
        </div>"""
        for idx, c in enumerate(top3, start=1)
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>今日 AI Agent 搞钱案例海报</title>
</head>
<body style="margin:0;background:#070b12;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif;display:flex;justify-content:center;padding:24px;">
  <div style="width:450px;background:linear-gradient(160deg,#0f172a,#1e1b4b);border:1px solid #334155;border-radius:22px;padding:28px;color:#f8fafc;box-shadow:0 20px 50px rgba(0,0,0,0.5);">
    <div style="display:inline-block;background:rgba(56,189,248,0.18);color:#38bdf8;padding:4px 12px;border-radius:999px;font-size:12px;font-weight:700;margin-bottom:12px;">每日 AI 自动化精选 · {html.escape(updated_at[:10])}</div>
    <h1 style="margin:0 0 8px;font-size:24px;line-height:1.3;">今天全网最火的 3 个 AI 自动干活项目</h1>
    <p style="margin:0 0 18px;font-size:13px;color:#94a3b8;">别再手动搬砖，直接抄作业或接单交付</p>
    {items_html}
    <div style="margin-top:16px;padding-top:14px;border-top:1px dashed #334155;font-size:12px;color:#cbd5e1;display:flex;justify-content:space-between;align-items:center;">
      <div>完整案例库：{site_url}</div>
      <div>定制微信：{wechat_id}</div>
    </div>
  </div>
</body>
</html>
"""


def build_all() -> dict[str, Any]:
    """Generate dist/index.html, dist/daily_poster.html, and output/daily_posts.md."""
    cases, updated_at = load_cases()
    cfg = load_monetization()
    DIST_HTML.parent.mkdir(parents=True, exist_ok=True)
    POSTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    html_content = build_html(cases, updated_at, cfg)
    DIST_HTML.write_text(html_content, encoding="utf-8")

    poster_content = build_daily_poster(cases, updated_at, cfg)
    POSTER_HTML.write_text(poster_content, encoding="utf-8")

    posts_content = build_daily_posts(cases, updated_at, cfg)
    POSTS_FILE.write_text(posts_content, encoding="utf-8")

    return {
        "cases_count": len(cases),
        "updated_at": updated_at,
        "html_path": str(DIST_HTML),
        "poster_path": str(POSTER_HTML),
        "posts_path": str(POSTS_FILE),
    }


if __name__ == "__main__":
    summary = build_all()
    print(
        f"[build_site] built {summary['cases_count']} cases -> "
        f"{summary['html_path']} & {summary['posts_path']}"
    )
