"""ploxOS v4.67 (Mira) — 鸿蒙 / OpenHarmony HAP 兼容层（Phase 2.5：多语言资源 + 批量兼容报告 + ArkTS 静态诊断）。

定位：安全解析与安装 HarmonyOS/OpenHarmony `.hap` 包，提取 module.json / config.json
元数据、Ability、权限与图标，生成桌面启动入口，并为带 Web 页面资源的包提供
WebAbility 兼容运行；解码官方 resources.index 字符串表并静态分析 ArkTS 字节码
（页面/模块/系统 Kit/ArkUI 组件）；对仅含 ArkTS 字节码（ets/modules.abc）或 ARM64
原生库的包给出明确的兼容性说明页，不虚称已具备完整 ArkTS/ArkUI 运行时。
"""
import hashlib
import html
import json
import mimetypes
import os
import re
import shutil
import stat
import struct
import subprocess
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from urllib.parse import quote

MAX_HAP_BYTES = 512 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 1024 * 1024 * 1024
MAX_ENTRIES = 20000
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_ICON_BYTES = 2 * 1024 * 1024
MAX_ABILITIES = 60
MAX_PERMISSIONS = 120
_LOCK = threading.RLock()
_BUNDLE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,126}$")
_BAD_BUNDLE_PARTS = {"", ".", ".."}

NOTE = ("Phase 2.5：支持任意架构（含 ARM64 / arm64-v8a）HAP 的安全解析、安装/卸载、Ability 元数据、图标与桌面入口，"
        "解码官方编译资源表 resources.index（应用名、标签、权限说明）并支持 default / zh / en 等多语言资源切换，"
        "支持目录批量 HAP 兼容性报告（Markdown / JSON，仅静态扫描），静态识别 ArkTS 页面/模块/系统 Kit/ArkUI 组件；"
        "带 Web 页面资源的包可通过内置浏览器以 WebAbility 兼容模式运行；"
        "ARM64 等原生库随包完整落盘，原生 ArkTS/ArkUI（ets/modules.abc）字节码执行与 ARM64 原生库运行时仍未接入，"
        "ArkTS 包仅提供静态诊断与离线兼容性说明页，不虚称已运行官方应用。")


def _clean_text(value, limit=200):
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]+", "", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value[:limit]


def _safe_int(value, default=0):
    try:
        n = int(value)
        return max(0, min(n, 2147483647))
    except Exception:
        return default


def _app_root():
    override = os.environ.get("PLOXOS_APP_ROOT")
    if override:
        return override
    if os.path.isdir("/opt"):
        return "/opt/nova-apps"
    home = os.environ.get("PLOXOS_HOME") or os.path.expanduser("~")
    return os.path.join(home, ".nova-apps")


def ohos_root():
    override = os.environ.get("PLOXOS_OHOS_ROOT")
    if override:
        return override
    return os.path.join(_app_root(), "ohos")


def apps_dir():
    return os.path.join(ohos_root(), "apps")


def valid_bundle(bundle):
    if not isinstance(bundle, str):
        return False
    bundle = bundle.strip()
    if not bundle or bundle in _BAD_BUNDLE_PARTS or len(bundle) > 128:
        return False
    if not _BUNDLE_RE.match(bundle):
        return False
    return all(p not in _BAD_BUNDLE_PARTS for p in bundle.split("."))


def _norm_zip_name(name):
    if not isinstance(name, str) or not name or name.startswith("/") or "\\" in name or "\x00" in name:
        return ""
    parts = []
    for seg in name.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            return ""
        parts.append(seg)
    return "/".join(parts)


def _zip_safety(zf):
    """Validate zip entries before any read/extract. Returns (ok, error, info)."""
    infos = []
    total = 0
    seen = set()
    for info in zf.infolist():
        norm = _norm_zip_name(info.filename)
        if not norm:
            return False, "压缩包包含非法路径：" + _clean_text(info.filename, 120), {}
        if norm in seen:
            return False, "压缩包包含重复条目：" + _clean_text(norm, 120), {}
        seen.add(norm)
        if info.flag_bits & 0x1:
            return False, "不支持加密的 HAP 包", {}
        mode = (info.external_attr >> 16) & 0xFFFF
        if mode:
            ftype = stat.S_IFMT(mode)
            if ftype == stat.S_IFLNK:
                return False, "压缩包包含符号链接，已拒绝：" + _clean_text(norm, 120), {}
            if ftype not in (0, stat.S_IFREG, stat.S_IFDIR):
                return False, "压缩包包含特殊文件，已拒绝：" + _clean_text(norm, 120), {}
        total += max(0, int(info.file_size or 0))
        if len(infos) >= MAX_ENTRIES:
            return False, "HAP 文件条目过多（上限 %d）" % MAX_ENTRIES, {}
        if total > MAX_UNCOMPRESSED_BYTES:
            return False, "HAP 解压后体积超过上限（%d MB）" % (MAX_UNCOMPRESSED_BYTES // (1024 * 1024)), {}
        infos.append({"norm": norm, "is_dir": info.is_dir(), "size": int(info.file_size or 0), "info": info})
    return True, "", {"entries": infos, "total": total, "names": seen}


def _read_zip_bytes(zf, info, limit):
    if int(info.file_size or 0) > limit:
        raise ValueError("文件超过大小限制")
    with zf.open(info, "r") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("文件超过大小限制")
    return data


def _load_manifest(zf, safety):
    names = {e["norm"]: e for e in safety["entries"] if not e["is_dir"]}
    # Stage model prefers module.json at root; allow nested single-directory HAP too.
    mod_candidates = sorted([n for n in names if n == "module.json" or n.endswith("/module.json")],
                            key=lambda x: (x.count("/"), len(x), x))
    if mod_candidates:
        e = names[mod_candidates[0]]
        raw = _read_zip_bytes(zf, e["info"], MAX_MANIFEST_BYTES)
        return "stage", _decode_json(raw, "module.json"), names
    cfg_candidates = sorted([n for n in names if n == "config.json" or n.endswith("/config.json")],
                            key=lambda x: (x.count("/"), len(x), x))
    if cfg_candidates:
        e = names[cfg_candidates[0]]
        raw = _read_zip_bytes(zf, e["info"], MAX_MANIFEST_BYTES)
        return "fa", _decode_json(raw, "config.json"), names
    raise ValueError("HAP 内未找到 module.json 或 config.json")


def _decode_json(raw, label):
    try:
        text = raw.decode("utf-8-sig")
    except Exception:
        try:
            text = raw.decode("utf-16")
        except Exception:
            raise ValueError("%s 不是可识别的文本 JSON" % label)
    try:
        obj = json.loads(text)
    except Exception as exc:
        raise ValueError("%s 不是有效的 JSON（可能为二进制/编译格式）：%s" % (label, _clean_text(str(exc), 120)))
    if not isinstance(obj, dict):
        raise ValueError("%s 顶层必须是 JSON 对象" % label)
    return obj


def _read_string_resources(zf, names):
    strings = {}
    cands = sorted([n for n in names if n.endswith("/element/string.json") or n == "element/string.json"],
                   key=lambda x: (0 if "/base/" in x else 1, x))
    for n in cands:
        try:
            raw = _read_zip_bytes(zf, names[n]["info"], 1024 * 1024)
            obj = json.loads(raw.decode("utf-8-sig"))
            rows = obj.get("string") if isinstance(obj, dict) else None
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, dict):
                        key = _clean_text(row.get("name"), 80)
                        val = _clean_text(row.get("value"), 300)
                        if key and val and key not in strings:
                            strings[key] = val
        except Exception:
            continue
    return strings


def _decode_locale_pair(value):
    """Decode OpenHarmony restool language/region uint32 (bytes are stored reversed in pairs)."""
    try:
        raw = struct.pack("<I", int(value) & 0xFFFFFFFF)[:2]
        if raw[0] == 0 and raw[1] == 0:
            return ""
        txt = raw[::-1].decode("ascii", "ignore").strip("\x00")
        return txt if re.match(r"^[A-Za-z]{2}$", txt) else ""
    except Exception:
        return ""


def _locale_label(params):
    """Return canonical locale label (default / zh-CN / zh / en-US / en) for a Restool config."""
    if not params:
        return "default"
    lang = region = ""
    for ktype, kvalue in params:
        if ktype == 0:
            lang = _decode_locale_pair(kvalue).lower()
        elif ktype == 1:
            region = _decode_locale_pair(kvalue).upper()
    if lang and region:
        return "%s-%s" % (lang, region)
    if lang:
        return lang
    return "default"


