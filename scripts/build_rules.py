#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
构建 flclashrule 规则文件。

- 服务类规则：从 MetaCubeX/meta-rules-dat 的 geosite 数据合成，再合并本脚本里的手工补充（EXTRA）
- 手工规则（MyDriect.yaml / MyProxy.yaml）：不由本脚本生成，直接维护
- ads-fanqie.yaml：由 adrules/fanqie.txt 转换
- telegram.yaml：geosite 域名 + Telegram 官方 IP 段（classical 规则）

用法：
    python3 scripts/build_rules.py
环境变量：
    OFFLINE=1  只用本地缓存（scripts/.cache），不联网
"""

import concurrent.futures
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES_DIR = ROOT / "rules"
CACHE_DIR = ROOT / "scripts" / ".cache"

GEOSITE_MIRRORS = [
    "https://fastly.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@meta/geo/geosite/{name}.yaml",
    "https://cdn.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@meta/geo/geosite/{name}.yaml",
    "https://v6.gh-proxy.org/https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/{name}.yaml",
    "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/{name}.yaml",
]

HTTP_TIMEOUT = 25

DOMAIN_RE = re.compile(r"^(?:\+\.)?[a-z0-9_](?:[a-z0-9._-]*[a-z0-9_])?$")


# --------------------------------------------------------------------------------------
# 手工补充（全部使用 +. 后缀写法；Exact 域名直接写域名）
# --------------------------------------------------------------------------------------

# 对话 / 通用大模型 / 搜索 / 写作 / 翻译 / 角色陪伴 / AI 检测
AI_CHAT_EXTRA = [
    "+.openai.com", "+.chatgpt.com", "+.oaistatic.com", "+.oaiusercontent.com",
    "+.sora.com", "+.chat.com", "+.searchgpt.com", "+.openai.org",
    "+.openaimerge.com", "+.openaifoundation.org", "+.anthropic.com", "+.claude.ai",
    "+.claude.com", "+.claudeusercontent.com", "+.claude.app", "+.claude.dev",
    "+.claude.site", "+.claude.new", "+.clau.de", "+.anthropic.team",
    "+.gemini.google.com", "+.gemini.google", "+.bard.google.com", "+.aistudio.google.com",
    "+.ai.studio", "+.makersuite.google.com", "+.generativelanguage.googleapis.com", "+.deepmind.com",
    "+.deepmind.google", "+.labs.google", "+.labs.google.com", "+.notebooklm.google.com",
    "+.notebooklm.google", "+.notebooklm.googleapis.com", "+.notebooklm-pa.googleapis.com", "+.jules.google.com",
    "+.jules.google", "+.flow.google.com", "+.flow.google", "+.opal.google.com",
    "+.opal.google", "+.stitch.withgoogle.com", "+.ai.google.dev", "+.antigravity.google.com",
    "+.antigravity.google", "+.antigravity.googleapis.com", "+.antigravity-pa.googleapis.com", "+.gemini.gstatic.com",
    "+.cloudcode-pa.googleapis.com", "+.daily-cloudcode-pa.googleapis.com", "+.cloudaicompanion.googleapis.com", "+.aicode.googleapis.com",
    "+.aicode.clients.google.com", "+.aida.googleapis.com", "+.aisandbox-pa.googleapis.com", "+.alkalimakersuite-pa.clients.google.com",
    "+.alkalimakersuite-pa.clients6.google.com", "+.alkalicore-pa.clients.google.com", "+.appsgenaiserver-pa.googleapis.com", "+.geminiweb-pa.clients.google.com",
    "+.geller-pa.googleapis.com", "+.proactivebackend-pa.googleapis.com", "+.robinfrontend-pa.googleapis.com", "+.labstailwind.pa.googleapis.com",
    "+.x.ai", "+.grok.com", "+.grok.x.com", "+.grokbot.com",
    "+.grokipedia.com", "+.meta.ai", "+.ai.meta.com", "+.aidemos.meta.com",
    "+.metaaiusercontent.com", "+.metaaivm.com", "+.mistral.ai", "+.chat.mistral.ai",
    "+.console.mistral.ai", "+.mistral.com", "+.cohere.com", "+.cohere.ai",
    "+.perplexity.ai", "+.perplexity.com", "+.pplx.ai", "+.pplx-res.cloudinary.com",
    "+.ppl-ai-file-upload.s3.amazonaws.com", "+.pi.ai", "+.poe.com", "+.poecdn.net",
    "+.you.com", "+.phind.com", "+.duck.ai", "+.duckduckgo.ai",
    "+.reka.ai", "+.inflection.ai", "+.adept.ai", "+.ai21.com",
    "+.aleph-alpha.com", "+.writer.com", "+.jasper.ai", "+.copy.ai",
    "+.writesonic.com", "+.rytr.me", "+.sudowrite.com", "+.novelai.net",
    "+.hyperwriteai.com", "+.wordtune.com", "+.quillbot.com", "+.grammarly.com",
    "+.prowritingaid.com", "+.languagetool.org", "+.deepl.com", "+.lex.page",
    "+.talkai.info", "+.sider.ai", "+.monica.im", "+.harvey.ai",
    "+.glean.com", "+.sierra.ai", "+.dust.tt", "+.hebbia.ai",
    "+.cerebras.ai", "+.groq.com", "+.together.ai", "+.together.xyz",
    "+.fireworks.ai", "+.deepinfra.com", "+.replicate.com", "+.replicate.delivery",
    "+.huggingface.co", "+.hf.co", "+.hf.space", "+.huggingface.com",
    "+.openrouter.ai", "+.ollama.com", "+.lmstudio.ai", "+.jan.ai",
    "+.anythingllm.com", "+.dify.ai", "+.langchain.com", "+.smith.langchain.com",
    "+.llama.com", "+.nousresearch.com", "+.moonshot.ai", "+.kimi.ai",
    "+.qwen.ai", "+.qwen.com", "+.qwenlm.ai", "+.minimax.io",
    "+.klingai.com", "+.kling-ai.com", "+.kling.ai", "+.hailuoai.video",
    "+.coze.com", "+.marscode.com", "+.trae.ai", "+.cici.com",
    "+.ciciai.com", "+.ciciaicdn.com", "+.dola.com", "+.tabbit.ai",
    "+.manus.im", "+.manuscdn.com", "+.genspark.ai", "+.flowith.io",
    "+.skywork.ai", "+.devv.ai", "+.komo.ai", "+.iask.ai",
    "+.andisearch.com", "+.kagi.com", "+.lmarena.ai", "+.artificialanalysis.ai",
    "+.arena.ai", "+.deepwiki.com", "+.deepwiki.org", "+.exa.ai",
    "+.tavily.com", "+.serper.dev", "+.character.ai", "+.janitorai.com",
    "+.chub.ai", "+.spicychat.ai", "+.talkie-ai.com", "+.polybuzz.ai",
    "+.chai-research.com", "+.replika.com", "+.replika.ai", "+.gptzero.me",
    "+.originality.ai", "+.copyleaks.com", "+.zerogpt.com", "+.gowinston.ai",
    "+.turnitin.com", "+.undetectable.ai", "+.stealthgpt.ai",
]

# AI 编程 / 代码助手 / 智能体 IDE / 应用生成
AI_CODE_EXTRA = [
    "+.cursor.com", "+.cursor.sh", "+.cursor-cdn.com", "+.cursorapi.com",
    "+.cursorvm.com", "+.windsurf.com", "+.windsurf.build", "+.codeium.com",
    "+.codeiumdata.com", "+.tabnine.com", "+.blackbox.ai", "+.cline.bot",
    "+.roocode.com", "+.continue.dev", "+.aider.chat", "+.opencode.ai",
    "+.openclaw.ai", "+.ampcode.com", "+.warp.dev", "+.zed.dev",
    "+.jetbrains.ai", "+.grazie.ai", "+.grazie.aws.intellij.net", "+.qodo.ai",
    "+.codium.ai", "+.coderabbit.ai", "+.greptile.com", "+.graphite.dev",
    "+.sourcery.ai", "+.codegen.com", "+.factory.ai", "+.magic.dev",
    "+.poolside.ai", "+.augmentcode.com", "+.supermaven.com", "+.sourcegraph.com",
    "+.all-hands.dev", "+.refact.ai", "+.devin.ai", "+.cognition.ai",
    "+.replit.com", "+.lovable.dev", "+.lovable.app", "+.bolt.new",
    "+.stackblitz.com", "+.v0.dev", "+.v0.app", "+.v0.com",
    "+.same.new", "+.create.xyz", "+.builder.io", "+.databutton.com",
    "+.qoder.com", "+.kiro.dev", "+.githubcopilot.com", "+.copilot-proxy.githubusercontent.com",
    "+.copilot-telemetry.githubusercontent.com", "+.copilot-telemetry-service.githubusercontent.com", "+.copilot-workspace.githubnext.com", "+.copilot.com",
    "+.copilot.microsoft.com", "+.copilot.cloud.microsoft", "+.copilot-stg.com", "+.copilotprodattachments.blob.core.windows.net",
    "+.production-copilot-host-westus.webpubsub.azure.com", "+.designer.microsoft.com", "+.firefly.adobe.com",
    "+.microsoft.ai",
]

# 图像生成 / 修图 / 设计 / 3D
AI_IMAGE_EXTRA = [
    "+.midjourney.com", "+.ideogram.ai", "+.leonardo.ai", "+.krea.ai",
    "+.playground.com", "+.recraft.ai", "+.stability.ai", "+.bfl.ai",
    "+.civitai.com", "+.tensor.art", "+.seaart.ai", "+.nightcafe.studio",
    "+.dreamstudio.ai", "+.clipdrop.co", "+.magnific.com", "+.magnific.ai",
    "+.topazlabs.com", "+.upscayl.org", "+.openart.ai", "+.getimg.ai",
    "+.lumalabs.ai", "+.photoroom.com", "+.remove.bg", "+.cleanup.pictures",
    "+.pebblely.com", "+.flair.ai", "+.palette.fm", "+.vanceai.com",
    "+.letsenhance.io", "+.evoto.ai", "+.artbreeder.com", "+.wombo.ai",
    "+.pixai.art", "+.yodayo.com", "+.mage.space", "+.lexica.art",
    "+.prompthero.com", "+.imagine.art", "+.headshotpro.com", "+.aragon.ai",
    "+.neural.love", "+.remini.ai", "+.tripo3d.ai", "+.meshy.ai",
    "+.hyper3d.ai", "+.kaedim3d.com", "+.sloyd.ai", "+.alpha3d.io",
    "+.masterpiecex.com", "+.backflip.ai", "+.spline.design", "+.interiorai.com",
    "+.roomgpt.io", "+.looka.com", "+.brandmark.io",
]

# 视频生成 / 数字人 / 视频编辑与配音
AI_VIDEO_EXTRA = [
    "+.runwayml.com", "+.pika.art", "+.pixverse.ai", "+.haiper.ai",
    "+.genmo.ai", "+.moonvalley.com", "+.synthesia.io", "+.heygen.com",
    "+.d-id.com", "+.colossyan.com", "+.elai.io", "+.tavus.io",
    "+.captions.ai", "+.descript.com", "+.opus.pro", "+.veed.io",
    "+.invideo.io", "+.pictory.ai", "+.fliki.ai", "+.kaiber.ai",
    "+.wondercraft.ai", "+.hedra.com", "+.viggle.ai", "+.ltx.studio",
    "+.wonderdynamics.com", "+.akool.com", "+.deepbrain.io", "+.vidu.com",
    "+.vidu.studio", "+.vidnoz.com", "+.kapwing.com", "+.rask.ai",
]

# 音频 / 音乐 / 语音合成 / 会议记录
AI_AUDIO_EXTRA = [
    "+.elevenlabs.io", "+.elevenlabs.com", "+.elevenlabsusercontent.com", "+.suno.com",
    "+.suno.ai", "+.udio.com", "+.mubert.com", "+.soundraw.io",
    "+.aiva.ai", "+.boomy.com", "+.loudly.com", "+.beatoven.ai",
    "+.lalal.ai", "+.moises.ai", "+.kits.ai", "+.murf.ai",
    "+.play.ai", "+.resemble.ai", "+.respeecher.com", "+.speechify.com",
    "+.wellsaidlabs.com", "+.deepgram.com", "+.assemblyai.com", "+.speechmatics.com",
    "+.gladia.io", "+.otter.ai", "+.fireflies.ai", "+.tldv.io",
    "+.grain.com", "+.fathom.video", "+.granola.ai", "+.krisp.ai",
    "+.podcastle.ai", "+.podcast.adobe.com", "+.auphonic.com", "+.cleanvoice.ai",
    "+.cartesia.ai", "+.voice.ai", "+.fish.audio",
]

# 学术研究 / 论文检索 / PDF 阅读 / 学习平台
AI_RESEARCH_EXTRA = [
    "+.elicit.com", "+.consensus.app", "+.scispace.com", "+.typeset.io",
    "+.semanticscholar.org", "+.researchrabbit.ai", "+.connectedpapers.com", "+.undermind.ai",
    "+.scite.ai", "+.iris.ai", "+.litmaps.com", "+.alphaxiv.org",
    "+.kaggle.com", "+.deeplearning.ai", "+.fast.ai", "+.chatpdf.com",
    "+.pdf.ai", "+.humata.ai", "+.askyourpdf.com", "+.mathpix.com",
]

# 智能体 / 自动化 / 办公协作 / 表格 / 建站 / 客服
AI_AGENT_EXTRA = [
    "+.lindy.ai", "+.relevanceai.com", "+.beam.ai", "+.cognosys.ai",
    "+.superagent.sh", "+.crewai.com", "+.botpress.com", "+.voiceflow.com",
    "+.vapi.ai", "+.retellai.com", "+.bland.ai", "+.synthflow.ai",
    "+.inworld.ai", "+.convai.com", "+.mem.ai", "+.reflect.app",
    "+.tana.inc", "+.sana.ai", "+.decagon.ai", "+.gamma.app",
    "+.tome.app", "+.beautiful.ai", "+.decktopus.com", "+.presentations.ai",
    "+.plusdocs.com", "+.pitch.com", "+.napkin.ai", "+.taskade.com",
    "+.motion.app", "+.reclaim.ai", "+.superhuman.com", "+.shortwave.com",
    "+.lavender.ai", "+.rows.com", "+.formulabot.com", "+.numerous.ai",
    "+.equals.com", "+.durable.co", "+.mixo.io", "+.10web.io",
    "+.emergent.sh", "+.a0.dev", "+.chatbase.co", "+.customgpt.ai",
    "+.gumloop.com", "+.n8n.io",
]

# 模型 API / 推理基础设施 / GPU 云 / 数据标注 / 云 AI 端点
AI_INFRA_EXTRA = [
    "+.fal.ai", "+.fal.run", "+.portkey.ai", "+.helicone.ai",
    "+.litellm.ai", "+.requesty.ai", "+.withmartian.com", "+.notdiamond.ai",
    "+.openpipe.ai", "+.braintrust.dev", "+.langfuse.com", "+.promptlayer.com",
    "+.humanloop.com", "+.vellum.ai", "+.promptfoo.dev", "+.wandb.com",
    "+.wandb.ai", "+.neptune.ai", "+.comet.com", "+.arize.com",
    "+.baseten.co", "+.modal.com", "+.anyscale.com", "+.predibase.com",
    "+.clarifai.com", "+.edenai.co", "+.aimlapi.com", "+.novita.ai",
    "+.hyperbolic.xyz", "+.nebius.com", "+.sambanova.ai", "+.lamini.ai",
    "+.openai.azure.com", "+.cognitiveservices.azure.com", "+.services.ai.azure.com", "+.inference.ai.azure.com",
    "+.models.ai.azure.com", "+.aiplatform.googleapis.com", "+.us-central1-aiplatform.googleapis.com", "+.us-east4-aiplatform.googleapis.com",
    "+.us-west1-aiplatform.googleapis.com", "+.europe-west1-aiplatform.googleapis.com", "+.europe-west4-aiplatform.googleapis.com", "+.asia-southeast1-aiplatform.googleapis.com",
    "+.asia-northeast1-aiplatform.googleapis.com", "+.asia-east1-aiplatform.googleapis.com", "+.runpod.io", "+.vast.ai",
    "+.lambda.ai", "+.coreweave.com", "+.scale.com", "+.labelbox.com",
]

AI_EXTRA = (
    AI_CHAT_EXTRA + AI_CODE_EXTRA + AI_IMAGE_EXTRA + AI_VIDEO_EXTRA
    + AI_AUDIO_EXTRA + AI_RESEARCH_EXTRA + AI_AGENT_EXTRA + AI_INFRA_EXTRA
)

SOCIAL_OVERSEAS_EXTRA = [
    # 海外社交补充（geosite 未覆盖或容易漏的）
    "+.snapchat.com", "+.snap.com", "+.sc-cdn.net", "+.snapchat.net",
    "+.threads.net", "+.threads.com",
    "+.mastodon.social", "+.mastodon.online", "+.joinmastodon.org",
    "+.bereal.com",
]

# 国内社交：全部直连（与 GEOSITE,cn 口径一致；CDN 域名已在 MyDriect.yaml 中直连）
SOCIAL_CN_EXTRA = [
    "+.douyin.com", "+.iesdouyin.com", "+.amemv.com", "+.snssdk.com",
    "+.xiaohongshu.com", "+.xhslink.com",
    "+.weibo.com", "+.weibo.cn", "+.weibo.com.cn",
]

# Microsoft geosite 里夹带了 GitHub / npm / NuGet 等开发者域名，
# 若不剔除会导致 GitHub 命中 Microsoft 组（例如 Microsoft 组被设为直连时 GitHub 直接失效）
MICROSOFT_EXCLUDE_CONTAINS = ["github", "copilot"]
MICROSOFT_EXCLUDE_DOMAINS = [
    "gh.io", "ghe.com", "ghcr.io", "git.io", "repo.new",
    "npmjs.com", "npmjs.org", "npm.community", "nuget.org", "nugettest.org",
    "opensource.guide", "dependabot.com", "octocaptcha.com", "myoctocat.com",
    "thegithubshop.com", "github-api.arkoselabs.com",
]

STREAMING_EXTRA = [
    "+.crunchyroll.com", "+.peacocktv.com", "+.paramountplus.com", "+.max.com", "+.hbomax.com",
    "+.discoveryplus.com", "+.kick.com", "+.iq.com", "+.bilibili.tv", "+.wetv.vip",
    "+.viu.com", "+.viu.tv", "+.abema.tv", "+.niconico.com", "+.nicovideo.jp",
]

GAMES_EXTRA = [
    "+.2k.com", "+.itch.io", "+.warframe.com", "+.garena.com", "+.battle.net",
]

DEVELOPER_EXTRA = [
    "+.github.com", "+.githubusercontent.com", "+.githubassets.com", "+.github.io",
    "+.github.dev", "+.gitpod.io",
    "+.npmjs.com", "+.npmjs.org", "+.yarnpkg.com", "+.pnpm.io",
    "+.pypi.org", "+.pythonhosted.org", "+.readthedocs.io", "+.readthedocs.org",
    "+.crates.io", "+.rubygems.org", "+.packagist.org", "+.nuget.org",
    "+.gradle.org", "+.maven.org", "+.maven.apache.org",
    "+.stackoverflow.com", "+.stackexchange.com", "+.serverfault.com", "+.superuser.com",
    "+.hashicorp.com", "+.terraform.io", "+.kubernetes.io", "+.k8s.io",
    "+.archlinux.org", "+.kernel.org", "+.debian.org", "+.ubuntu.com", "+.fedoraproject.org",
    "+.freecodecamp.org", "+.w3schools.com", "+.geeksforgeeks.org", "+.leetcode.com",
    "+.hackerrank.com", "+.codeforces.com",
    "+.wikipedia.org", "+.wikimedia.org", "+.medium.com", "+.quora.com", "+.substack.com",
    "+.dev.to", "+.hashnode.com",
    "+.docker.io", "+.ghcr.io", "+.quay.io", "+.gcr.io",
    "+.workers.dev", "+.pages.dev", "+.vercel.app", "+.netlify.app",
]

FINANCE_EXTRA = [
    "+.paypal.com", "+.paypalobjects.com",
    "+.stripe.com", "+.stripe.network", "+.stripecdn.com",
    "+.binance.com", "+.binance.vision", "+.bnbstatic.com",
    "+.coinbase.com", "+.kraken.com", "+.okx.com", "+.bybit.com", "+.crypto.com",
    "+.wise.com", "+.revolut.com", "+.payoneer.com", "+.skrill.com", "+.airwallex.com",
    "+.chase.com", "+.citi.com", "+.hsbc.com", "+.americanexpress.com",
    "+.visa.com", "+.mastercard.com",
]

# Telegram 官方 IP 段
TELEGRAM_CIDR = [
    "91.105.192.0/23",
    "91.108.4.0/22",
    "91.108.8.0/22",
    "91.108.12.0/22",
    "91.108.16.0/22",
    "91.108.20.0/22",
    "91.108.56.0/22",
    "149.154.160.0/20",
    "185.76.151.0/24",
]

# --------------------------------------------------------------------------------------
# 规则定义：文件名 -> 来源
# --------------------------------------------------------------------------------------

DOMAIN_RULES = {
    "ads": {
        "desc": "通用广告 / 追踪域名拦截（来源：meta-rules-dat geosite category-ads-all）",
        "geosite": ["category-ads-all"],
        "extra": [],
    },
    "ai": {
        "desc": "海外 AI 服务全集：对话大模型 / AI 编程 / 图像 / 视频 / 音频 / 学术 / 智能体 / 模型 API",
        "geosite": [
            "category-ai-chat-!cn", "openai", "anthropic", "google-gemini",
            "perplexity", "xai", "cursor", "github-copilot", "poe", "huggingface",
        ],
        "extra": AI_EXTRA,
    },
    "ai-cn": {
        "desc": "国内 AI 服务（来源：meta-rules-dat geosite category-ai-cn）：全部直连",
        "geosite": ["category-ai-cn"],
        "extra": [],
    },
    "google": {
        "desc": "Google 服务（来源：meta-rules-dat geosite google）",
        "geosite": ["google"],
        "extra": [],
    },
    "google-cn": {
        "desc": "Google 中国大陆可直连域名（配合规则顺序放在 Google 服务组之前，走直连）",
        "geosite": ["google-cn"],
        "extra": [],
    },
    "youtube": {
        "desc": "YouTube（来源：meta-rules-dat geosite youtube）",
        "geosite": ["youtube"],
        "extra": [],
    },
    "twitter": {
        "desc": "X / Twitter（来源：meta-rules-dat geosite twitter + x）",
        "geosite": ["twitter", "x"],
        "extra": [],
    },
    "social-cn": {
        "desc": "国内社交平台（抖音 / 小红书 / 微博）：全部直连（CDN 亦直连）",
        "geosite": [],
        "extra": SOCIAL_CN_EXTRA,
    },
    "social-media": {
        "desc": "海外社交平台：Facebook / Instagram / WhatsApp / TikTok / Reddit / Discord / LinkedIn 等",
        "geosite": [
            "category-social-media-!cn", "facebook", "instagram", "whatsapp", "threads",
            "tiktok", "reddit", "linkedin", "discord", "pinterest", "bluesky", "tumblr",
            "signal", "line",
        ],
        "extra": SOCIAL_OVERSEAS_EXTRA,
    },
    "streaming": {
        "desc": "流媒体：Netflix / Disney+ / HBO / Prime Video / Hulu / Spotify / Twitch 等",
        "geosite": [
            "netflix", "disney", "hbo", "primevideo", "hulu", "spotify", "twitch",
            "vimeo", "soundcloud", "deezer", "tidal", "dazn", "apple-tvplus",
        ],
        "extra": STREAMING_EXTRA,
    },
    "games": {
        "desc": "游戏平台：Steam / Epic / EA / Ubisoft / Blizzard / PlayStation / Xbox / Nintendo / Riot 等",
        "geosite": [
            "category-games", "steam", "epicgames", "ea", "ubisoft", "blizzard",
            "playstation", "xbox", "nintendo", "riot", "gog", "rockstar",
            "bethesda", "activision",
        ],
        "extra": GAMES_EXTRA,
    },
    "microsoft": {
        "desc": "Microsoft / Office / Windows 服务（来源：meta-rules-dat geosite microsoft，已剔除 GitHub 系域名，交由 developer 规则处理）",
        "geosite": ["microsoft"],
        "extra": [],
        "exclude_contains": MICROSOFT_EXCLUDE_CONTAINS,
        "exclude_domains": MICROSOFT_EXCLUDE_DOMAINS,
    },
    "microsoft-cn": {
        "desc": "Microsoft 中国大陆域名（直连，放在 Microsoft 服务组之前）",
        "geosite": ["microsoft@cn"],
        "extra": [],
    },
    "onedrive": {
        "desc": "OneDrive / SharePoint（来源：meta-rules-dat geosite onedrive）",
        "geosite": ["onedrive"],
        "extra": [],
    },
    "apple": {
        "desc": "Apple 服务（来源：meta-rules-dat geosite apple）",
        "geosite": ["apple"],
        "extra": [],
    },
    "apple-cn": {
        "desc": "Apple 中国大陆域名（直连，放在 Apple 服务组之前）",
        "geosite": ["apple-cn"],
        "extra": [],
    },
    "developer": {
        "desc": "开发者：GitHub / GitLab / npm / PyPI / Docker / Stack Overflow / 文档站等",
        "geosite": [
            "category-dev", "github", "gitlab", "docker", "golang", "jetbrains",
            "atlassian", "sourceforge", "jsdelivr", "vercel", "netlify", "heroku",
        ],
        "extra": DEVELOPER_EXTRA,
    },
    "finance": {
        "desc": "支付金融：PayPal / Stripe / Binance / Coinbase / Wise 等",
        "geosite": ["paypal", "stripe", "binance"],
        "extra": FINANCE_EXTRA,
    },
}


# --------------------------------------------------------------------------------------
# 工具函数
# --------------------------------------------------------------------------------------

def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "flclashrule-builder/1.0"})
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
        return resp.read().decode("utf-8", "replace")


def fetch_geosite(name: str) -> str:
    cache_file = CACHE_DIR / (name.replace("/", "_") + ".yaml")
    if cache_file.exists() and cache_file.stat().st_size > 20:
        return cache_file.read_text(encoding="utf-8")

    if os.environ.get("OFFLINE") == "1":
        raise RuntimeError(f"OFFLINE=1 但缓存中缺少 geosite: {name}")

    encoded = urllib.parse.quote(name, safe="")
    errors = []
    for tpl in GEOSITE_MIRRORS:
        url = tpl.format(name=encoded)
        try:
            text = fetch(url)
            if "payload:" in text:
                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                cache_file.write_text(text, encoding="utf-8")
                return text
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{url} -> {exc}")
    raise RuntimeError(f"拉取 geosite {name} 失败:\n  " + "\n  ".join(errors))


def parse_payload(text: str):
    entries = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s == "payload:":
            continue
        if s.startswith("- "):
            s = s[2:].strip()
        elif s.startswith("-"):
            continue
        s = s.strip("'\"")
        if s:
            entries.append(s)
    return entries


def norm_domain(entry: str):
    e = entry.strip().lower()
    if e.startswith("*."):
        e = "+." + e[2:]
    if e.startswith("."):
        e = "+." + e[1:]
    if not DOMAIN_RE.match(e):
        return None
    return e


def is_excluded(entry: str, rule: dict) -> bool:
    """检查域名条目是否命中该规则的排除名单（entry 形如 +.foo.com 或 foo.com）。"""
    base = entry[2:] if entry.startswith("+.") else entry
    for kw in rule.get("exclude_contains", []):
        if kw in base:
            return True
    for d in rule.get("exclude_domains", []):
        if base == d or base.endswith("." + d):
            return True
    return False


def domain_entries(rule_name: str, rule: dict, geosite_texts: dict):
    entries = set()
    skipped = []
    excluded = []
    for name in rule["geosite"]:
        for raw in parse_payload(geosite_texts[name]):
            e = norm_domain(raw)
            if not e:
                skipped.append(f"{name}: {raw}")
            elif is_excluded(e, rule):
                excluded.append(e)
            else:
                entries.add(e)
    for raw in rule.get("extra", []):
        e = norm_domain(raw)
        if not e:
            skipped.append(f"extra: {raw}")
        elif is_excluded(e, rule):
            excluded.append(e)
        else:
            entries.add(e)
    for s in skipped:
        print(f"  [warn] {rule_name} 跳过非法域名条目: {s}", file=sys.stderr)
    if excluded:
        print(f"  [info] {rule_name} 排除 {len(excluded)} 条（与其它规则集重叠，已移交对应规则集）")
    return sorted(entries)


def write_domain_file(path: Path, entries, desc: str, sources):
    if not sources:
        sources = ["本脚本 EXTRA（手工维护）"]
    header = [
        f"{desc}",
        "由 scripts/build_rules.py 自动生成，请勿手动修改本文件（自定义条目请写到 MyDriect.yaml / MyProxy.yaml 或脚本 EXTRA 中）",
        "数据来源: " + " ; ".join(sources),
    ]
    lines = [f"# {h}" for h in header]
    lines.append("payload:")
    lines.extend(f"    - {e}" for e in entries)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_telegram(geosite_text: str) -> str:
    domains = set()
    for raw in parse_payload(geosite_text):
        e = norm_domain(raw)
        if e:
            domains.add(e)
    lines = [
        "# Telegram 域名 + 官方 IP 段（classical 规则）",
        "# 由 scripts/build_rules.py 自动生成：域名来自 meta-rules-dat geosite telegram，IP 段为 Telegram 官方公布网段",
        "payload:",
    ]
    for e in sorted(domains):
        suffix = e[2:] if e.startswith("+.") else e
        rtype = "DOMAIN-SUFFIX" if e.startswith("+.") else "DOMAIN"
        lines.append(f"    - {rtype},{suffix}")
    for cidr in TELEGRAM_CIDR:
        lines.append(f"    - IP-CIDR,{cidr},no-resolve")
    return "\n".join(lines) + "\n"


def build_fanqie() -> str:
    src = ROOT / "adrules" / "fanqie.txt"
    domains, cidrs = set(), set()
    for raw in src.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if not s or s.startswith("!"):
            continue
        m = re.match(r"^\|\|([^/^$]+)\^?$", s)
        if m:
            d = m.group(1).strip().lstrip("*").strip(".").lower()
            if DOMAIN_RE.match("+." + d):
                domains.add(d)
            continue
        m = re.match(r"^(\d{1,3}(?:\.\d{1,3}){3})(?:/(\d{1,2}))?$", s)
        if m:
            cidrs.add(m.group(1) + ("/" + m.group(2) if m.group(2) else "/32"))
    lines = [
        "# 番茄小说 / 字节系广告专项拦截（classical 规则）",
        "# 由 scripts/build_rules.py 从 adrules/fanqie.txt（AdGuard 语法）转换生成，请修改源文件后重新构建",
        "payload:",
    ]
    lines.extend(f"    - DOMAIN-SUFFIX,{d}" for d in sorted(domains))
    lines.extend(f"    - IP-CIDR,{c},no-resolve" for c in sorted(cidrs))
    return "\n".join(lines) + "\n"


def main() -> int:
    RULES_DIR.mkdir(parents=True, exist_ok=True)

    # 1) 收集所有需要的 geosite（并发拉取，带缓存）
    needed = set()
    for rule in DOMAIN_RULES.values():
        needed.update(rule["geosite"])
    needed.add("telegram")

    geosite_cache = {}
    max_workers = min(8, len(needed))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(fetch_geosite, name): name for name in sorted(needed)}
        for fut in concurrent.futures.as_completed(futures):
            name = futures[fut]
            geosite_cache[name] = fut.result()

    # 2) 生成 domain 规则文件
    for filename, rule in DOMAIN_RULES.items():
        entries = domain_entries(filename, rule, geosite_cache)
        sources = [f"MetaCubeX/meta-rules-dat geosite/{n}" for n in rule["geosite"]]
        write_domain_file(RULES_DIR / f"{filename}.yaml", entries, rule["desc"], sources)
        print(f"[ok] rules/{filename}.yaml  ({len(entries)} 条)")

    # 3) 生成 classical 规则文件
    (RULES_DIR / "telegram.yaml").write_text(build_telegram(geosite_cache["telegram"]), encoding="utf-8")
    print(f"[ok] rules/telegram.yaml  ({len(parse_payload(geosite_cache['telegram'])) + len(TELEGRAM_CIDR)} 条)")

    (RULES_DIR / "ads-fanqie.yaml").write_text(build_fanqie(), encoding="utf-8")
    print(f"[ok] rules/ads-fanqie.yaml  ({len(parse_payload(build_fanqie()))} 条)")

    print("完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
