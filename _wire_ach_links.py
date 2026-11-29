# -*- coding: utf-8 -*-
"""Upgrade achievement descriptionLinks to kind=item and add missing title/item wires."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WIKI = ROOT / "data" / "wiki_items.json"


def has_item(links: list, iid: int) -> bool:
    return any(L.get("kind") == "item" and int(L.get("itemId") or -1) == int(iid) for L in links)


def add_item(links: list, section: str, iid: int, text: str) -> bool:
    if has_item(links, iid):
        return False
    links.append({"kind": "item", "section": section, "itemId": iid, "text": text})
    return True


def upgrade_other(links: list, text_substr: str, section: str, iid: int) -> int:
    n = 0
    for L in links:
        if L.get("kind") != "other":
            continue
        blob = f"{L.get('text') or ''} {L.get('title') or ''}"
        if text_substr.lower() not in blob.lower():
            continue
        L["kind"] = "item"
        L["section"] = section
        L["itemId"] = iid
        n += 1
    return n


def main() -> int:
    data = json.loads(WIKI.read_text(encoding="utf-8"))
    items = data["items"]
    log = []

    for ach in items:
        if ach.get("kind") != "achievements":
            continue
        name = ach.get("name") or ""
        links = list(ach.get("descriptionLinks") or [])
        before = json.dumps(links, ensure_ascii=False)
        added = []

        if name == "На крыльях любви":
            n = upgrade_other(links, "ромео", "wings", 456)
            n += upgrade_other(links, "джульет", "wings", 456)
            if n:
                log.append(f"{name}: wings other→item 456 x{n}")
            # cloaks: original combined-page others → specific stubs
            for L in links:
                if L.get("kind") != "other":
                    continue
                t = (L.get("text") or "").lower()
                if "чародейки" in t:
                    L["kind"] = "item"
                    L["section"] = "accessories"
                    L["itemId"] = 5453
                    log.append(f"{name}: cloak чародейки other→item 5453")
                elif "чародея" in t:
                    L["kind"] = "item"
                    L["section"] = "accessories"
                    L["itemId"] = 5454
                    log.append(f"{name}: cloak чародея other→item 5454")
            if add_item(links, "wings", 456, 'крылья "Ромео" / "Джульетта"'):
                added.append("wings:456")
            if add_item(links, "accessories", 5453, "Плащ чародейки"):
                added.append("acc:5453")
            if add_item(links, "accessories", 5454, "Плащ чародея"):
                added.append("acc:5454")

        elif name == "Бог любви":
            n = upgrade_other(links, "стрела", "hand_decor", 5455)
            if n:
                log.append(f"{name}: стрела other→item 5455 x{n}")
            if add_item(links, "hand_decor", 5455, "Стрела Купидона"):
                added.append("hand:5455")
            if add_item(links, "bows", 2618, "лук Купидона"):
                added.append("bows:2618")

        elif name == "В гостях у сказки":
            n = upgrade_other(links, "лотос", "transport", 803)
            n += upgrade_other(links, "метл", "transport", 752)
            if n:
                log.append(f"{name}: лотос/метла other→item x{n}")

        elif name == "Оркестр":
            n = upgrade_other(links, "рояль", "amusements", 2666)
            # «белый» title Рояль 2
            n += upgrade_other(links, "Рояль", "amusements", 2666)
            if n:
                log.append(f"{name}: рояль other→item x{n}")

        elif name == "Крылья владыки севера":
            # только wings:497 (hasAchievement); дубль 5243 — без значка
            links[:] = [
                L
                for L in links
                if not (
                    L.get("kind") == "item"
                    and L.get("section") == "wings"
                    and L.get("itemId") == 5243
                )
            ]
            n = upgrade_other(links, "повелител", "wings", 497)
            n += upgrade_other(links, "Крылья повелителя", "wings", 497)
            if n:
                log.append(f"{name}: wings other→item 497 x{n}")
            if add_item(links, "wings", 497, "Крылья повелителя ветров"):
                added.append("wings:497")

        elif name == "Мне бы в небо":
            # нужен только НЛО с note/hasAchievement (5219), не дубль 822
            links[:] = [
                L
                for L in links
                if not (
                    L.get("kind") == "item"
                    and L.get("section") == "transport"
                    and L.get("itemId") == 822
                )
            ]
            n = upgrade_other(links, "НЛО", "transport", 5219)
            if n:
                log.append(f"{name}: НЛО other→item 5219 x{n}")
            if add_item(links, "transport", 5219, "НЛО"):
                added.append("tr:5219")

        elif name == "Душа в душу":
            n = upgrade_other(links, "феникс", "transport", 896)
            if n:
                log.append(f"{name}: феникс other→transport 896 x{n}")

        elif name == "Дораэмон":
            n = upgrade_other(links, "Дораэмон", "transport", 761)
            if n:
                log.append(f"{name}: ездовой Дораэмон other→transport 761 x{n}")

        elif name == "Праздник продолжается":
            n = upgrade_other(links, "Северный олень", "transport", 865)
            if n:
                log.append(f"{name}: олень other→item 865 x{n}")
            # leave «транспортных средств» as other (category page)

        elif name == "Дольче вита":
            n = upgrade_other(links, "Сен", "amusements", 2652)
            if n:
                log.append(f"{name}: кровать other→item 2652 x{n}")

        elif name == "Хозяин неба":
            n = upgrade_other(links, "квадрокоптер", "transport", 781)
            if n:
                log.append(f"{name}: квадрокоптер other→item 781 x{n}")

        elif name == "Услышь меня":
            n = upgrade_other(links, "Банка колы", "amusements", 2622)
            if n:
                log.append(f"{name}: банка колы other→item 2622 x{n}")

        elif name == "Хорошая примета":
            n = upgrade_other(links, "жар", "wings", 459)
            if n:
                log.append(f"{name}: жар-птица other→item 459 x{n}")

        elif name == "Любящие сердца":
            for sec, iid, text in (
                ("titles", 101, "Боги любви"),
                ("titles", 102, "Небесный союз"),
                ("titles", 103, "Звездная пара"),
            ):
                if add_item(links, sec, iid, text):
                    added.append(f"titles:{iid}")

        elif name == "Волшебная зима":
            for sec, iid, text in (
                ("titles", 295, "И тает лед..."),
                ("titles", 296, "Снежный вихрь"),
            ):
                if add_item(links, sec, iid, text):
                    added.append(f"titles:{iid}")

        elif name == "Версия 2.0":
            for sec, iid, text in (
                ("titles", 962, "Первая любовь v2.0"),
                ("titles", 336, 'Люблю без всяких "тоже"!'),
                ("titles", 337, "За тобой на край земли v2.0"),
                ("titles", 338, "Песнь любящей души v2.0"),
            ):
                if add_item(links, sec, iid, text):
                    added.append(f"titles:{iid}")

        if added:
            log.append(f"{name}: added {', '.join(added)}")

        # drop exact duplicate item links (same section+id)
        seen = set()
        deduped = []
        for L in links:
            if L.get("kind") == "item" and L.get("itemId") is not None:
                k = (L.get("section"), int(L["itemId"]))
                if k in seen:
                    continue
                seen.add(k)
            deduped.append(L)
        if json.dumps(deduped, ensure_ascii=False) != before:
            ach["descriptionLinks"] = deduped

    # keep стрела imageUrl exact
    for it in items:
        if it.get("name") == "Стрела Купидона" and it.get("id") == 5455:
            want = "https://avirality.ru/wiki/images/1/18/%D0%A1%D1%82%D1%80%D0%B5%D0%BB%D0%B0.png"
            if it.get("imageUrl") != want:
                it["imageUrl"] = want
                log.append("стрела imageUrl set")
            if not it.get("image"):
                it["image"] = "data/wiki_img/Стрела.png"
                log.append("стрела image path set")

    WIKI.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", WIKI)
    for line in log:
        print("-", line)
    print("changes", len(log))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