def _locale_rank(locale):
    """Chinese-first default preference retained from Phase 2, with explicit locale ordering."""
    loc = locale or "default"
    if loc in ("zh-CN", "zh"):
        return (0, 0)
    if loc == "default":
        return (1, 0)
    if loc.startswith("zh-"):
        return (1, 1)
    if loc == "en":
        return (2, 0)
    if loc.startswith("en-"):
        return (2, 1)
    return (3, loc)


def _locale_sort_key(locale):
    order = {"default": 0, "zh-CN": 1, "zh": 2, "en": 3, "en-US": 4}
    return (order.get(locale, 50), locale)


def _parse_index_buffer_all(buf):
    """Decode compiled OpenHarmony resources.index (Restool legacy format).

    Returns {"strings": best-map, "locales": [...], "strings_by_locale": {locale: {name: value}}}.
    Bounded and defensive: malformed tables yield empty maps.
    """
    empty = {"strings": {}, "locales": [], "strings_by_locale": {}}
    if not isinstance(buf, (bytes, bytearray)) or len(buf) < 144 or len(buf) > 8 * 1024 * 1024:
        return empty
    if not bytes(buf[:8]).startswith(b"Restool"):
        return empty
    mv = memoryview(buf)
    total = len(buf)
    try:
        file_size, block_count = struct.unpack_from("<II", buf, 128)
    except struct.error:
        return empty
    if file_size > total or block_count <= 0 or block_count > 512:
        return empty
    pos = 136
    configs = {}
    for _ in range(block_count):
        if pos + 12 > total or bytes(buf[pos:pos + 4]) != b"KEYS":
            return empty
        off, key_count = struct.unpack_from("<II", buf, pos + 4)
        pos += 12
        if key_count > 64 or pos + key_count * 8 > total:
            return empty
        params = []
        for _ in range(key_count):
            ktype, kvalue = struct.unpack_from("<II", buf, pos)
            pos += 8
            params.append((ktype, kvalue))
        configs[off] = params
    id_blocks = []
    for _ in range(block_count):
        if pos + 8 > total or bytes(buf[pos:pos + 4]) != b"IDSS":
            return empty
        blk_off = pos
        id_count = struct.unpack_from("<I", buf, pos + 4)[0]
        pos += 8
        if id_count > 100000 or pos + id_count * 8 > total:
            return empty
        entries = []
        for _ in range(id_count):
            rid, roff = struct.unpack_from("<II", buf, pos)
            pos += 8
            entries.append((rid, roff, blk_off))
        id_blocks.append(entries)

    by_locale = {}
    for entries in id_blocks:
        locale = _locale_label(configs.get(entries[0][2]) if entries else None)
        lmap = by_locale.setdefault(locale, {})
        for rid, roff, blk_off in entries:
            if roff + 12 > total or len(lmap) >= 600:
                continue
            try:
                rec_size, res_type, rec_id = struct.unpack_from("<III", buf, roff)
                if rec_size < 8 or roff + 4 + rec_size > total:
                    continue
                p = roff + 12
                if p + 2 > total:
                    continue
                value_size = struct.unpack_from("<H", buf, p)[0]
                p += 2
                if value_size > rec_size or p + value_size + 2 > total:
                    continue
                raw_val = bytes(buf[p:p + value_size])
                p += value_size
                name_size = struct.unpack_from("<H", buf, p)[0]
                p += 2
                if name_size > rec_size or p + name_size > total:
                    continue
                raw_name = bytes(buf[p:p + name_size])
                name = raw_name.split(b"\x00", 1)[0].decode("utf-8", "replace").strip()
                if not name or not re.match(r"^[A-Za-z0-9_.$-]{1,120}$", name):
                    continue
                if res_type != 9:  # ResType::STRING
                    continue
                val = raw_val.split(b"\x00", 1)[0].decode("utf-8", "replace")
                val = _clean_text(val, 600)
                if not val or name in lmap:
                    continue
                lmap[name] = val
            except Exception:
                continue
    if not by_locale:
        return empty
    # Per-key best selection using the Phase 2 Chinese-first ranking.
    found = {}
    for locale, lmap in by_locale.items():
        rank = _locale_rank(locale)
        for name, val in lmap.items():
            cur = found.get(name)
            if cur is None or rank < cur[0]:
                found[name] = (rank, val)
    locales = sorted(by_locale.keys(), key=_locale_sort_key)
    # Keep exposed locale maps bounded.
    trimmed = {}
    for loc in locales:
        items = list(by_locale[loc].items())[:400]
        trimmed[loc] = {k: v for k, v in items}
    return {
        "strings": {k: v[1] for k, v in found.items()},
        "locales": locales,
        "strings_by_locale": trimmed,
    }


def _parse_index_buffer(buf):
    """Decode compiled resources.index into the default-preferred string map (compat wrapper)."""
    return _parse_index_buffer_all(buf).get("strings", {})


def _read_index_resources_all(zf, names):
    cands = sorted([n for n in names if n == "resources.index" or n.endswith("/resources.index")],
                   key=lambda x: (0 if x == "resources.index" else 1, x.count("/"), x))
    for n in cands[:3]:
        try:
            raw = _read_zip_bytes(zf, names[n]["info"], 8 * 1024 * 1024)
            parsed = _parse_index_buffer_all(raw)
            if parsed.get("strings"):
                return parsed
        except Exception:
            continue
    return {"strings": {}, "locales": [], "strings_by_locale": {}}


def _read_index_resources(zf, names):
    return _read_index_resources_all(zf, names).get("strings", {})


def _read_profile_pages(zf, names, pages_ref):
    prof = ""
    text = _clean_text(pages_ref, 160)
    for prefix in ("$profile:", "${profile:", "profile:"):
        if text.startswith(prefix):
            prof = text[len(prefix):].rstrip("}")
            break
    if not prof:
        prof = "main_pages"
    if not re.match(r"^[A-Za-z0-9_.-]{1,80}$", prof):
        return []
    cands = [n for n in names if n == "resources/base/profile/%s.json" % prof or
             n.endswith("/resources/base/profile/%s.json" % prof)]
    if not cands:
        cands = [n for n in names if n.endswith("/base/profile/main_pages.json") or n == "resources/base/profile/main_pages.json"]
    for n in sorted(cands, key=lambda x: (x.count("/"), x))[:2]:
        try:
            raw = _read_zip_bytes(zf, names[n]["info"], 256 * 1024)
            obj = json.loads(raw.decode("utf-8-sig"))
            rows = obj.get("src") if isinstance(obj, dict) else None
            out = []
            for row in (rows if isinstance(rows, list) else []):
                val = _clean_text(row, 160)
                if val and val not in out:
                    out.append(val)
                if len(out) >= 40:
                    break
            if out:
                return out
        except Exception:
            continue
    return []


_ARKUI_TOKENS = (
    "Column", "Row", "Text", "Button", "Image", "List", "ListItem", "Stack", "Flex", "Grid",
    "GridItem", "Tabs", "TabContent", "Swiper", "Canvas", "TextInput", "Toggle", "Slider",
    "Progress", "Scroll", "ForEach", "Navigator", "Component", "Entry", "State", "Prop",
    "Link", "Builder", "Styles", "Extend", "Observed", "ObjectLink", "Provide", "Consume",
    "AppStorage", "LocalStorage", "Router", "animateTo",
)
_ARKTS_SYS_RE = re.compile(r"@(?:ohos|system)[.:][A-Za-z0-9_]+(?:[.:][A-Za-z0-9_]+){0,5}")
_ARKTS_MOD_RE = re.compile(r"[A-Za-z0-9_.-]+/entry/ets/[A-Za-z0-9_./-]+")


