# flclashrule

FlClash / mihomo（Clash.Meta）分流规则文件仓库。

主配置只负责策略组与匹配顺序，具体规则全部通过 `rule-providers` 以规则文件形式引用，便于版本管理与随时热更新。

## 规则文件一览（`rules/`）

| 文件 | 行为 | 内容 | 建议策略组 |
| --- | --- | --- | --- |
| `MyDriect.yaml` | domain | 自定义直连白名单（手工维护，优先级最高）：自有域名、Cloudflare、Google 中国接口、GitHub 加速镜像（gh-proxy / ghproxy 等）、国内 CDN 等 | `DIRECT` |
| `MyProxy.yaml` | domain | 自定义代理白名单（手工维护） | `proxy` |
| `ads.yaml` | domain | 通用广告 / 追踪域名兜底（MetaCubeX `category-ads-all`，916 条） | `广告`（默认 REJECT） |
| `ads-fanqie.yaml` | classical | 番茄小说 / 字节系广告专项（由 `adrules/fanqie.txt` 转换） | `广告` |
| `ads-big.yaml`（主配置直接引用） | domain | 主配置另引用的**完整版广告大列表**：`217heidai/adblockfilters` 的 `adblockmihomo.yaml`（约 28 万条，聚合 AdGuard / EasyList / OISD / StevenBlack 等，每 8 小时更新），不走本仓库 | `广告` |
| `ai.yaml` | domain | 海外 AI 服务全集：对话大模型（OpenAI/Anthropic/Gemini/Grok/Perplexity/Mistral 等）/ AI 编程（Cursor/Windsurf/Copilot/Devin 等）/ 图像（Midjourney/Flux/Ideogram 等）/ 视频（Runway/Pika/HeyGen 等）/ 音频（ElevenLabs/Suno 等）/ 学术 / 智能体 / 模型 API，共 600+ 域名 | `AI` |
| `ai-cn.yaml` | domain | 国内 AI 服务：DeepSeek / 豆包 / 通义 / 元宝 / Kimi / 智谱 / MiniMax / 可灵 / Trae 等（MetaCubeX `category-ai-cn`） | `DIRECT` |
| `google.yaml` | domain | Google 全系 | `Google` |
| `google-cn.yaml` | domain | Google 中国大陆可直连域名 | `DIRECT` |
| `youtube.yaml` | domain | YouTube | `YouTube` |
| `telegram.yaml` | classical | Telegram 域名 + 官方 IP 段 | `Telegram` |
| `twitter.yaml` | domain | X / Twitter | `Twitter` |
| `social-media.yaml` | domain | 海外社交：Facebook / Instagram / WhatsApp / TikTok / Reddit / Discord / LinkedIn 等 | `社交媒体` |
| `social-cn.yaml` | domain | 国内社交（抖音 / 小红书 / 微博）：全部直连（CDN 在 `MyDriect.yaml` 直连） | `DIRECT` |
| `streaming.yaml` | domain | Netflix / Disney+ / HBO / Prime Video / Spotify / Twitch 等 | `流媒体` |
| `games.yaml` | domain | Steam / Epic / EA / Ubisoft / Blizzard / PS / Xbox / Switch / Riot 等 | `游戏平台` |
| `microsoft.yaml` | domain | Microsoft 基础服务：Windows / Office / Teams / Bing / 账户登录等（Copilot 等 AI 由 `ai.yaml` 先命中走 `AI`） | `DIRECT` |
| `microsoft-cn.yaml` | domain | Microsoft 中国大陆域名 | `DIRECT` |
| `onedrive.yaml` | domain | OneDrive / SharePoint（实测 onedrive.live.com / 1drv.com 国内被重置，保留走 `OneDrive` 组） | `OneDrive` |
| `apple.yaml` | domain | Apple 服务 | `Apple` |
| `apple-cn.yaml` | domain | Apple 中国大陆域名 | `DIRECT` |
| `developer.yaml` | domain | GitHub / GitLab / npm / PyPI / Docker / 文档站等 | `开发者` |
| `finance.yaml` | domain | PayPal / Stripe / Binance / Coinbase / Wise 等 | `支付金融` |

## 在 FlClash 中引用

国内建议走 GitHub 加速镜像（格式：`https://v6.gh-proxy.org/<原始 GitHub 地址>`）：

```yaml
rule-providers:
  ai:
    type: http
    behavior: domain
    format: yaml
    url: "https://v6.gh-proxy.org/https://raw.githubusercontent.com/t3nc/flclashrule/main/rules/ai.yaml"
    path: ./rule_providers/ai.yaml
    interval: 86400
```

原始地址（海外 / 直连环境）：

```
https://raw.githubusercontent.com/t3nc/flclashrule/main/rules/ai.yaml
```

> `telegram.yaml`、`ads-fanqie.yaml` 为 `behavior: classical`，其余均为 `behavior: domain`。

## 维护方式

- **临时加一条直连 / 代理域名**：直接改 `rules/MyDriect.yaml` 或 `rules/MyProxy.yaml` 并提交（域名为 `+.example.com` 后缀写法，或 `example.com` 精确写法）。
- **服务规则增删**：修改 `scripts/build_rules.py` 里对应规则的定义（`DOMAIN_RULES` 或 `EXTRA`），然后运行：
  ```bash
  python3 scripts/build_rules.py
  ```
  脚本会从 MetaCubeX/meta-rules-dat 的 geosite 拉取最新数据（本地缓存于 `scripts/.cache/`），重新生成 `rules/` 下的服务规则文件。
- **番茄广告规则**：改 `adrules/fanqie.txt`（AdGuard 语法），重新运行脚本即可生成 `rules/ads-fanqie.yaml`。
- **自动同步**：`.github/workflows/sync-rules.yml` 每天北京时间 03:20 自动拉取上游 geosite 并提交有变化的规则文件，也可在 Actions 页手动触发。

## 注意

- 本仓库只存放规则文件，**不存放任何订阅链接或节点信息**。
- 规则文件由脚本生成的，请勿直接编辑（文件头有注释说明）；手工自定义请写在 `MyDriect.yaml` / `MyProxy.yaml`。
