# -*- coding: utf-8 -*-
"""Full-site catalog audit → data/_site_catalog_audit.json + _site_catalog_audit_report.md"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WIKI_SECTIONS = {
    "achievements", "wings", "pets", "transport", "accessories", "hairstyles",
    "interactive", "wands", "backpacks", "umbrellas", "balloons", "hand_decor",
    "toys", "shoes", "kids_masks", "bouquets", "bows", "amusements", "forms",
    "gems", "emotes", "card_bg", "show_bg", "card_frame", "stickers",
    "chat_bubbles", "event_clothes", "kids_clothes",
}
GUIDE_GROUP_SECTIONS = {
    "titles", "achievements", "gems", "event_clothes", "kids_clothes", "wings",
    "forms", "shoes", "hairstyles", "accessories", "hand_decor", "kids_masks",
    "backpacks", "wands", "umbrellas", "bouquets", "bows", "balloons", "toys",
    "pets", "transport", "interactive", "emotes", "amusements", "card_bg",
    "show_bg", "card_frame", "stickers", "chat_bubbles",
}
NOTE_RE = re.compile(r'значок(?:а|у|ом)?\s+[«"„“"]([^»"“”"]+)[»"“”"]', re.I)
JUNK_NAMES = re.compile(r"^(название|name|test|тест|без названия)\s*$", re.I)


def norm(s: str) -> str:
    s = str(s or "").lower().replace("ё", "е")
    s = re.sub(r"[«»\"“”„]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def file_ok(rel: str) -> bool:
    if not rel:
        return False
    p = ROOT / rel.replace("\\", "/")
    return p.is_file() and p.stat().st_size > 20


def main() -> int:
    wiki_data = load_json(ROOT / "data/wiki_items.json")
    titles_data = load_json(ROOT / "data/titles.json")
    shop_data = load_json(ROOT / "data/items.json")
    wiki = wiki_data["items"]
    titles = titles_data["items"]
    shop = shop_data["items"]

    by_ki = {(it.get("kind"), int(it["id"])): it for it in wiki if it.get("id") is not None}
    for t in titles:
        by_ki[("titles", int(t["id"]))] = {**t, "kind": "titles"}

    findings = []

    def add(pri: str, area: str, code: str, msg: str, **extra):
        findings.append({"priority": pri, "area": area, "code": code, "msg": msg, **extra})

    # --- empty / junk / stubs ---
    for it in wiki:
        kid = it.get("kind")
        iid = it.get("id")
        name = (it.get("name") or "").strip()
        if not name:
            add("P0", "guide", "empty_name", f"{kid}:{iid} empty name", kind=kid, id=iid)
        elif JUNK_NAMES.match(name):
            add("P0", "guide", "junk_name", f"{kid}:{iid} junk name {name!r}", kind=kid, id=iid, name=name)
        img = (it.get("image") or "").strip()
        url = (it.get("imageUrl") or "").strip()
        if kid != "achievements" and not img and not url:
            add("P1", "guide", "no_image", f"{kid}:{iid} {name} no image/imageUrl", kind=kid, id=iid, name=name)
        elif img and not img.startswith("http") and not file_ok(img):
            # remote-only ok if imageUrl present
            if not url:
                add("P1", "guide", "missing_image_file", f"{kid}:{iid} {name} missing file {img}", kind=kid, id=iid, name=name, image=img)
        if iid in (5453, 5454) and kid == "accessories":
            add(
                "P2",
                "guide",
                "stub_cloak",
                f"stub cloak {iid} {name} (wiki page empty — no portrait)",
                kind=kid,
                id=iid,
                name=name,
            )
        if iid == 5455 and kid == "hand_decor":
            if not (it.get("image") or it.get("imageUrl")):
                add("P1", "guide", "stub_arrow", "Стрела Купидона missing image", kind=kid, id=iid)

    for t in titles:
        if not (t.get("name") or "").strip():
            add("P0", "titles", "empty_name", f"title:{t.get('id')} empty", id=t.get("id"))
        img = (t.get("image") or "").strip()
        if img and not img.startswith("http") and not file_ok(img) and not (t.get("imageUrl") or "").strip():
            add("P1", "titles", "missing_image_file", f"title:{t.get('id')} {t.get('name')} missing {img}", id=t.get("id"), name=t.get("name"))

    # --- kinds outside UI ---
    kinds = {it.get("kind") for it in wiki}
    for k in sorted(kinds - GUIDE_GROUP_SECTIONS):
        add("P0", "guide", "kind_not_in_ui", f"kind {k!r} not in GUIDE_GROUPS", kind=k)
    for k in sorted(kinds - WIKI_SECTIONS):
        add("P0", "guide", "kind_not_in_sections", f"kind {k!r} not in WIKI_SECTIONS", kind=k)

    # --- broken descriptionLinks ---
    achs = [x for x in wiki if x.get("kind") == "achievements"]
    for ach in achs:
        for L in ach.get("descriptionLinks") or []:
            if L.get("kind") != "item" or L.get("itemId") is None:
                continue
            sec = L.get("section") or ""
            iid = int(L["itemId"])
            if (sec, iid) not in by_ki:
                add(
                    "P0",
                    "ach",
                    "dead_link",
                    f"ach {ach['id']} {ach['name']!r} → missing {sec}:{iid}",
                    achId=ach["id"],
                    achName=ach["name"],
                    section=sec,
                    itemId=iid,
                )

    # --- same-name twins / wrong target ---
    by_name_kind = defaultdict(list)
    for it in wiki:
        if it.get("kind") == "achievements":
            continue
        by_name_kind[(norm(it.get("name")), it.get("kind"))].append(it)

    mixed_twins = []
    for (nk, kind), rows in by_name_kind.items():
        if len(rows) < 2 or not nk:
            continue
        flags = [bool(r.get("hasAchievement")) for r in rows]
        if any(flags) and not all(flags):
            mixed_twins.append((nk, kind, rows))
            good = [r["id"] for r in rows if r.get("hasAchievement")]
            bad = [r["id"] for r in rows if not r.get("hasAchievement")]
            add(
                "P2",
                "twins",
                "mixed_hasAchievement",
                f"{kind} {nk!r} good={good} weak={bad} (matcher keeps hasAchievement)",
                kind=kind,
                name=nk,
                good=good,
                weak=bad,
            )

    for ach in achs:
        for L in ach.get("descriptionLinks") or []:
            if L.get("kind") != "item" or L.get("itemId") is None:
                continue
            sec = L.get("section") or ""
            iid = int(L["itemId"])
            it = by_ki.get((sec, iid))
            if not it or it.get("hasAchievement"):
                continue
            nk = norm(it.get("name"))
            sibs = [s for s in by_name_kind.get((nk, sec), []) if s.get("hasAchievement") and int(s["id"]) != iid]
            if sibs:
                add(
                    "P0",
                    "ach",
                    "wrong_twin_link",
                    f"ach {ach['id']} {ach['name']!r} links weak {sec}:{iid}, prefer {[s['id'] for s in sibs]}",
                    achId=ach["id"],
                    achName=ach["name"],
                    weakId=iid,
                    prefer=[s["id"] for s in sibs],
                )

        # both twins linked
        groups = defaultdict(list)
        for L in ach.get("descriptionLinks") or []:
            if L.get("kind") != "item" or L.get("itemId") is None:
                continue
            sec = L.get("section") or ""
            it = by_ki.get((sec, int(L["itemId"])))
            if not it:
                continue
            groups[(sec, norm(it.get("name")))].append(int(L["itemId"]))
        for (sec, nk), ids in groups.items():
            uniq = sorted(set(ids))
            if len(uniq) >= 2:
                add(
                    "P0",
                    "ach",
                    "both_twins_linked",
                    f"ach {ach['id']} {ach['name']!r} links both {sec}/{nk}: {uniq}",
                    achId=ach["id"],
                    ids=uniq,
                )

    # --- shop ---
    no_icon = []
    bad_price = []
    unavail = 0
    for it in shop:
        iid = it.get("id")
        loc = (it.get("imageLocal") or "").strip()
        if not loc or not file_ok(loc):
            # also try data/img/{id}/
            add("P0", "shop", "missing_icon", f"shop {iid} {it.get('name')!r} missing imageLocal", id=iid, name=it.get("name"))
            no_icon.append(iid)
        price = it.get("price")
        if price is not None and not isinstance(price, (int, float)):
            add("P0", "shop", "bad_price", f"shop {iid} bad price {price!r}", id=iid)
            bad_price.append(iid)
        if it.get("unavailable"):
            unavail += 1
    if unavail:
        add("P2", "shop", "unavailable_count", f"{unavail} shop items marked unavailable", count=unavail)

    # --- wheel ---
    wheel_path = ROOT / "wheel-data.js"
    wheel_issues = {"ambiguous": 0, "uncertain": 0, "no_guide": 0, "bad_guide": 0, "samples": []}
    if wheel_path.exists():
        text = wheel_path.read_text(encoding="utf-8")
        # extract ACH_CATALOG roughly via node-less regex on guideId
        # Prefer parsing WHEEL if present as JSON assignment — fall back to ACH_CATALOG items
        m = re.search(r"window\.ACH_CATALOG\s*=\s*(\[.*?\]);\s*\nwindow\.", text, re.S)
        if not m:
            m = re.search(r"window\.ACH_CATALOG\s*=\s*(\[.*\]);\s*$", text, re.S)
        catalog = []
        if m:
            try:
                catalog = json.loads(m.group(1))
            except json.JSONDecodeError:
                add("P1", "wheel", "parse_fail", "Could not parse ACH_CATALOG JSON")
        for badge in catalog:
            for it in badge.get("items") or []:
                gid = it.get("guideId")
                gsec = it.get("guideSection")
                if gid is None or not gsec:
                    wheel_issues["no_guide"] += 1
                    if len(wheel_issues["samples"]) < 15:
                        wheel_issues["samples"].append({"badge": badge.get("badge"), "name": it.get("name"), "issue": "no_guide"})
                    add("P1", "wheel", "no_guide_link", f"wheel {badge.get('badge')!r} item {it.get('name')!r} no guideId", badge=badge.get("badge"), name=it.get("name"))
                elif (gsec, int(gid)) not in by_ki and not (gsec == "titles" and ("titles", int(gid)) in by_ki):
                    wheel_issues["bad_guide"] += 1
                    if len(wheel_issues["samples"]) < 15:
                        wheel_issues["samples"].append({"badge": badge.get("badge"), "name": it.get("name"), "guide": f"{gsec}:{gid}"})
                    add(
                        "P0",
                        "wheel",
                        "bad_guide_id",
                        f"wheel {badge.get('badge')!r} → missing {gsec}:{gid} for {it.get('name')!r}",
                        badge=badge.get("badge"),
                        name=it.get("name"),
                        section=gsec,
                        id=gid,
                    )
                thumb = (it.get("thumb") or "").strip()
                if thumb and not thumb.startswith("http") and not file_ok(thumb):
                    add("P1", "wheel", "missing_thumb", f"wheel thumb missing {thumb} ({it.get('name')})", name=it.get("name"), thumb=thumb)

        # snapshot flags
        sm = re.search(r"window\.WHEEL_SNAPSHOT\s*=\s*(\{.*?\});\s*\nwindow\.", text, re.S)
        if sm:
            try:
                snap = json.loads(sm.group(1))
                for row in snap.get("report") or snap.get("items") or []:
                    if isinstance(row, dict):
                        if row.get("ambiguous"):
                            wheel_issues["ambiguous"] += 1
                        if row.get("uncertain"):
                            wheel_issues["uncertain"] += 1
            except json.JSONDecodeError:
                pass
        if wheel_issues["ambiguous"]:
            add("P1", "wheel", "ambiguous_count", f"{wheel_issues['ambiguous']} ambiguous wheel rows", count=wheel_issues["ambiguous"])
        if wheel_issues["uncertain"]:
            add("P1", "wheel", "uncertain_count", f"{wheel_issues['uncertain']} uncertain wheel rows", count=wheel_issues["uncertain"])

    # --- Alice source tags (heuristic) ---
    alice_re = re.compile(r"алис", re.I)
    alice_tagged = 0
    alice_meta = wiki_data.get("aliceExchange")
    for it in wiki:
        blob = " ".join(str(it.get(k) or "") for k in ("source", "note", "category", "description"))
        if alice_re.search(blob):
            alice_tagged += 1
    add("P2", "alice", "tagged_count", f"{alice_tagged} wiki items mention Алиса in text fields", count=alice_tagged)
    if alice_meta:
        add("P2", "alice", "meta_present", "wiki_items.aliceExchange meta present")

    # --- shop↔guide name collisions (sample fuzzy risk) ---
    shop_by_norm = defaultdict(list)
    for it in shop:
        shop_by_norm[norm(it.get("name"))].append(it)
    multi_shop_names = {k: v for k, v in shop_by_norm.items() if len(v) > 1 and k}
    if multi_shop_names:
        add("P2", "shop", "duplicate_names", f"{len(multi_shop_names)} duplicate shop names", count=len(multi_shop_names))

    # summarize
    by_pri = defaultdict(list)
    for f in findings:
        by_pri[f["priority"]].append(f)

    report = {
        "wiki_count": len(wiki),
        "titles_count": len(titles),
        "shop_count": len(shop),
        "mixed_twins": len(mixed_twins),
        "wheel": wheel_issues,
        "counts": {k: len(v) for k, v in by_pri.items()},
        "findings": findings,
    }
    out_json = ROOT / "data/_site_catalog_audit.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Site catalog audit",
        "",
        f"- wiki: {len(wiki)} | titles: {len(titles)} | shop: {len(shop)}",
        f"- findings: P0={len(by_pri['P0'])} P1={len(by_pri['P1'])} P2={len(by_pri['P2'])}",
        f"- mixed hasAchievement twin groups: {len(mixed_twins)}",
        "",
    ]
    for pri in ("P0", "P1", "P2"):
        rows = by_pri[pri]
        lines.append(f"## {pri} ({len(rows)})")
        lines.append("")
        # group by code
        by_code = defaultdict(list)
        for r in rows:
            by_code[r["code"]].append(r)
        for code, rs in sorted(by_code.items(), key=lambda x: -len(x[1])):
            lines.append(f"### {code} ×{len(rs)}")
            for r in rs[:40]:
                lines.append(f"- {r['msg']}")
            if len(rs) > 40:
                lines.append(f"- … +{len(rs) - 40} more")
            lines.append("")
    out_md = ROOT / "_site_catalog_audit_report.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out_json}")
    print(f"wrote {out_md}")
    print("counts", dict(report["counts"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