def _inspect_arkts(zf, names, bundle="", pages_ref=""):
    """Static ArkTS bytecode introspection (does NOT execute Panda bytecode)."""
    candidates = sorted([n for n in names if n.endswith("ets/modules.abc") or n.endswith("/modules.abc") or n == "modules.abc"],
                        key=lambda x: (0 if x.endswith("ets/modules.abc") else 1, x.count("/"), x))
    info = {
        "format": "PANDA", "executable": False, "bytecode_entry": "", "bytecode_bytes": 0,
        "modules": [], "module_count": 0, "kits": [], "ui_components": [],
        "pages_declared": _read_profile_pages(zf, names, pages_ref), "analysis": "static_metadata",
    }
    if not candidates:
        return info
    entry = candidates[0]
    info["bytecode_entry"] = entry
    try:
        info["bytecode_bytes"] = _safe_int(names[entry]["info"].file_size, 0)
    except Exception:
        pass
    try:
        raw = _read_zip_bytes(zf, names[entry]["info"], 16 * 1024 * 1024)
    except Exception:
        return info
    if raw[:8].startswith(b"PANDA"):
        info["format"] = "PANDA"
    else:
        info["format"] = "unknown"
    strings = []
    for m in re.finditer(rb"[\x20-\x7e]{4,}", raw[:8 * 1024 * 1024]):
        try:
            strings.append(m.group(0).decode("ascii", "ignore"))
        except Exception:
            pass
    mods, kits, tokens = [], set(), set()
    blob = "\n".join(strings)
    for m in _ARKTS_MOD_RE.finditer(blob):
        val = m.group(0)
        if bundle:
            idx = val.find(bundle)
            if idx < 0:
                continue
            val = val[idx:]
        val = _clean_text(val.rstrip("."), 220)
        if val and val not in mods:
            mods.append(val)
        if len(mods) >= 32:
            break
    for m in _ARKTS_SYS_RE.finditer(blob):
        val = _clean_text(m.group(0).replace(":", "."), 120)
        if val:
            kits.add(val)
    joined = set(strings)
    for tok in _ARKUI_TOKENS:
        if tok in joined:
            tokens.add(tok)
    info["modules"] = mods[:32]
    info["module_count"] = len(mods)
    info["kits"] = sorted(kits)[:32]
    info["ui_components"] = [t for t in _ARKUI_TOKENS if t in tokens][:32]
    return info


def _resolve_ref(value, strings):
    text = _clean_text(value, 200)
    if not text:
        return ""
    for prefix in ("$string:", "${string:", "string:"):
        if text.startswith(prefix):
            key = text[len(prefix):].rstrip("}")
            return _clean_text(strings.get(key, ""), 200)
    return text


def _find_icon(names, app_ref, ability_refs):
    refs = []
    for r in [app_ref] + list(ability_refs or []):
        if isinstance(r, str) and r.strip():
            refs.append(r.strip())
    refs += ["$media:app_icon", "$media:icon", "$media:ic_launcher"]
    media = sorted([n for n in names if "/media/" in n and re.search(r"\.(png|webp|jpe?g|svg)$", n, re.I)])
    for ref in refs:
        base = ""
        if ref.startswith("$media:"):
            base = ref[7:]
        elif ref.startswith("${media:"):
            base = ref[8:].rstrip("}")
        elif "/" not in ref and "." not in ref:
            base = ref
        if not base:
            continue
        base = re.sub(r"\.(png|webp|jpe?g|svg)$", "", base, flags=re.I)
        for n in media:
            stem = re.sub(r"\.(png|webp|jpe?g|svg)$", "", n.split("/")[-1], flags=re.I)
            if stem == base and ("/base/" in n or not any("/en" in n or "/zh" in n for n in [n])):
                return n
        for n in media:
            if n.endswith("/" + base + ".png") or n.endswith("/" + base + ".webp") or n.endswith("/" + base + ".svg"):
                return n
    return media[0] if media else ""


def _pick_web_entry(names):
    htmls = sorted([n for n in names if n.startswith("resources/rawfile/") and n.lower().endswith((".html", ".htm"))],
                   key=lambda n: (n.count("/"), len(n), n))
    if not htmls:
        return ""
    for pref in ("resources/rawfile/index.html", "resources/rawfile/www/index.html",
                 "resources/rawfile/web/index.html", "resources/rawfile/h5/index.html"):
        if pref in names:
            return pref
    return htmls[0]


def _normalize_abilities(raw_list, strings):
    out = []
    if not isinstance(raw_list, list):
        return out
    for ab in raw_list:
        if not isinstance(ab, dict):
            continue
        name = _clean_text(ab.get("name"), 160)
        if not name:
            continue
        skills = []
        raw_skills = ab.get("skills")
        if isinstance(raw_skills, list):
            for sk in raw_skills[:20]:
                if not isinstance(sk, dict):
                    continue
                actions = [_clean_text(x, 80) for x in (sk.get("actions") or [])[:20] if _clean_text(x, 80)]
                entities = [_clean_text(x, 80) for x in (sk.get("entities") or [])[:20] if _clean_text(x, 80)]
                skills.append({"actions": actions, "entities": entities})
        raw_label = _clean_text(ab.get("label"), 200)
        raw_desc = _clean_text(ab.get("description"), 200)
        out.append({
            "name": name,
            "label": _resolve_ref(raw_label, strings) or name,
            "label_ref": raw_label,
            "type": _clean_text(ab.get("type") or "page", 40) or "page",
            "src_entry": _clean_text(ab.get("srcEntry") or ab.get("uri") or "", 240),
            "description": _resolve_ref(raw_desc, strings),
            "description_ref": raw_desc,
            "exported": bool(ab.get("exported", True)),
            "icon": _clean_text(ab.get("icon") or "", 120),
            "skills": skills,
        })
        if len(out) >= MAX_ABILITIES:
            break
    return out


def _normalize_permissions(raw_list, strings):
    out = []
    if not isinstance(raw_list, list):
        return out
    for p in raw_list:
        reason_ref = ""
        if isinstance(p, str):
            name = _clean_text(p, 160)
            reason = ""
        elif isinstance(p, dict):
            name = _clean_text(p.get("name"), 160)
            reason_ref = _clean_text(p.get("reason"), 200)
            reason = _resolve_ref(reason_ref, strings)
        else:
            continue
        if name:
            out.append({"name": name, "reason": reason, "reason_ref": reason_ref})
        if len(out) >= MAX_PERMISSIONS:
            break
    # dedupe while preserving order
    seen, uniq = set(), []
    for p in out:
        if p["name"] not in seen:
            seen.add(p["name"])
            uniq.append(p)
    return uniq[:MAX_PERMISSIONS]


