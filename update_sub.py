#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
update_sub.py — автономный порт Cloudflare Worker'а объединения VPN-подписок.

Скачивает исходные списки серверов (HiddifyCode + Игорёк), объединяет их,
удаляет дубликаты и невалидные строки, сохраняет заголовки профиля и пишет
в корень репозитория:
  - sub.txt       — чистый список ссылок (VLESS, VMess, Trojan, Hysteria2, ...)
  - sub_b64.txt   — тот же список, закодированный в Base64
  - config.json   — массив из 12 Xray-конфигов автосерверов (гео/разд. туннель)

Используются только стандартные библиотеки (urllib/json/base64/...),
чтобы не тратить время на установку зависимостей в CI.
"""

import base64
import json
import os
import random
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

# ============================================================
# Константы
# ============================================================

IG_BASE = "https://raw.githubusercontent.com/igareck/vpn-configs-for-russia/main/"

IG_FILES = [
    {"file": "BLACK_SS+All_RUS.txt", "isWhitelist": False},
    {"file": "BLACK_SS_WEAK_DPI_RUS.txt", "isWhitelist": False},
    {"file": "BLACK_VLESS_RUS.txt", "isWhitelist": False},
    {"file": "BLACK_VLESS_RUS_mobile.txt", "isWhitelist": False},
    {"file": "Vless-Reality-White-Lists-Rus-Mobile.txt", "isWhitelist": True},
    {"file": "WHITE-CIDR-RU-all.txt", "isWhitelist": True},
    {"file": "WHITE-CIDR-RU-checked.txt", "isWhitelist": True},
    {"file": "WHITE-SNI-RU-all.txt", "isWhitelist": True},
]

SOURCES = [
    {
        "id": "HC1", "author": "HiddifyCode", "group": "hiddifycode", "isWhitelist": False,
        "url": "https://is.wepogp.gay/bypass-hwid-lock-3z5O6BFAaJQzGlamvtSo?payload=VDH4N81qj/PUjkVvXwahEKKvp9iX1gw9mi2w7LFJQYyr/VvuePTP0zVDJg%2BTVDFjyrKbv8tWyDpypY%2B8A1tJ2g%3D%3D",
    },
    {
        "id": "HC2", "author": "HiddifyCode", "group": "hiddifycode", "isWhitelist": False,
        "url": "https://github.com/Remiuc0ff/vpn-hiddifycode/raw/refs/heads/main/sigridforum",
    },
    {
        "id": "HC3", "author": "HiddifyCode", "group": "hiddifycode", "isWhitelist": False,
        "url": "https://is.wepogp.gay/bypass-hwid-lock-3z5O6BFAaJQzGlamvtSo?payload=LoWcw85kRd%2BHRAuaIWWTGaHlqIHCzpm8J09GWd0zeNMb%2BUDgv4dboD2VwU438QTP4MnqUeC52Cr1%2BwMypBkx2PeUWfpWpdOUvOeNWrBgAX98qiT06gURdNejXhujIa0P",
    },
    {
        "id": "HC4", "author": "HiddifyCode", "group": "hiddifycode", "isWhitelist": False,
        "url": "https://github.com/Remiuc0ff/vpn-hiddifycode/raw/refs/heads/main/allhiddifyvpn",
    },
]
for i, f in enumerate(IG_FILES):
    SOURCES.append({
        "id": "IG%d" % (i + 1), "author": "Игорек", "group": "igorek",
        "isWhitelist": f["isWhitelist"], "url": IG_BASE + f["file"],
    })

# ------------------------------------------------------------
# Новые русскоязычные источники (белые списки и РФ-пул).
# Для них используется обычный браузерный User-Agent (нужен GitLab/GitHub).
# ------------------------------------------------------------
MOZILLA_UA = "Mozilla/5.0"
KORT_BASE = "https://raw.githubusercontent.com/kort0881/vpn-vless-configs-russia/main/data/githubmirror/"
KORT_SNI_FILES = ["vless.txt", "trojan.txt", "ss.txt", "hy2.txt", "hysteria2.txt"]
KORT_CLEAN_FILES = ["vless.txt", "vmess.txt", "trojan.txt", "ss.txt", "hy2.txt", "hysteria2.txt", "hysteria.txt", "tuic.txt"]
HIDA_BASE = "https://raw.githubusercontent.com/Hidashimora/free-vpn-anti-rkn/main/configs/"

SOURCES.append({
    "id": "ZW1", "author": "zieng2", "group": "zieng2", "isWhitelist": True, "ua": MOZILLA_UA,
    "url": "https://gitlab.com/zieng2/wl/-/raw/main/vless_universal.txt",
    "fallbacks": ["https://raw.githubusercontent.com/zieng2/wl/main/vless_universal.txt"],
})
for i, f in enumerate(KORT_SNI_FILES):
    SOURCES.append({
        "id": "KS%d" % (i + 1), "author": "kort0881 (RU-SNI)", "group": "kort0881_sni",
        "isWhitelist": True, "ua": MOZILLA_UA, "url": KORT_BASE + "ru-sni/" + f,
    })
SOURCES.append({
    "id": "BW1", "author": "ByeWhiteLists", "group": "byewhitelists", "isWhitelist": True, "ua": MOZILLA_UA,
    "url": "https://raw.githubusercontent.com/ByeWhiteLists/ByeWhiteLists2/main/ByeWhiteLists2.txt",
})
for i, f in enumerate(["26.1.txt", "26.2.txt"]):
    SOURCES.append({
        "id": "HD%d" % (i + 1), "author": "Hidashimora", "group": "hidashimora", "isWhitelist": True,
        "ua": MOZILLA_UA, "url": HIDA_BASE + f,
    })
for i, f in enumerate(KORT_CLEAN_FILES):
    SOURCES.append({
        "id": "KC%d" % (i + 1), "author": "kort0881 (Clean)", "group": "kort0881_clean",
        "isWhitelist": False, "ua": MOZILLA_UA, "url": KORT_BASE + "clean/" + f,
    })

# Подписи авторов для групп, которых нет в HiddifyCode/Игорек
GROUP_LABELS = {
    "zieng2": "zieng2",
    "kort0881_sni": "kort0881 (RU-SNI)",
    "kort0881_clean": "kort0881 (Clean)",
    "byewhitelists": "ByeWhiteLists",
    "hidashimora": "Hidashimora",
}

USER_AGENT = "HiddifyNext/2.5.7 (android) like ClashMeta v2ray sing-box"
SOURCE_TIMEOUT = 3.5
GEO_TIMEOUT = 2.5
GEO_TTL = 60 * 60
MAX_PER_PROFILE = 40
GEO_API = "http://ip-api.com/batch?fields=query,countryCode,status"
PING_DESTINATION = "http://gstatic.com"
PROFILE_TITLE = "Unified Auto VPN (HiddifyCode + Igorek)"
PROFILE_INTERVAL = "1"
NO_STORE = "no-store, no-cache, must-revalidate"
TEXT_SCHEMES = ["vless://", "vmess://", "trojan://", "ss://", "hysteria2://", "hy2://", "tuic://"]
XRAY_PROTOCOLS = {"vless", "vmess", "trojan", "ss"}
FINGERPRINTS = {"chrome", "firefox", "safari", "ios", "android", "edge", "360", "qq", "random", "randomized"}
FP_DEFAULT = "chrome"
NET_MAP = {"tcp": "tcp", "raw": "tcp", "ws": "ws", "grpc": "grpc", "h2": "h2", "http": "h2", "httpupgrade": "httpupgrade"}
IPV4_RE = re.compile(r"^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}$")

WARP_CIDRS = ["162.159.192.0/22", "188.114.96.0/22"]

# Лимит клиента: 4 MiB на файл (grpc max message). sub_b64.txt весит ~4/3 от текста,
# поэтому бюджет текста: 4194304 * 3 / 4 с запасом на перевод строки и округление.
TEXT_BUDGET_BYTES = 3145000

AI_COUNTRIES = {"US", "DE", "NL", "GB", "JP", "SG", "CA", "FR"}
GAME_COUNTRIES = {"FI", "SE", "DE", "NL", "PL", "TR", "KZ", "AM", "GE", "AE"}
STREAM_COUNTRIES = {"NL", "DE", "RO", "BG", "KZ", "TR"}

AI_DOMAINS = [
    "geosite:openai", "domain:chatgpt.com", "domain:chat.openai.com", "domain:api.openai.com",
    "domain:claude.ai", "domain:anthropic.com", "domain:api.anthropic.com", "domain:gemini.google.com",
    "domain:bard.google.com", "domain:copilot.microsoft.com", "domain:perplexity.ai", "domain:cursor.com",
    "domain:api.cursor.sh", "domain:huggingface.co", "domain:mistral.ai", "domain:groq.com",
    "domain:deepseek.com", "domain:kimi.moonshot.cn",
]
GAME_DOMAINS = [
    "geosite:category-games", "domain:steamcommunity.com", "domain:steampowered.com",
    "domain:epicgames.com", "domain:riotgames.com", "domain:playstation.com", "domain:nintendo.com",
    "domain:roblox.com", "domain:tanki.online", "domain:wargaming.net", "domain:faceit.com",
    "domain:battle.net",
]
STREAM_DOMAINS = [
    "geosite:youtube", "geosite:netflix", "domain:twitch.tv", "domain:hbomax.com",
    "domain:disneyplus.com", "domain:ok.ru", "domain:vkvideo.ru", "domain:rutube.ru",
    "domain:dailymotion.com",
]
SOCIAL_DOMAINS = [
    "geosite:facebook", "geosite:instagram", "geosite:twitter", "geosite:discord",
    "geosite:whatsapp", "geosite:telegram", "domain:tiktok.com", "domain:ttwstatic.com",
    "domain:pinterest.com", "domain:snapchat.com", "domain:reddit.com", "domain:tumblr.com",
]
CALL_DOMAINS = [
    "domain:zoom.us", "domain:zoom.com", "domain:meet.google.com", "domain:teams.microsoft.com",
    "domain:teams.live.com", "domain:webex.com", "domain:whereby.com", "domain:jitsi.org",
    "domain:discord.com", "domain:discord.gg",
]
LOW_DOMAINS = ["geosite:geolocation-!cn", "geosite:google", "geosite:microsoft"]

RU_DIRECT_DOMAINS = [
    "geosite:category-ru", "regexp:.*\\.ru$", "regexp:.*\\.рф$", "regexp:.*\\.xn--p1ai$",
]
RU_DIRECT_IPS = ["geoip:ru", "geoip:private"]

PROFILES = [
    {"key": "wlru", "remarks": "[0] 🇷🇺 Автовыбор: Белый список РФ (Все авторы)", "prefix": "wlru_",
     "pool": lambda n: n["whitelist"], "strategy": {"type": "leastPing"}, "catchAll": True},
    {"key": "hc", "remarks": "[1] Авто⚡ HiddifyCode", "prefix": "proxy-",
     "pool": lambda n: "hiddifycode" in n["groups"], "strategy": {"type": "leastPing"}, "catchAll": True},
    {"key": "ig", "remarks": "[2] Авто⚡ Игорек", "prefix": "proxy-",
     "pool": lambda n: "igorek" in n["groups"], "strategy": {"type": "leastPing"}, "catchAll": True},
    {"key": "wl", "remarks": "[3] Авто⚡ Белые списки (Игорек)", "prefix": "proxy-",
     "pool": lambda n: "igorek" in n["groups"] and n["whitelist"], "strategy": {"type": "leastPing"}, "catchAll": True},
    {"key": "all", "remarks": "[4] Авто⚡ ВСЕ (Умный выбор)", "prefix": "proxy-",
     "pool": lambda n: True, "strategy": {"type": "leastPing"}, "catchAll": True},
    {"key": "ai", "remarks": "[5] Авто⚡ Нейросети (AI)", "prefix": "ai_",
     "pool": lambda n: n["cc"] in AI_COUNTRIES and not n["warp"], "strategy": {"type": "leastPing"},
     "domains": AI_DOMAINS},
    {"key": "games", "remarks": "[6] Авто⚡ Игры", "prefix": "game_",
     "pool": lambda n: n["cc"] in GAME_COUNTRIES,
     "strategy": {"type": "leastLoad", "settings": {"expected": 3, "maxRTT": "200ms", "tolerance": 0.01, "baselines": ["100ms"]}},
     "fallbackTag": "direct", "domains": GAME_DOMAINS, "network": "tcp,udp"},
    {"key": "stream", "remarks": "[7] Авто⚡ Стриминг (Видео)", "prefix": "stream_",
     "pool": lambda n: n["cc"] in STREAM_COUNTRIES,
     "strategy": {"type": "leastLoad", "settings": {"expected": 5, "tolerance": 0.02}}, "domains": STREAM_DOMAINS},
    {"key": "social", "remarks": "[8] Авто⚡ Соцсети и мессенджеры", "prefix": "social_",
     "pool": lambda n: True, "sortByStability": True,
     "strategy": {"type": "leastLoad", "settings": {"expected": 4, "tolerance": 0.02}}, "domains": SOCIAL_DOMAINS},
    {"key": "calls", "remarks": "[9] Авто⚡ Звонки и конференции", "prefix": "call_",
     "pool": lambda n: True,
     "strategy": {"type": "leastLoad", "settings": {"expected": 2, "maxRTT": "150ms", "tolerance": 0.005, "baselines": ["50ms"]}},
     "fallbackTag": "direct", "domains": CALL_DOMAINS, "network": "tcp,udp"},
    {"key": "speed", "remarks": "[10] Авто⚡ Скорость (Загрузки)", "prefix": "speed_",
     "pool": lambda n: True, "strategy": {"type": "leastLoad", "settings": {"expected": 3, "maxRTT": "500ms"}}, "catchAll": True},
    {"key": "stable", "remarks": "[11] Авто⚡ Устойчивые (24/7)", "prefix": "stable_",
     "pool": lambda n: True, "sortByStability": True, "strategy": {"type": "leastLoad"}, "catchAll": True},
    {"key": "low", "remarks": "[12] Авто⚡ Ближайшие (Low Ping)", "prefix": "low_",
     "pool": lambda n: True, "strategy": {"type": "leastPing"}, "domains": LOW_DOMAINS},
]

COUNTRY_PATTERNS = [
    [r"germany|deutschland|германи[яи]", "DE"],
    [r"netherlands|holland|нидерланд\S*", "NL"],
    [r"united states|usa|america|сша|америк\S*", "US"],
    [r"russia|россия|россии", "RU"],
    [r"finland|финлянд\S*", "FI"],
    [r"france|франци\S*", "FR"],
    [r"united kingdom|england|britain|uk|англи\S*|великобритан\S*", "GB"],
    [r"japan|япони\S*", "JP"],
    [r"singapore|сингапур\S*", "SG"],
    [r"poland|polska|польш\S*", "PL"],
    [r"turkey|turkiye|турци\S*", "TR"],
    [r"sweden|швеци\S*", "SE"],
    [r"canada|канад\S*", "CA"],
    [r"estonia|эстони\S*", "EE"],
    [r"latvia|латви\S*", "LV"],
    [r"lithuania|литв\S*", "LT"],
    [r"kazakhstan|казахстан\S*", "KZ"],
    [r"ukraine|украин\S*", "UA"],
    [r"hong ?kong|гонконг\S*", "HK"],
    [r"switzerland|швейцари\S*", "CH"],
    [r"austria|австри\S*", "AT"],
    [r"czech|чехи\S*|чехия", "CZ"],
    [r"italy|итали\S*", "IT"],
    [r"spain|испани\S*", "ES"],
    [r"israel|израил\S*", "IL"],
    [r"norway|норвеги\S*", "NO"],
    [r"korea|коре[яи]\S*", "KR"],
    [r"india|инди[яи]\S*", "IN"],
]
COUNTRY_RES = [[re.compile(p, re.IGNORECASE | re.UNICODE), cc] for p, cc in COUNTRY_PATTERNS]

# ============================================================
# Утилиты
# ============================================================

def decode_base64_utf8(text):
    s = re.sub(r"\s+", "", text).replace("-", "+").replace("_", "/")
    while len(s) % 4:
        s += "="
    return base64.b64decode(s).decode("utf-8")


def encode_base64_utf8(s):
    return base64.b64encode(s.encode("utf-8")).decode("ascii")


def safe_decode(s):
    try:
        return urllib.parse.unquote(s)
    except Exception:
        return s


def sanitize(msg):
    return re.sub(r"\s+", " ", str(msg or "ошибка").replace(r"https?://\S+", "[url]"))[:120]


def is_true(v):
    return str(v) in ("1", "true", "True")


def is_ipv4(host):
    return bool(IPV4_RE.match(host or ""))


def ip_to_int(ip):
    acc = 0
    for o in ip.split("."):
        acc = acc * 256 + int(o)
    return acc


def in_cidr(ip, cidr):
    base, bits = cidr.split("/")
    size = 2 ** (32 - int(bits))
    return ip_to_int(ip) // size == ip_to_int(base) // size


def in_warp(ip):
    return is_ipv4(ip) and any(in_cidr(ip, c) for c in WARP_CIDRS)


def strip_brackets(host):
    return re.sub(r"^\[(.*)\]$", r"\1", host)


def full_userinfo(u):
    pw = (":" + safe_decode(u.password)) if u.password else ""
    return safe_decode(u.username or "") + pw


def split_list(v):
    return [s.strip() for s in (v or "").split(",") if s.strip()] if v else []


def split_uri(uri):
    i = uri.find("#")
    if i == -1:
        return uri, ""
    return uri[:i], safe_decode(uri[i + 1:]).strip()


def parse_host_port(hp):
    m = re.match(r"^\[([^\]]+)\]:(\d+)$", hp)
    if m:
        return m.group(1), m.group(2)
    i = hp.rfind(":")
    if i == -1:
        return hp, ""
    return hp[:i], hp[i + 1:]


def normalize_net(v):
    return NET_MAP.get(str(v or "tcp").lower())


def shuffle(arr):
    a = arr[:]
    random.shuffle(a)
    return a


def flag_of(cc):
    if not cc or not re.match(r"^[A-Z]{2}$", cc):
        return "🌐"
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in cc)


def declared_flag(name):
    m = re.search(r"[\U0001F1E6-\U0001F1FF]{2}", name)
    if m:
        return m.group(0)
    for rx, cc in COUNTRY_RES:
        if rx.search(name):
            return flag_of(cc)
    return "🌐"


def host_of(key):
    idx = key.find("://")
    if idx == -1:
        return ""
    scheme = key[:idx].lower()
    rest = key[idx + 3:]
    try:
        if scheme == "vmess" and "@" not in rest:
            j = json.loads(decode_base64_utf8(rest))
            return strip_brackets(str(j.get("add", "")))
        if scheme == "ss" and "@" not in rest.split("?")[0]:
            decoded = decode_base64_utf8(rest.split("?")[0])
            rest = decoded[decoded.rfind("@") + 1:]
        no_query = rest.split("?")[0].split("#")[0]
        hp = no_query[no_query.rfind("@") + 1:].split("/")[0]
        return strip_brackets(parse_host_port(hp)[0])
    except Exception:
        return ""


# ============================================================
# Разбор тела подписки
# ============================================================

def extract_uris(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        low = line.lower()
        if any(low.startswith(s) for s in TEXT_SCHEMES):
            out.append(line)
    return out


def parse_body(text, depth=0):
    t = text.strip()
    if not t:
        return "пусто", []
    if t.startswith("<"):
        return "HTML (заглушка?)", []
    if t.startswith("{") or t.startswith("["):
        return "JSON (на входе не поддерживается)", []
    if re.search(r"^\s*(proxies|proxy-groups)\s*:", t, re.MULTILINE):
        return "Clash YAML (не поддерживается)", []
    uris = extract_uris(t)
    if uris:
        return ("base64 -> URI-список" if depth else "URI-список"), uris
    if depth >= 2:
        return "неизвестный текст", []
    try:
        inner = parse_body(decode_base64_utf8(t), depth + 1)
        return "base64 -> " + inner[0], inner[1]
    except Exception:
        return "не base64", []


def _attempt(source, url, ua):
    info = {"source": source, "host": "?", "status": "-", "chars": 0,
            "format": "-", "uris": [], "added": 0, "error": ""}
    try:
        info["host"] = urllib.parse.urlparse(url).hostname or "?"
        req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=SOURCE_TIMEOUT) as resp:
            info["status"] = str(resp.status)
            text = resp.read().decode("utf-8", errors="replace")
        info["chars"] = len(text)
        info["format"], info["uris"] = parse_body(text)
    except urllib.error.HTTPError as e:
        info["status"] = str(e.code)
        info["error"] = "HTTP %d" % e.code
    except (socket.timeout, urllib.error.URLError):
        info["status"] = "TIMEOUT"
        info["error"] = "таймаут %.1f с" % SOURCE_TIMEOUT
    except Exception as e:
        if info["status"] == "-":
            info["status"] = "ERR"
        info["error"] = sanitize(getattr(e, "message", e))
    return info


def fetch_source(source):
    """Пробует основной URL, затем fallbacks; первый вариант с узлами побеждает."""
    ua = source.get("ua", USER_AGENT)
    info = None
    for url in [source["url"]] + source.get("fallbacks", []):
        info = _attempt(source, url, ua)
        if info["uris"]:
            break
    return info


def fetch_all(sources):
    # Параллельная загрузка, порядок результатов сохраняется
    with ThreadPoolExecutor(max_workers=15) as ex:
        return list(ex.map(fetch_source, sources))


# ============================================================
# Сбор узлов и дедупликация
# ============================================================

def collect_nodes(results):
    nodes = OrderedDict()
    for r in results:
        for raw in r["uris"]:
            main, name = split_uri(raw)
            if not main:
                continue
            node = nodes.get(main)
            if node is None:
                host = host_of(main)
                if not host:
                    continue
                node = {
                    "key": main, "name": "", "host": host,
                    "groups": set(), "sources": set(), "whitelist": False,
                    "cc": None, "warp": False, "real": "🌐", "declared": "🌐",
                    "author": "", "display": "", "xray": None,
                }
                nodes[main] = node
                r["added"] += 1
            if not node["name"] and name:
                node["name"] = name
            node["groups"].add(r["source"]["group"])
            node["sources"].add(r["source"]["id"])
            if r["source"]["isWhitelist"]:
                node["whitelist"] = True
    return list(nodes.values())


def author_label(n):
    parts = []
    if "hiddifycode" in n["groups"]:
        parts.append("HiddifyCode")
    if "igorek" in n["groups"]:
        parts.append("Игорек (Белый список)" if n["whitelist"] else "Игорек")
    for g, label in GROUP_LABELS.items():
        if g in n["groups"]:
            parts.append(label)
    return " + ".join(parts)


# ============================================================
# Страны: только готовые IPv4, один POST на ip-api
# ============================================================

def geo_batch(ips):
    try:
        req = urllib.request.Request(
            GEO_API, data=json.dumps(ips).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=GEO_TIMEOUT) as resp:
            if not (200 <= resp.status < 300):
                return False
            arr = json.loads(resp.read().decode("utf-8"))
        exp = time.time() + GEO_TTL
        for item in (arr if isinstance(arr, list) else []):
            if item and item.get("query"):
                GEO_CACHE[item["query"]] = {
                    "cc": item["countryCode"] if item.get("status") == "success" else None,
                    "exp": exp,
                }
        return True
    except Exception:
        return False


GEO_CACHE = {}


def resolve_countries(hosts):
    now = time.time()
    unique = list(OrderedDict.fromkeys(hosts))
    countries = {}
    misses = []
    ipv4 = domains = cached = 0

    for h in unique:
        if not is_ipv4(h):
            domains += 1
            countries[h] = None
            continue
        ipv4 += 1
        c = GEO_CACHE.get(h)
        if c and c["exp"] > now:
            cached += 1
            countries[h] = c["cc"]
        else:
            misses.append(h)

    sent = 0
    ok = False
    for i in range(0, len(misses), 100):
        batch = misses[i:i + 100]
        if geo_batch(batch):
            ok = True
        sent += len(batch)
        if i + 100 < len(misses):
            time.sleep(1.0)  # уважение к лимиту ip-api (45 req/min)

    for h in misses:
        c = GEO_CACHE.get(h)
        countries[h] = c["cc"] if (c and c["exp"] > time.time()) else None

    return {
        "countries": countries,
        "info": {"ipv4": ipv4, "cached": cached, "sent": sent, "ok": ok,
                 "domains": domains, "left": 0},
    }


# ============================================================
# URI -> узел Xray
# ============================================================

def read_params(d, host):
    net = normalize_net(d.get("type", "tcp"))
    sec = (d.get("security") or "none").lower()
    security = sec if sec in ("tls", "reality") else "none"
    fp_raw = (d.get("fp") or "").lower()
    return {
        "net": net, "security": security,
        "path": d.get("path") or "",
        "host_header": d.get("host") or "",
        "service_name": d.get("servicename") or d.get("service_name") or "",
        "sni": d.get("sni") or d.get("peer") or ("" if (is_ipv4(host) or ":" in host) else host),
        "alpn": split_list(d.get("alpn") or ""),
        "fp": fp_raw if fp_raw in FINGERPRINTS else FP_DEFAULT,
        "insecure": is_true(d.get("allowinsecure")) or is_true(d.get("insecure")),
        "pbk": d.get("pbk") or "",
        "sid": d.get("sid") or "",
        "spx": d.get("spx") or "",
    }


def build_stream_settings(n):
    s = {"network": n["net"], "security": n["security"]}
    if n["security"] == "tls":
        tls = {"allowInsecure": n["insecure"], "fingerprint": n["fp"]}
        if n["sni"]:
            tls["serverName"] = n["sni"]
        if n["alpn"]:
            tls["alpn"] = n["alpn"]
        s["tlsSettings"] = tls
    elif n["security"] == "reality":
        s["realitySettings"] = {
            "serverName": n["sni"], "fingerprint": n["fp"],
            "publicKey": n["pbk"], "shortId": n["sid"], "spiderX": n["spx"] or "/",
        }
    if n["net"] == "ws":
        ws = {"path": n["path"] or "/"}
        if n["host_header"]:
            ws["headers"] = {"Host": n["host_header"]}
        s["wsSettings"] = ws
    elif n["net"] == "grpc":
        s["grpcSettings"] = {"serviceName": n["service_name"]}
    elif n["net"] == "h2":
        h2 = {"path": n["path"] or "/"}
        hosts = split_list(n["host_header"])
        if hosts:
            h2["host"] = hosts
        s["httpSettings"] = h2
    elif n["net"] == "httpupgrade":
        hu = {"path": n["path"] or "/"}
        if n["host_header"]:
            hu["host"] = n["host_header"]
        s["httpupgradeSettings"] = hu
    return s


def parse_vless(main):
    u = urllib.parse.urlparse(main)
    host = strip_brackets(u.hostname or "")
    q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}
    p = read_params(q, host)
    p.update({"proto": "vless", "host": host, "port": int(u.port or 0),
              "id": safe_decode(u.username or ""), "flow": q.get("flow") or ""})
    return p


def parse_vmess(main):
    body = main[len("vmess://"):]
    if "@" in body:
        u = urllib.parse.urlparse(main)
        host = strip_brackets(u.hostname or "")
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}
        p = read_params(q, host)
        p.update({"proto": "vmess", "host": host, "port": int(u.port or 0),
                  "id": safe_decode(u.username or ""),
                  "alterId": int(q.get("alterId") or q.get("aid") or 0),
                  "cipher": q.get("encryption") or "auto"})
        return p
    j = json.loads(decode_base64_utf8(body))
    net = str(j.get("net", "tcp")).lower()
    if net == "tcp" and str(j.get("type", "")).lower() == "http":
        return None
    host = strip_brackets(str(j.get("add", "")))
    q = {
        "type": net,
        "security": "tls" if str(j.get("tls", "")).lower() == "tls" else "none",
        "sni": str(j.get("sni", "")), "alpn": str(j.get("alpn", "")),
        "fp": str(j.get("fp", "")), "path": str(j.get("path", "")),
        "host": str(j.get("host", "")), "servicename": str(j.get("path", "")),
    }
    p = read_params(q, host)
    p.update({"proto": "vmess", "host": host, "port": int(j.get("port") or 0),
              "id": str(j.get("id", "")), "alterId": int(j.get("aid") or 0),
              "cipher": j.get("scy") or "auto"})
    return p


def parse_trojan(main):
    u = urllib.parse.urlparse(main)
    host = strip_brackets(u.hostname or "")
    q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}
    if "security" not in q:
        q["security"] = "tls"
    p = read_params(q, host)
    p.update({"proto": "trojan", "host": host, "port": int(u.port or 0),
              "password": full_userinfo(u)})
    return p


def parse_ss(main):
    body = main[len("ss://"):].split("#", 1)[0]
    query = ""
    qi = body.find("?")
    if qi != -1:
        query = body[qi + 1:]
        body = body[:qi]
    plugin = "plugin" in urllib.parse.parse_qs(query)
    at = body.rfind("@")
    if at != -1:
        cred = safe_decode(body[:at])
        if ":" not in cred:
            cred = decode_base64_utf8(cred)
        i = cred.find(":")
        method, password = cred[:i], cred[i + 1:]
        hostport = body[at + 1:]
    else:
        decoded = decode_base64_utf8(body)
        at2 = decoded.rfind("@")
        cred = decoded[:at2]
        i = cred.find(":")
        method, password = cred[:i], cred[i + 1:]
        hostport = decoded[at2 + 1:]
    hostport = hostport.rstrip("/")
    hp = parse_host_port(hostport)
    return {"proto": "shadowsocks", "host": strip_brackets(hp[0]), "port": int(hp[1] or 0),
            "method": method, "password": password, "net": "tcp", "security": "none", "plugin": plugin}


def is_valid_node(n):
    if not n or not n.get("host") or not (0 < n.get("port", 0) <= 65535):
        return False
    if not n.get("net"):
        return False
    if n.get("plugin"):
        return False
    if n.get("proto") in ("vless", "vmess") and not n.get("id"):
        return False
    if n.get("proto") in ("trojan", "shadowsocks") and not n.get("password"):
        return False
    if n.get("proto") == "shadowsocks" and not n.get("method"):
        return False
    if n.get("security") == "reality" and (not n.get("pbk") or not n.get("sni")):
        return False
    return True


def xray_node_from_key(key):
    idx = key.find("://")
    if idx == -1:
        return None
    scheme = key[:idx].lower()
    if scheme not in XRAY_PROTOCOLS:
        return None
    try:
        if scheme == "vless":
            n = parse_vless(key)
        elif scheme == "vmess":
            n = parse_vmess(key)
        elif scheme == "trojan":
            n = parse_trojan(key)
        elif scheme == "ss":
            n = parse_ss(key)
        else:
            return None
        return n if is_valid_node(n) else None
    except Exception:
        return None


def to_xray_outbound(n, tag):
    addr = {"address": n["host"], "port": n["port"]}
    if n["proto"] == "vless":
        user = {"id": n["id"], "encryption": "none"}
        if n.get("flow") and n["net"] == "tcp" and n["security"] != "none":
            user["flow"] = n["flow"]
        return {"tag": tag, "protocol": "vless",
                "settings": {"vnext": [{**addr, "users": [user]}]},
                "streamSettings": build_stream_settings(n)}
    if n["proto"] == "vmess":
        user = {"id": n["id"], "alterId": n.get("alterId", 0) or 0, "security": n.get("cipher") or "auto"}
        return {"tag": tag, "protocol": "vmess",
                "settings": {"vnext": [{**addr, "users": [user]}]},
                "streamSettings": build_stream_settings(n)}
    if n["proto"] == "trojan":
        return {"tag": tag, "protocol": "trojan",
                "settings": {"servers": [{**addr, "password": n["password"]}]},
                "streamSettings": build_stream_settings(n)}
    return {"tag": tag, "protocol": "shadowsocks",
            "settings": {"servers": [{**addr, "method": n["method"], "password": n["password"]}]}}


def pick_xray_nodes(candidates, sort_by_stability):
    order = (sorted(candidates, key=lambda n: -len(n["sources"]))
             if sort_by_stability else shuffle(candidates))
    picked = []
    for n in order:
        if len(picked) >= MAX_PER_PROFILE:
            break
        if n["xray"] is None:
            n["xray"] = xray_node_from_key(n["key"])
        if n["xray"]:
            picked.append(n)
    return picked


def build_xray_profile(p, lst):
    proxies = []
    for i, n in enumerate(lst):
        label = "".join(f"{n['real']} {n['name'] or 'Server'}")[:40]
        proxies.append(to_xray_outbound(n["xray"], "%s%d %s" % (p["prefix"], i, label)))

    balancer_tag = "balancer-%s" % p["key"]
    balancer = {"tag": balancer_tag, "selector": [p["prefix"]], "strategy": p["strategy"]}
    if p.get("fallbackTag"):
        balancer["fallbackTag"] = p["fallbackTag"]

    rules = []
    if p.get("domains"):
        rule = {"type": "field", "domain": p["domains"], "balancerTag": balancer_tag}
        if p.get("network"):
            rule["network"] = p["network"]
        rules.append(rule)
    rules.append({"type": "field", "domain": RU_DIRECT_DOMAINS, "outboundTag": "direct"})
    rules.append({"type": "field", "ip": RU_DIRECT_IPS, "outboundTag": "direct"})
    rules.append(
        {"type": "field", "network": "tcp,udp",
         "balancerTag": balancer_tag} if p.get("catchAll")
        else {"type": "field", "network": "tcp,udp", "outboundTag": "direct"})

    return {
        "remarks": p["remarks"],
        "log": {"loglevel": "warning"},
        "inbounds": [
            {"tag": "socks-in", "listen": "127.0.0.1", "port": 10808, "protocol": "socks",
             "settings": {"auth": "noauth", "udp": True},
             "sniffing": {"enabled": True, "destOverride": ["http", "tls"]}},
            {"tag": "http-in", "listen": "127.0.0.1", "port": 10809, "protocol": "http",
             "sniffing": {"enabled": True, "destOverride": ["http", "tls"]}},
        ],
        "outbounds": proxies + [
            {"tag": "direct", "protocol": "freedom"},
            {"tag": "block", "protocol": "blackhole"},
        ],
        "burstObservatory": {
            "subjectSelector": [p["prefix"]],
            "pingConfig": {"destination": PING_DESTINATION, "interval": "2m",
                           "sampling": 3, "timeout": "5s"}},
        "routing": {"domainStrategy": "AsIs", "rules": rules, "balancers": [balancer]},
    }


# ============================================================
# Формирование ответов
# ============================================================

def display_uri(key, name):
    if key.lower().startswith("vmess://"):
        try:
            j = json.loads(decode_base64_utf8(key[len("vmess://"):]))
            j["ps"] = name
            return "vmess://" + encode_base64_utf8(json.dumps(j))
        except Exception:
            pass
    return "%s#%s" % (key, urllib.parse.quote(name))


def diag_lines(results):
    lines = []
    for r in results:
        wl = " (белый список)" if r["source"].get("isWhitelist") else ""
        line = ("# %s | %s%s | host: %s | HTTP: %s | символов: %d | формат: %s | "
                "узлов: %d | добавлено: %d" % (
                    r["source"]["id"], r["source"]["author"], wl, r["host"], r["status"],
                    r["chars"], r["format"], len(r["uris"]), r["added"]))
        if r["error"]:
            line += " | ошибка: %s" % r["error"]
        lines.append(line)
    return lines


def build_text_response(nodes, results, geo_stats):
    uris = [display_uri(n["key"], n["display"]) for n in nodes]
    return "\n".join([
        "#profile-title: Unified Auto VPN (HiddifyCode + Igorek)",
        "#profile-update-interval: 1",
        "# ===== Диагностика источников =====",
        "# Время: %s" % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        *diag_lines(results),
        "# GEO: %s" % geo_stats,
        "# Итого уникальных узлов: %d" % len(nodes),
        "# ======================================",
        *uris,
    ]) + "\n"


def select_text_nodes(nodes, results, geo_stats):
    """Все узлы белого списка без обрезки; затем узлы обычного пула
    в случайном порядке, пока размер текста не достигнет TEXT_BUDGET_BYTES."""
    whitelist = [n for n in nodes if n["whitelist"]]
    normal = [n for n in nodes if not n["whitelist"]]
    random.shuffle(normal)

    # Размер текста растёт ровно на len(строка)+1 на каждый узел
    selected = list(whitelist)
    size = len(build_text_response(selected, results, geo_stats).encode("utf-8"))
    wl_size = size
    if size > TEXT_BUDGET_BYTES:
        sys.stderr.write("ПРЕДУПРЕЖДЕНИЕ: белый список %d байт больше бюджета %d\n"
                         % (size, TEXT_BUDGET_BYTES))
    for n in normal:
        line_size = len(display_uri(n["key"], n["display"]).encode("utf-8")) + 1
        if size + line_size > TEXT_BUDGET_BYTES:
            break
        selected.append(n)
        size += line_size
    return selected, wl_size, len(whitelist), len(normal)


def build_json_response(nodes, results, geo_stats):
    profiles = []
    counts = []
    for p in PROFILES:
        lst = pick_xray_nodes([n for n in nodes if p["pool"](n)], p.get("sortByStability"))
        counts.append("%s=%d" % (p["key"], len(lst)))
        if lst:
            profiles.append(build_xray_profile(p, lst))
    return profiles, counts


# ============================================================
# main
# ============================================================

def main():
    root = os.path.dirname(os.path.abspath(__file__))
    results = fetch_all(SOURCES)
    nodes = collect_nodes(results)

    geo = {"countries": {}, "info": {"ipv4": 0, "cached": 0, "sent": 0, "ok": False, "domains": 0, "left": 0}}
    try:
        geo = resolve_countries([n["host"] for n in nodes])
    except Exception as e:
        sys.stderr.write("GEO error: %s\n" % sanitize(e))

    no_country = warp_count = 0
    for n in nodes:
        n["cc"] = geo["countries"].get(n["host"])
        if not n["cc"]:
            no_country += 1
        n["warp"] = is_ipv4(n["host"]) and in_warp(n["host"])
        if n["warp"]:
            warp_count += 1
        n["real"] = flag_of(n["cc"])
        n["declared"] = declared_flag(n["name"])
        n["author"] = author_label(n)
        n["display"] = "[Автор: %s | Реал: %s | Заявл: %s] %s" % (
            n["author"], n["real"], n["declared"], n["name"] or "Server")

    g = geo["info"]
    geo_stats = ("IPv4: %d (кэш %d, в запросе %d, ip-api %s) | домены без DNS: %d | "
                 "без страны: %d | WARP-диапазон: %d" % (
                     g["ipv4"], g["cached"], g["sent"],
                     ("ok" if g["ok"] else ("ошибка или таймаут" if g["sent"] else "не нужен")),
                     g["domains"], no_country, warp_count))

    selected, wl_size, wl_count, normal_count = select_text_nodes(nodes, results, geo_stats)
    text = build_text_response(selected, results, geo_stats)
    text_bytes = text.encode("utf-8")
    b64 = base64.b64encode(text_bytes).decode("ascii") + "\n"
    with open(os.path.join(root, "sub.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(root, "sub_b64.txt"), "w", encoding="utf-8") as f:
        f.write(b64)
    print("Лимит: whitelist %d узлов (%d байт), в файл вошло %d из %d обычных узлов"
          % (wl_count, wl_size, len(selected) - wl_count, normal_count))
    print("Размер: sub.txt %d байт, sub_b64.txt %d байт (лимит 4194304)"
          % (len(text_bytes), len(b64.encode("ascii"))))

    profiles, counts = build_json_response(nodes, results, geo_stats)
    with open(os.path.join(root, "config.json"), "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("Итого уникальных узлов: %d" % len(nodes))
    print("GEO: %s" % geo_stats)
    print("Профилей Xray: %d/%d (%s)" % (len(profiles), len(PROFILES), ";".join(counts)))
    for line in diag_lines(results):
        print(line)
    print("Файлы записаны: sub.txt, sub_b64.txt, config.json")


if __name__ == "__main__":
    main()
