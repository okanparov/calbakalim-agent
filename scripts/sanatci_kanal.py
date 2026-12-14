"""Videolarda sorulan sanatçıların resmi YouTube kanalı için aday listesi çıkarır (açıklama künyesi için).

Sanatçılar: data/kullanilan_sarkilar.json + plans/*-videolar.json + plans/kapisma-denemesi.md.
Zaten brand/sanatci_kanallari.json'da olanlar (handle ya da null) atlanır; kalanlar için
YouTube'da kanal araması yapılır (arama başına 100 birim; günde en çok LIMIT sanatçı).

Çıktı: data/sanatci_kanal/adaylar.json ve adaylar.md (her sanatçı için en çok 5 aday: ad, @handle, abone, video).
Claude adayları inceler, resmi olanı brand/sanatci_kanallari.json'a yazar (emin değilse null).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import DATA, ROOT, services, write_json, write_text  # noqa: E402

LIMIT = 40
HARITA = ROOT / "brand" / "sanatci_kanallari.json"


def bol(ad):
    return [p.strip() for p in re.split(r"\s*(?:&|,| feat\.? | ft\.? )\s*", ad) if p.strip()]


def sanatcilar():
    db = json.loads((ROOT / "brand" / "sarki_listesi.json").read_text(encoding="utf-8"))
    by_key = {f"S{s}-{r['no']}": r["sanatci"] for s in db for r in db[s]["sarkilar"]}
    adlar = []
    used = DATA / "kullanilan_sarkilar.json"
    if used.exists():
        adlar += [u["sanatci"] for u in json.loads(used.read_text(encoding="utf-8"))]
    for p in sorted((ROOT / "plans").glob("*-videolar.json")):
        spec = json.loads(p.read_text(encoding="utf-8"))
        for v in spec.get("videolar", []):
            for k in v.get("kartlar", []):
                adlar.append(by_key.get(f"S{v.get('sezon', 1)}-{int(k):03d}", ""))
    kap = ROOT / "plans" / "kapisma-denemesi.md"
    if kap.exists():
        adlar += [by_key.get(k, "") for k in re.findall(r"S\d-\d{3}", kap.read_text(encoding="utf-8"))]
    out = []
    for a in adlar:
        for p in bol(a):
            if p and p not in out:
                out.append(p)
    return out


def main():
    harita = json.loads(HARITA.read_text(encoding="utf-8")) if HARITA.exists() else {}
    eski_path = DATA / "sanatci_kanal" / "adaylar.json"
    eski = json.loads(eski_path.read_text(encoding="utf-8")) if eski_path.exists() else {}
    bekleyen = [a for a in sanatcilar() if a not in harita and a not in eski][:LIMIT]
    yt, _ = services()
    for ad in bekleyen:
        res = yt.search().list(part="snippet", q=ad, type="channel", regionCode="TR", maxResults=5).execute()
        ids = [it["snippet"]["channelId"] for it in res.get("items", [])]
        adaylar = []
        if ids:
            ch = yt.channels().list(part="snippet,statistics", id=",".join(ids)).execute()
            for c in ch.get("items", []):
                st = c.get("statistics", {})
                adaylar.append({"id": c["id"], "ad": c["snippet"]["title"], "handle": c["snippet"].get("customUrl"),
                                "abone": int(st.get("subscriberCount", 0) or 0), "video": int(st.get("videoCount", 0) or 0),
                                "ulke": c["snippet"].get("country")})
        adaylar.sort(key=lambda x: -x["abone"])
        eski[ad] = adaylar
    write_json(eski_path, eski)
    md = ["# Sanatçı kanal adayları", "", "Resmi olanı brand/sanatci_kanallari.json'a yaz (emin değilsen null).", ""]
    for ad, ad_list in eski.items():
        durum = f" → seçildi: {harita[ad]}" if ad in harita else ""
        md.append(f"## {ad}{durum}")
        for c in ad_list:
            md.append(f"- {c['ad']} · {c['handle']} · {c['abone']:,} abone · {c['video']} video · {c['ulke'] or '-'}")
        md.append("")
    write_text(DATA / "sanatci_kanal" / "adaylar.md", "\n".join(md))
    print(f"{len(bekleyen)} sanatçı arandı")


if __name__ == "__main__":
    main()