def _parse_manifest(kind, data, strings, names):
    app = data.get("app") if isinstance(data.get("app"), dict) else {}
    if kind == "stage":
        module = data.get("module") if isinstance(data.get("module"), dict) else {}
        modules = [module]
    else:
        raw_mod = data.get("module")
        if isinstance(raw_mod, dict):
            modules = [raw_mod]
        elif isinstance(raw_mod, list):
            modules = [m for m in raw_mod if isinstance(m, dict)]
        else:
            modules = []
    main_mod = modules[0] if modules else {}
    bundle = _clean_text(app.get("bundleName") or main_mod.get("bundleName") or
                         main_mod.get("package") or data.get("bundleName"), 128)
    if not valid_bundle(bundle):
        raise ValueError("HAP 的 bundleName 缺失或非法：" + _clean_text(bundle, 80))
    version_name = _clean_text(app.get("versionName") or data.get("versionName"), 60) or "0"
    version_code = _safe_int(app.get("versionCode") or main_mod.get("versionCode") or data.get("versionCode"), 0)
    strings_map = strings
    app_name = _resolve_ref(app.get("label"), strings_map)
    if not app_name:
        app_name = _resolve_ref(main_mod.get("name"), strings_map)
    if not app_name:
        app_name = bundle.split(".")[-1]
    abilities = []
    permissions = []
    pages = ""
    main_element = ""
    module_types = []
    device_types = []
    for m in modules:
        module_types.append(_clean_text(m.get("type") or "", 40))
        if not pages:
            pv = m.get("pages")
            if isinstance(pv, str):
                pages = _clean_text(pv, 200)
        if not main_element:
            main_element = _clean_text(m.get("mainElement") or "", 160)
        for dt in m.get("deviceTypes") or m.get("deviceType") or []:
            dt = _clean_text(dt, 40)
            if dt and dt not in device_types:
                device_types.append(dt)
        abilities.extend(_normalize_abilities(m.get("abilities"), strings_map))
        abilities.extend(_normalize_abilities(m.get("extensionAbilities"), strings_map))
        permissions.extend(_normalize_permissions(m.get("requestPermissions") or m.get("reqPermissions"), strings_map))
    # dedupe abilities by name
    seen_ab, uniq_ab = set(), []
    for ab in abilities:
        key = ab["name"]
        if key not in seen_ab:
            seen_ab.add(key)
            uniq_ab.append(ab)
    abilities = uniq_ab[:MAX_ABILITIES]
    seen_p, uniq_p = set(), []
    for p in permissions:
        if p["name"] not in seen_p:
            seen_p.add(p["name"])
            uniq_p.append(p)
    permissions = uniq_p[:MAX_PERMISSIONS]
    if not main_element and abilities:
        main_element = abilities[0]["name"]
    icon_refs = [app.get("icon")] + [ab.get("icon") for ab in abilities[:6]]
    icon_entry = _find_icon(names, app.get("icon"), icon_refs[1:])
    web_entry = _pick_web_entry(names)
    has_abc = any(n.endswith("ets/modules.abc") or n.endswith("/modules.abc") or n == "modules.abc" for n in names)
    libs = sorted({m.group(1) for n in names for m in [re.match(r"^libs/([^/]+)/", n)] if m})
    native_files = sorted(n for n in names if re.match(r"^libs/[^/]+/.+\.so$", n) and ".." not in n.split("/"))
    lib_note = ""
    if libs:
        lib_note = "；已识别原生库 ABI：%s（%d 个 .so，随包安全安装）" % (", ".join(libs[:6]), len(native_files))
    web_type = any(ab.get("type", "").lower() == "web" for ab in abilities) or any(t.lower() == "web" for t in module_types)
    if web_entry and (not has_abc or web_type):
        runtime = "web_ability"
        reason = "包内含 WebAbility 页面资源，可在内置浏览器兼容容器中运行" + lib_note
        supported = True
    elif has_abc:
        runtime = "arkts"
        reason = "检测到 ArkTS 字节码（ets/modules.abc）；Phase 2 已支持官方编译资源解码与 ArkTS 页面/模块/系统 Kit 静态诊断，但尚未接入 ArkTS/ArkUI 字节码执行运行时，仅提供包管理、元数据解析与兼容性说明" + lib_note
        supported = False
    elif libs:
        runtime = "native"
        reason = ("检测到原生库（%s）；支持安全安装、元数据解析与桌面入口登记，Phase 2 尚未接入原生库执行/转译运行时" % ", ".join(libs[:6])) + lib_note
        supported = False
    elif web_entry:
        runtime = "web_ability"
        reason = "包内含 Web 页面资源，可在内置浏览器兼容容器中运行"
        supported = True
    else:
        runtime = "metadata_only"
        reason = "未检测到可运行入口；当前仅支持元数据解析与兼容性预览"
        supported = False
    signed = any(n.upper().startswith("META-INF/") and n.upper().endswith((".SF", ".RSA", ".EC", ".DSA")) for n in names)
    return {
        "bundle_name": bundle, "app_name": app_name,
        "label_ref": _clean_text(app.get("label") or main_mod.get("name") or "", 200),
        "vendor": _clean_text(app.get("vendor") or data.get("vendor"), 120),
        "version_name": version_name, "version_code": version_code,
        "manifest_kind": kind, "manifest_file": "module.json" if kind == "stage" else "config.json",
        "min_api": _safe_int(app.get("minAPIVersion") or app.get("minAPI") or data.get("minAPIVersion"), 0),
        "target_api": _safe_int(app.get("targetAPIVersion") or app.get("targetAPI") or data.get("targetAPIVersion"), 0),
        "module_name": _clean_text(main_mod.get("name") or main_mod.get("distro").get("moduleName") if isinstance(main_mod.get("distro"), dict) else main_mod.get("name"), 120),
        "module_type": ", ".join([t for t in module_types if t]),
        "device_types": device_types[:12],
        "pages": pages, "main_element": main_element,
        "abilities": abilities, "permissions": permissions,
        "icon_entry": icon_entry, "web_entry": web_entry,
        "has_arkts": has_abc, "native_libs": libs[:12],
        "native_files": native_files[:24], "native_file_count": len(native_files),
        "runtime": runtime, "supported": supported, "runtime_reason": reason,
        "signed": signed,
    }


def _inspect_path(path):
    """Inspect an HAP file. No filesystem writes."""
    raw = os.path.expanduser(str(path or "").strip())
    if not raw:
        return {"ok": False, "error": "请提供 .hap 文件路径"}
    if len(raw) > 4096 or not raw.lower().endswith(".hap"):
        return {"ok": False, "error": "仅支持 .hap 格式的鸿蒙/OpenHarmony 应用包"}
    if not os.path.isfile(raw):
        return {"ok": False, "error": "找不到 HAP 文件：" + raw[:300]}
    try:
        size = os.path.getsize(raw)
    except OSError:
        return {"ok": False, "error": "无法读取 HAP 文件信息"}
    if size <= 0:
        return {"ok": False, "error": "HAP 文件为空"}
    if size > MAX_HAP_BYTES:
        return {"ok": False, "error": "HAP 文件超过大小上限（%d MB）" % (MAX_HAP_BYTES // (1024 * 1024))}
    h = hashlib.sha256()
    try:
        with open(raw, "rb") as f:
            while True:
                chunk = f.read(1024 * 1024)
                if not chunk:
                    break
                h.update(chunk)
    except OSError as exc:
        return {"ok": False, "error": "读取 HAP 失败：" + str(exc)[:120]}
    try:
        with zipfile.ZipFile(raw, "r") as zf:
            ok, err, safety = _zip_safety(zf)
            if not ok:
                return {"ok": False, "error": err}
            kind, data, names = _load_manifest(zf, safety)
            strings = _read_string_resources(zf, names)
            index_all = _read_index_resources_all(zf, names)
            index_strings = index_all.get("strings") or {}
            for _k, _v in index_strings.items():
                strings.setdefault(_k, _v)
            meta = _parse_manifest(kind, data, strings, names)
            arkts_info = _inspect_arkts(zf, names, meta.get("bundle_name") or "", meta.get("pages") or "")
            meta["resource_index"] = bool(index_strings)
            meta["resource_string_count"] = len(index_strings)
            meta["strings_by_locale"] = index_all.get("strings_by_locale") or {}
            meta["available_locales"] = index_all.get("locales") or []
            meta["locale"] = "default"
            meta["arkts_info"] = arkts_info
            meta["pages_declared"] = arkts_info.get("pages_declared") or []
            icon_bytes_meta = None
            icon_entry = meta.get("icon_entry") or ""
            if icon_entry and icon_entry in names:
                try:
                    icon_bytes_meta = _read_zip_bytes(zf, names[icon_entry]["info"], MAX_ICON_BYTES)
                except Exception:
                    icon_entry = ""
                    icon_bytes_meta = None
            meta["icon_entry"] = icon_entry
            meta["icon_size"] = len(icon_bytes_meta or b"")
            meta["media_icon_count"] = len([n for n in names if "/media/" in n and re.search(r"\.(png|webp|jpe?g|svg)$", n, re.I)])
            meta["hap_size"] = size
            meta["uncompressed_bytes"] = safety["total"]
            meta["entries_count"] = len(safety["entries"])
            meta["hap_sha256"] = h.hexdigest()
            meta["source_name"] = os.path.basename(raw)
            meta["_icon_bytes"] = icon_bytes_meta
            return {"ok": True, "inspect": meta}
    except zipfile.BadZipFile:
        return {"ok": False, "error": "不是有效的 HAP/ZIP 包"}
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:
        return {"ok": False, "error": "解析 HAP 失败：" + _clean_text(str(exc), 160)}


def _localize_meta(meta, locale=""):
    """Apply a locale from stored strings_by_locale to a copy of inspect metadata."""
    import copy as _copy
    out = _copy.deepcopy(meta)
    locales = list(out.get("available_locales") or [])
    sbl = out.get("strings_by_locale") or {}
    req = _clean_text(locale, 32)
    if not req or req == "auto":
        chosen = out.get("locale") if out.get("locale") in sbl else (locales[0] if locales else "default")
    elif req in sbl or req == "default":
        chosen = req
    else:
        # case-insensitive / language-only fallback: en-US -> en, zh -> zh-CN
        low = req.lower()
        cand = [l for l in locales if l.lower() == low]
        if not cand and "-" in low:
            cand = [l for l in locales if l.lower() == low.split("-")[0]]
        if not cand and low.startswith("zh"):
            cand = [l for l in locales if l.lower().startswith("zh")]
        chosen = cand[0] if cand else "default"
    out["locale"] = chosen
    out["available_locales"] = locales
    if chosen == "default":
        # "default" means Phase 2 Chinese-first automatic selection (keep _inspect_path values).
        return out
    base = dict(sbl.get("default") or {})
    sel = dict(sbl.get(chosen) or {})
    merged = dict(base)
    merged.update(sel)
    # Resolve from merged map, falling back to original resolved fields.
    if out.get("label_ref"):
        val = _resolve_ref(out.get("label_ref"), merged)
        if val:
            out["app_name"] = val
    for ab in out.get("abilities") or []:
        if ab.get("label_ref"):
            lv = _resolve_ref(ab.get("label_ref"), merged)
            ab["label"] = lv or ab.get("name") or ""
        if ab.get("description_ref"):
            dv = _resolve_ref(ab.get("description_ref"), merged)
            if dv:
                ab["description"] = dv
    for pm in out.get("permissions") or []:
        if pm.get("reason_ref"):
            rv = _resolve_ref(pm.get("reason_ref"), merged)
            if rv:
                pm["reason"] = rv
    return out


def inspect_hap(path, locale=""):
    r = _inspect_path(path)
    if not r.get("ok"):
        return r
    meta = r["inspect"]
    meta.pop("_icon_bytes", None)
    if locale:
        meta = _localize_meta(meta, locale)
    return {"ok": True, "inspect": meta}


def _atomic_write(path, data, mode=0o600):
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=d)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except Exception:
            pass


def _extract_zip(zf, safety, dest):
    base = os.path.realpath(dest)
    for e in safety["entries"]:
        norm = e["norm"]
        target = os.path.realpath(os.path.join(base, norm))
        if target != base and not target.startswith(base + os.sep):
            raise ValueError("压缩包路径越界：" + norm)
        if e["is_dir"]:
            os.makedirs(target, exist_ok=True)
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with zf.open(e["info"], "r") as src, open(target, "wb") as out:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        try:
            os.chmod(target, 0o644)
        except Exception:
            pass


def make_preview_html(meta):
    esc = html.escape
    name = esc(meta.get("app_name") or meta.get("bundle_name") or "鸿蒙应用")
    bundle = esc(meta.get("bundle_name") or "")
    version = esc("%s (%s)" % (meta.get("version_name") or "0", meta.get("version_code") or 0))
    runtime = meta.get("runtime") or "metadata_only"
    runtime_label = {
        "web_ability": "WebAbility（可兼容运行）",
        "arkts": "ArkTS / ArkUI（尚未接入原生运行时）",
        "native": "原生库（尚未接入转译运行时）",
        "metadata_only": "仅元数据 / 预览",
    }.get(runtime, runtime)
    reason = esc(meta.get("runtime_reason") or "")
    rows = []
    for _ai, ab in enumerate((meta.get("abilities") or [])[:30]):
        rows.append("<tr><td><b data-ab-label='%d'>%s</b><br><span class='sub'>%s</span></td><td><code>%s</code></td><td>%s</td></tr>" % (
            _ai, esc(ab.get("label") or ab.get("name") or ""), esc(ab.get("name") or ""),
            esc(ab.get("type") or "page"), esc(ab.get("src_entry") or "—")))
    abilities_html = "".join(rows) or "<tr><td colspan='3'>未声明 Ability</td></tr>"
    perms = meta.get("permissions") or []
    perms_html = ""
    if perms:
        perms_html = "<div class='chips'>" + "".join(
            "<span class='chip' data-perm='%d' title='%s'>%s</span>" % (_pi, esc(p.get("reason") or ""), esc(p.get("name") or ""))
            for _pi, p in enumerate(perms[:40])) + "</div>"
    else:
        perms_html = "<p class='sub'>未声明权限</p>"
    badge_cls = "ok" if meta.get("supported") else "warn"
    warning = ""
    if not meta.get("supported"):
        warning = ("<div class='notice'><b>兼容性提示</b><p>%s</p>"
                   "<p>当前兼容层已完成该包的安全安装、Ability/权限解析、官方编译资源解码和桌面入口登记。"
                   "完整运行仍需要后续版本接入 OpenHarmony ArkRuntime / ArkUI 或原生库兼容桥；"
                   "本页的 ArkTS 分析为静态诊断，不执行字节码。</p></div>" % reason)
    ark = meta.get("arkts_info") or {}
    pages_decl = meta.get("pages_declared") or ark.get("pages_declared") or []
    def _plain_list(items, limit=10):
        vals = [esc(str(x)) for x in (items or [])[:limit]]
        return "、".join(vals) if vals else "未检测到"
    arkts_panel = ""
    if meta.get("has_arkts"):
        arkts_panel = ("<div class='panel' id='arktsAnalysis'><h2>ArkTS 静态诊断（不执行字节码）</h2><table><tbody>"
                       "<tr><th>字节码入口</th><td><code>%s</code> · %s 字节 · 格式 %s</td></tr>"
                       "<tr><th>声明页面</th><td>%s</td></tr>"
                       "<tr><th>源码模块（%s）</th><td>%s</td></tr>"
                       "<tr><th>系统 Kit（%s）</th><td>%s</td></tr>"
                       "<tr><th>ArkUI 组件/装饰器（%s）</th><td>%s</td></tr>"
                       "<tr><th>执行状态</th><td>静态元数据；原生 ArkTS 字节码运行时尚未接入</td></tr>"
                       "</tbody></table></div>") % (
            esc(ark.get("bytecode_entry") or "—"), esc(str(ark.get("bytecode_bytes") or 0)),
            esc(ark.get("format") or "unknown"), esc(_plain_list(pages_decl, 16)),
            esc(str(ark.get("module_count") or 0)), esc(_plain_list(ark.get("modules"), 8)),
            esc(str(len(ark.get("kits") or []))), esc(_plain_list(ark.get("kits"), 10)),
            esc(str(len(ark.get("ui_components") or []))), esc(_plain_list(ark.get("ui_components"), 14)))
    res_label = ("已解码（%s 条字符串）" % esc(str(meta.get("resource_string_count") or 0))) if meta.get("resource_index") else "未检测到编译资源表"
    loc_map = meta.get("strings_by_locale") or {}
    avail = meta.get("available_locales") or (["default"] if loc_map else [])
    if not avail:
        avail = ["default"]
    cur_loc = meta.get("locale") if meta.get("locale") in avail else avail[0]
    loc_opts = "".join("<option value='%s'%s>%s</option>" % (
        esc(l), " selected" if l == cur_loc else "", esc("default（自动·中文优先）" if l == "default" else l)) for l in avail)
    loc_json = json.dumps(loc_map, ensure_ascii=False).replace("</", "<\\/")
    loc_list_json = json.dumps(avail, ensure_ascii=False).replace("</", "<\\/")
    init_payload = {
        "app": meta.get("app_name") or "",
        "appRef": meta.get("label_ref") or "",
        "abilities": [{"label": ab.get("label") or "", "labelRef": ab.get("label_ref") or "",
                       "desc": ab.get("description") or "", "descRef": ab.get("description_ref") or ""}
                      for ab in (meta.get("abilities") or [])[:30]],
        "permissions": [{"reason": pm.get("reason") or "", "reasonRef": pm.get("reason_ref") or ""}
                        for pm in (meta.get("permissions") or [])[:40]],
    }
    init_json = json.dumps(init_payload, ensure_ascii=False).replace("</", "<\\/")
    locale_script = """<script>
(function(){
  var LOC=%s, LOCALES=%s, INIT=%s;
  function $(id){return document.getElementById(id);}
  function pick(loc){var m={};var b=LOC['default']||{};for(var k in b)m[k]=b[k];var s=LOC[loc]||{};for(var k2 in s)m[k2]=s[k2];return m;}
  function keyOf(ref){if(!ref)return '';var m=/^\\$?\\{?string:([^}]+)\\}?$/.exec(ref);return m?m[1]:'';}
  function resolveText(ref,fallback,map){var k=keyOf(ref);if(!k)return fallback;var v=map[k];return (v===undefined||v===null||v==='')?fallback:v;}
  function apply(loc){
    var map=(loc==='default')?{}:pick(loc);
    var app=document.querySelector('[data-ref="app"]');
    if(app) app.textContent=(loc==='default')?INIT.app:resolveText(INIT.appRef,INIT.app,map);
    (INIT.abilities||[]).forEach(function(ab,i){
      var el=document.querySelector('[data-ab-label="'+i+'"]');
      if(el) el.textContent=(loc==='default')?ab.label:resolveText(ab.labelRef,ab.label,map);
    });
    (INIT.permissions||[]).forEach(function(pm,i){
      var el=document.querySelector('[data-perm="'+i+'"]');
      if(el){var r=(loc==='default')?pm.reason:resolveText(pm.reasonRef,pm.reason,map);el.title=r;}
    });
  }
  var sel=$('localeSel'); if(sel){sel.value=%s; sel.addEventListener('change',function(){apply(sel.value);});}
})();
</script>""" % (loc_json, loc_list_json, init_json, json.dumps(cur_loc))
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s · 鸿蒙兼容性说明</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif;color:#eef0ff;
background:radial-gradient(circle at 18%% 18%%,#3b3f94 0,transparent 42%%),radial-gradient(circle at 82%% 10%%,#7b3aa8 0,transparent 36%%),linear-gradient(145deg,#111326,#171a36 55%%,#0e1020)}
.wrap{max-width:980px;margin:0 auto;padding:44px 30px 56px}
.hero{display:flex;gap:22px;align-items:center;margin-bottom:26px}
.logo{width:76px;height:76px;border-radius:22px;background:linear-gradient(135deg,#5f7dff,#b35cff);display:flex;align-items:center;justify-content:center;font-size:36px;font-weight:800;box-shadow:0 16px 44px rgba(96,104,255,.42)}
h1{font-size:36px;margin:0 0 8px;letter-spacing:.5px}.sub{color:#a9b0d8;font-size:14px;line-height:1.65}
.badges{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}.badge{padding:6px 12px;border-radius:999px;font-size:13px;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.08)}
.badge.ok{color:#9ff2c3;border-color:rgba(80,220,150,.45)}.badge.warn{color:#ffd98e;border-color:rgba(255,200,90,.45)}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:24px 0}
.card{background:rgba(255,255,255,.065);border:1px solid rgba(255,255,255,.12);border-radius:18px;padding:18px 20px}
.card .k{font-size:12px;color:#9ea7d4;margin-bottom:8px}.card .v{font-size:16px;font-weight:650;word-break:break-word}
.panel{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:20px;padding:22px 24px;margin-top:18px}
h2{font-size:18px;margin:0 0 14px}table{width:100%%;border-collapse:collapse;font-size:14px}
td,th{padding:11px 10px;text-align:left;border-bottom:1px solid rgba(255,255,255,.09);vertical-align:top}th{color:#a9b0d8;font-weight:500}
code{font-family:"JetBrains Mono",Consolas,monospace;font-size:12px;color:#cfd5ff;background:rgba(0,0,0,.22);padding:2px 6px;border-radius:6px}
.notice{margin-top:18px;padding:18px 20px;border-radius:16px;background:rgba(255,190,80,.11);border:1px solid rgba(255,200,100,.36)}
.notice b{color:#ffd98e}.notice p{margin:8px 0 0;color:#e9dcb9;line-height:1.7;font-size:14px}
.chips{display:flex;gap:8px;flex-wrap:wrap}.chip{font-size:12px;padding:5px 10px;border-radius:999px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12)}
.foot{margin-top:26px;color:#8e96c0;font-size:12px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
</style></head><body><div class="wrap">
<div class="hero"><div class="logo">鸿</div><div><h1 data-ref="app">%s</h1>
<div class="sub">%s · 版本 %s · 厂商 %s</div>
<div class="badges"><span class="badge %s">%s</span><span class="badge">OpenHarmony / HarmonyOS HAP</span><span class="badge">ploxOS v4.67 Mira</span><span class="badge">语言 <select id="localeSel" aria-label="资源语言" style="background:transparent;color:#eef0ff;border:0;font-size:13px">%s</select></span></div></div></div>
<div class="grid">
<div class="card"><div class="k">清单格式</div><div class="v">%s</div></div>
<div class="card"><div class="k">模块类型</div><div class="v">%s</div></div>
<div class="card"><div class="k">入口 Ability</div><div class="v">%s</div></div>
</div>
%s
<div class="panel"><h2>Ability 列表</h2><table><thead><tr><th>名称</th><th>类型</th><th>入口</th></tr></thead><tbody>%s</tbody></table></div>
<div class="panel"><h2>权限声明</h2>%s</div>
%s
<div class="panel"><h2>包信息</h2><table><tbody>
<tr><th>Bundle Name</th><td><code>%s</code></td></tr>
<tr><th>包文件名</th><td>%s</td></tr>
<tr><th>SHA-256</th><td><code>%s</code></td></tr>
<tr><th>体积</th><td>%s 字节（解压约 %s 字节）· 条目 %s</td></tr>
<tr><th>ArkTS 字节码</th><td>%s</td></tr>
<tr><th>官方编译资源表</th><td>%s</td></tr>
<tr><th>声明页面</th><td>%s</td></tr>
<tr><th>原生库 ABI（已安装未执行）</th><td>%s</td></tr>
</tbody></table></div>
<div class="foot"><span>ploxOS 鸿蒙兼容层 Phase 2.5 · 此页面为本地离线兼容性报告</span><span>不冒充已运行原生 ArkTS 应用</span></div>
</div></body></html>""" % (
        name, name, bundle, version, esc(meta.get("vendor") or "未知"),
        badge_cls, esc(runtime_label), loc_opts, esc(meta.get("manifest_file") or ""),
        esc(meta.get("module_type") or "—"), esc(meta.get("main_element") or "—"),
        warning, abilities_html, perms_html, arkts_panel, bundle, esc(meta.get("source_name") or ""),
        esc(meta.get("hap_sha256") or ""), esc(str(meta.get("hap_size") or 0)),
        esc(str(meta.get("uncompressed_bytes") or 0)), esc(str(meta.get("entries_count") or 0)),
        "有" if meta.get("has_arkts") else "无", res_label, esc(_plain_list(pages_decl, 16)),
        esc(((", ".join(meta.get("native_libs") or []) + ("（%d 个 .so）" % int(meta.get("native_file_count") or 0)) if meta.get("native_libs") else "")) or "无")) + locale_script


def install_hap(path):
    r = _inspect_path(path)
    if not r.get("ok"):
        return r
    meta = r["inspect"]
    bundle = meta.get("bundle_name") or ""
    if not valid_bundle(bundle):
        return {"ok": False, "error": "非法 bundleName"}
    icon_bytes = meta.pop("_icon_bytes", None)
    app_dir = os.path.join(apps_dir(), bundle)
    root_real = os.path.realpath(ohos_root())
    if not os.path.realpath(app_dir).startswith(root_real + os.sep):
        return {"ok": False, "error": "应用目录越界"}
    raw = os.path.expanduser(str(path).strip())
    tmp_dir = ""
    old_dir = ""
    with _LOCK:
        try:
            os.makedirs(apps_dir(), exist_ok=True)
            tmp_dir = tempfile.mkdtemp(prefix=".install-", dir=apps_dir())
            files_dir = os.path.join(tmp_dir, "files")
            os.makedirs(files_dir, exist_ok=True)
            with zipfile.ZipFile(raw, "r") as zf:
                ok, err, safety = _zip_safety(zf)
                if not ok:
                    raise ValueError(err)
                _extract_zip(zf, safety, files_dir)
            # Save icon
            icon_file = ""
            if icon_bytes:
                icon_entry = meta.get("icon_entry") or ""
                ext = os.path.splitext(icon_entry)[1].lower()
                if ext not in (".png", ".webp", ".jpg", ".jpeg", ".svg"):
                    ext = ".png"
                icon_file = "icon" + ext
                with open(os.path.join(tmp_dir, icon_file), "wb") as f:
                    f.write(icon_bytes)
            meta["icon_file"] = icon_file
            meta["installed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            meta["source_path"] = raw[:500]
            meta["root"] = ohos_root()
            web_entry = meta.get("web_entry") or ""
            if meta.get("supported") and web_entry:
                runtime_mode = "web"
                runtime_entry = web_entry
            else:
                runtime_mode = "preview"
                runtime_entry = ""
            meta["runtime_mode"] = runtime_mode
            meta["runtime_entry"] = runtime_entry
            _atomic_write(os.path.join(tmp_dir, "meta.json"),
                          json.dumps(meta, ensure_ascii=False, indent=2).encode("utf-8"), 0o600)
            _atomic_write(os.path.join(tmp_dir, "preview.html"), make_preview_html(meta).encode("utf-8"), 0o644)
            _atomic_write(os.path.join(tmp_dir, "runtime.mode"), (runtime_mode + "\n").encode(), 0o644)
            _atomic_write(os.path.join(tmp_dir, "runtime.entry"), (runtime_entry + "\n").encode(), 0o644)
            clean_name = re.sub(r"[\r\n\t]+", " ", meta.get("app_name") or bundle)[:80]
            desktop = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=%s\n"
                "Comment=%s\n"
                "Exec=/usr/bin/nova-compat ohos %s\n"
                "Icon=apps\n"
                "Terminal=false\n"
                "Categories=HarmonyOS;Utility;\n"
                "X-PloxOS-Ohos=true\n" % (clean_name, "鸿蒙 HAP 应用 · WebAbility / 兼容性预览", bundle))
            _atomic_write(os.path.join(tmp_dir, "ohos-%s.desktop" % bundle), desktop.encode("utf-8"), 0o644)
            if os.path.exists(app_dir):
                old_dir = os.path.join(apps_dir(), ".old-%s-%d" % (bundle, int(time.time() * 1000)))
                os.replace(app_dir, old_dir)
            os.replace(tmp_dir, app_dir)
            tmp_dir = ""
            if old_dir:
                shutil.rmtree(old_dir, ignore_errors=True)
                old_dir = ""
        except Exception as exc:
            if tmp_dir:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            if old_dir and not os.path.exists(app_dir):
                try:
                    os.replace(old_dir, app_dir)
                except Exception:
                    pass
            return {"ok": False, "error": "安装 HAP 失败：" + _clean_text(str(exc), 200)}
    meta_public = _public_meta(meta)
    meta_public["icon_url"] = "/api/ohos/icon?bundle=" + quote(bundle)
    return {"ok": True, "installed": meta_public, "app": meta_public, "apps_dir": apps_dir()}


_ICON_PUBLIC = ("bundle_name", "app_name", "vendor", "version_name", "version_code", "manifest_kind",
                "min_api", "target_api", "module_type", "device_types", "main_element", "abilities",
                "permissions", "runtime", "supported", "runtime_reason", "web_entry", "has_arkts",
                "native_libs", "native_files", "native_file_count", "signed", "hap_size", "uncompressed_bytes", "entries_count",
                "hap_sha256", "source_name", "installed_at", "icon_file", "runtime_mode",
                "resource_index", "resource_string_count", "arkts_info", "pages_declared", "pages",
                "locale", "available_locales", "strings_by_locale", "icon_entry", "icon_size", "media_icon_count")


def _public_meta(meta):
    out = {}
    for k in _ICON_PUBLIC:
        if k in meta:
            out[k] = meta[k]
    out["icon_url"] = ("/api/ohos/icon?bundle=" + quote(meta.get("bundle_name") or "")) if meta.get("icon_file") else ""
    return out


def _meta_path(bundle):
    if not valid_bundle(bundle):
        return ""
    return os.path.join(apps_dir(), bundle, "meta.json")


def _load_meta(bundle):
    p = _meta_path(bundle)
    if not p or not os.path.isfile(p):
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            meta = json.load(f)
        if not isinstance(meta, dict) or meta.get("bundle_name") != bundle:
            return None
        return meta
    except Exception:
        return None


def list_apps():
    d = apps_dir()
    apps = []
    if not os.path.isdir(d):
        return apps
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return apps
    for bundle in names:
        if bundle.startswith(".") or not valid_bundle(bundle):
            continue
        meta = _load_meta(bundle)
        if not meta:
            continue
        item = _public_meta(meta)
        item["bundle"] = bundle
        item["ability_count"] = len(meta.get("abilities") or [])
        item["permission_count"] = len(meta.get("permissions") or [])
        # Keep abilities/permissions in list for UI detail, but trim heavy fields
        item["ability_names"] = [x.get("label") or x.get("name") for x in (meta.get("abilities") or [])[:8]]
        apps.append(item)
    apps.sort(key=lambda x: (x.get("app_name") or "").lower())
    return apps


def ohos_status():
    apps = list_apps()
    browser = _browser_bin()
    return {
        "ok": True, "version": "4.67", "codename": "Mira", "phase": "phase2.5",
        "runtime": {"web_ability": True, "preview": True, "arkts": False, "native": False, "native_install": True,
                    "install_any_abi": True, "resource_index": True, "arkts_introspection": True,
                    "multilocale": True, "batch_report": True},
        "apps": apps, "app_count": len(apps), "apps_dir": apps_dir(), "report_dir": _report_out_dir(),
        "browser": browser, "browser_ready": bool(browser),
        "limits": {"max_hap_mb": MAX_HAP_BYTES // (1024 * 1024),
                   "max_uncompressed_mb": MAX_UNCOMPRESSED_BYTES // (1024 * 1024),
                   "max_entries": MAX_ENTRIES},
        "note": NOTE,
    }


def _browser_bin():
    env = os.environ.get("PLOXOS_BROWSER_BIN")
    if env and os.path.exists(env):
        return env
    for cand in (shutil.which("plox-browser"), "/usr/bin/plox-browser"):
        if cand and os.path.exists(cand):
            return cand
    return ""


def icon_payload(bundle):
    if not valid_bundle(bundle):
        return None
    meta = _load_meta(bundle)
    if not meta:
        return None
    fn = _clean_text(meta.get("icon_file"), 40)
    if not fn or "/" in fn or "\\" in fn or fn.startswith("."):
        return None
    p = os.path.join(apps_dir(), bundle, fn)
    try:
        if not os.path.isfile(p) or os.path.getsize(p) > MAX_ICON_BYTES:
            return None
        with open(p, "rb") as f:
            data = f.read()
        mime = mimetypes.guess_type(fn)[0] or "application/octet-stream"
        return data, mime
    except OSError:
        return None


def launch_app(bundle, dry_run=False, browser_bin=None):
    if not valid_bundle(bundle):
        return {"ok": False, "error": "非法 bundleName"}
    app_dir = os.path.join(apps_dir(), bundle)
    meta = _load_meta(bundle)
    if not meta:
        return {"ok": False, "error": "未安装该鸿蒙应用：" + str(bundle)[:100]}
    mode = meta.get("runtime_mode") or ("web" if meta.get("supported") else "preview")
    entry = meta.get("runtime_entry") or meta.get("web_entry") or ""
    target = ""
    if mode == "web" and entry:
        cand = os.path.realpath(os.path.join(app_dir, "files", entry))
        files_real = os.path.realpath(os.path.join(app_dir, "files"))
        if cand.startswith(files_real + os.sep) and os.path.isfile(cand):
            target = cand
    supported = bool(target)
    if not target:
        target = os.path.join(app_dir, "preview.html")
        mode = "preview"
        supported = False
        if not os.path.isfile(target):
            try:
                _atomic_write(target, make_preview_html(meta).encode("utf-8"), 0o644)
            except Exception as exc:
                return {"ok": False, "error": "无法生成兼容性说明页：" + str(exc)[:120]}
    url = "file://" + quote(target, safe="/")
    browser = browser_bin or _browser_bin()
    cmd = [browser, url] if browser else []
    result = {
        "ok": True, "bundle": bundle, "app_name": meta.get("app_name") or bundle,
        "mode": "web_ability" if mode == "web" else "preview", "supported": supported,
        "runtime": meta.get("runtime") or "metadata_only",
        "reason": meta.get("runtime_reason") or "",
        "target": url, "entry": target,
    }
    if dry_run:
        result["launched"] = False
        result["command"] = cmd
        return result
    if not browser:
        return {"ok": False, "error": "未找到 ploxOS 浏览器（/usr/bin/plox-browser），无法打开兼容层窗口"}
    try:
        env = dict(os.environ)
        env.setdefault("DISPLAY", ":0")
        env.setdefault("GDK_BACKEND", "x11")
        subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        result["launched"] = True
        return result
    except Exception as exc:
        return {"ok": False, "error": "启动兼容层窗口失败：" + _clean_text(str(exc), 120)}


def uninstall_app(bundle):
    if not valid_bundle(bundle):
        return {"ok": False, "error": "非法 bundleName"}
    app_dir = os.path.join(apps_dir(), bundle)
    root_real = os.path.realpath(ohos_root())
    target = os.path.realpath(app_dir)
    if not target.startswith(root_real + os.sep):
        return {"ok": False, "error": "应用目录越界"}
    if not os.path.isdir(target):
        return {"ok": False, "error": "未安装该鸿蒙应用"}
    with _LOCK:
        try:
            shutil.rmtree(target)
            return {"ok": True, "uninstalled": bundle}
        except Exception as exc:
            return {"ok": False, "error": "卸载失败：" + _clean_text(str(exc), 120)}


def _report_out_dir():
    return os.environ.get("PLOXOS_OHOS_REPORT_DIR") or os.path.join(os.path.expanduser("~"), "Desktop")


def _report_markdown(rep):
    lines = ["# ploxOS v%s (%s) · 鸿蒙 HAP 兼容性报告" % (rep.get("version"), rep.get("codename")), ""]
    lines.append("- 生成时间：%s" % rep.get("generated_at"))
    lines.append("- 扫描数量：%d（成功 %d，失败 %d）" % (rep.get("count", 0), rep.get("ok_count", 0), rep.get("failed_count", 0)))
    sm = rep.get("summary") or {}
    lines.append("- 类型统计：WebAbility %d · ArkTS %d · 原生库 %d · 仅元数据 %d" % (
        sm.get("web_ability", 0), sm.get("arkts", 0), sm.get("native", 0), sm.get("metadata_only", 0)))
    lines += ["", "| 文件 | 应用名 | Bundle | 版本 | 类型 | 支持 | 资源字符串 | 可用语言 | ArkTS 模块 | 原生 ABI |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for it in rep.get("items") or []:
        if not it.get("ok"):
            lines.append("| %s | — | — | — | 解析失败 | 否 | — | — | — | %s |" % (
                it.get("file") or "", (it.get("error") or "").replace("|", "/")[:80]))
            continue
        ak = it.get("arkts_info") or {}
        lines.append("| %s | %s | `%s` | %s (%s) | %s | %s | %s | %s | %s | %s |" % (
            it.get("file") or "", it.get("app_name") or "", it.get("bundle_name") or "",
            it.get("version_name") or "0", it.get("version_code") or 0, it.get("runtime") or "",
            "是" if it.get("supported") else "否",
            it.get("resource_string_count", 0) if it.get("resource_index") else 0,
            ", ".join(it.get("available_locales") or []) or "—",
            ak.get("module_count", 0) if it.get("has_arkts") else "—",
            ", ".join(it.get("native_libs") or []) or "—"))
    lines += ["", "## 详细诊断", ""]
    for it in rep.get("items") or []:
        lines.append("### %s" % (it.get("app_name") or it.get("file") or "未命名"))
        if not it.get("ok"):
            lines.append("- 解析失败：%s" % (it.get("error") or "未知错误"))
            lines.append("")
            continue
        ak = it.get("arkts_info") or {}
        lines.append("- 文件：`%s`" % (it.get("path") or ""))
        lines.append("- Bundle：`%s` · 版本 %s (%s) · SHA256 `%s`" % (
            it.get("bundle_name") or "", it.get("version_name") or "0", it.get("version_code") or 0,
            (it.get("hap_sha256") or "")[:16]))
        lines.append("- 兼容类型：**%s** · 可运行支持：%s" % (it.get("runtime") or "", "是" if it.get("supported") else "否（仅安全安装/离线兼容性说明）"))
        lines.append("- 官方编译资源表：%s（%s 条字符串）· 可用语言：%s" % (
            "已解码" if it.get("resource_index") else "未检测到", it.get("resource_string_count", 0),
            ", ".join(it.get("available_locales") or []) or "—"))
        if it.get("has_arkts"):
            lines.append("- ArkTS 静态诊断（不执行字节码）：格式 %s · %s 字节 · 源码模块 %s · 页面 %s · 系统 Kit %s · ArkUI 组件 %s" % (
                ak.get("format") or "PANDA", ak.get("bytecode_bytes") or 0, ak.get("module_count") or 0,
                ", ".join(it.get("pages_declared") or []) or "—", len(ak.get("kits") or []), len(ak.get("ui_components") or [])))
            if ak.get("kits"):
                lines.append("- ArkTS 系统 Kit：%s" % ", ".join(ak.get("kits") or []))
            if ak.get("ui_components"):
                lines.append("- ArkUI 组件：%s" % ", ".join(ak.get("ui_components") or []))
        if it.get("native_libs"):
            lines.append("- 原生库 ABI（已安装未执行）：%s（%s 个 .so）" % (
                ", ".join(it.get("native_libs") or []), it.get("native_file_count") or 0))
        lines.append("- 图标：%s（%s 字节）" % (it.get("icon_entry") or "无", it.get("icon_size") or 0))
        lines.append("")
    lines.append("> 本报告仅做静态元数据扫描，不执行 HAP 内任何 ArkTS 字节码或原生库。原生 ArkTS/ArkUI 运行时尚未接入。")
    return "\n".join(lines) + "\n"


def batch_report(data=None):
    data = data if isinstance(data, dict) else {}
    raw_paths = data.get("paths")
    paths = []
    if isinstance(raw_paths, list):
        paths.extend([str(x or "").strip() for x in raw_paths if str(x or "").strip()])
    raw = str(data.get("dir") or data.get("path") or "").strip()
    if raw:
        raw = os.path.expanduser(raw)
        if os.path.isdir(raw):
            try:
                entries = sorted(os.listdir(raw))
            except OSError as exc:
                return {"ok": False, "error": "无法读取目录：" + str(exc)[:120]}
            for fn in entries:
                if fn.lower().endswith(".hap"):
                    paths.append(os.path.join(raw, fn))
        elif os.path.isfile(raw):
            paths.append(raw)
        elif not paths:
            return {"ok": False, "error": "找不到目录或 HAP 文件：" + raw[:200]}
    seen, uniq = set(), []
    for p in paths:
        ap = os.path.abspath(os.path.expanduser(p))
        if ap not in seen:
            seen.add(ap)
            uniq.append(ap)
    uniq = uniq[:40]
    if not uniq:
        return {"ok": False, "error": "目录中没有 .hap 文件"}
    items, summary = [], {"web_ability": 0, "arkts": 0, "native": 0, "metadata_only": 0}
    for p in uniq:
        r = inspect_hap(p)
        if not r.get("ok"):
            items.append({"ok": False, "file": os.path.basename(p), "path": p[:500], "error": r.get("error") or "解析失败"})
            continue
        m = r["inspect"]
        rt = m.get("runtime") or "metadata_only"
        summary[rt] = summary.get(rt, 0) + 1
        items.append({
            "ok": True, "file": os.path.basename(p), "path": p[:500],
            "bundle_name": m.get("bundle_name") or "", "app_name": m.get("app_name") or "",
            "version_name": m.get("version_name") or "0", "version_code": m.get("version_code") or 0,
            "runtime": rt, "supported": bool(m.get("supported")),
            "resource_index": bool(m.get("resource_index")),
            "resource_string_count": int(m.get("resource_string_count") or 0),
            "available_locales": m.get("available_locales") or [],
            "has_arkts": bool(m.get("has_arkts")),
            "arkts_info": {k: (m.get("arkts_info") or {}).get(k) for k in
                           ("format", "executable", "bytecode_bytes", "module_count", "modules", "kits", "ui_components")},
            "pages_declared": m.get("pages_declared") or [],
            "native_libs": m.get("native_libs") or [], "native_file_count": int(m.get("native_file_count") or 0),
            "icon_entry": m.get("icon_entry") or "", "icon_size": int(m.get("icon_size") or 0),
            "hap_sha256": m.get("hap_sha256") or "",
        })
    ok_count = sum(1 for x in items if x.get("ok"))
    rep = {
        "version": "4.67", "codename": "Mira",
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "count": len(items), "ok_count": ok_count, "failed_count": len(items) - ok_count,
        "summary": summary, "items": items,
    }
    md = _report_markdown(rep)
    json_text = json.dumps(rep, ensure_ascii=False, indent=2)
    saved = {}
    if data.get("save") or data.get("export"):
        try:
            outdir = _report_out_dir()
            os.makedirs(outdir, exist_ok=True)
            md_path = os.path.join(outdir, "ploxOS-HAP-compat-report.md")
            json_path = os.path.join(outdir, "ploxOS-HAP-compat-report.json")
            _atomic_write(md_path, md.encode("utf-8"), 0o644)
            _atomic_write(json_path, json_text.encode("utf-8"), 0o644)
            saved = {"markdown": md_path, "json": json_path}
        except Exception as exc:
            return {"ok": False, "error": "写入报告失败：" + _clean_text(str(exc), 160), "report": rep, "markdown": md, "json": json_text}
    return {"ok": True, "report": rep, "markdown": md, "json": json_text, "saved": saved}


def handle_action(data):
    data = data if isinstance(data, dict) else {}
    action = str(data.get("action") or "").strip().lower()
    if action == "inspect":
        return inspect_hap(data.get("path") or "", data.get("locale") or data.get("lang") or "")
    if action == "install":
        return install_hap(data.get("path") or "")
    if action == "report":
        return batch_report(data)
    if action == "uninstall":
        return uninstall_app(data.get("bundle") or data.get("id") or "")
    if action == "launch":
        return launch_app(data.get("bundle") or data.get("id") or "",
                          dry_run=bool(data.get("dry_run")))
    if action in ("status", "list", ""):
        return ohos_status()
    return {"ok": False, "error": "unknown action"}
