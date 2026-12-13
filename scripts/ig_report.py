"""Instagram raporu: hesap, son Reels'lerin istatistikleri, takipçi ülke dağılımı.

Çıktı: data/instagram/rapor_<tarih>.md|json ve rapor_latest.md|json
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import ig  # noqa: E402
from agent.common import DATA, today, write_json, write_text  # noqa: E402

MEDIA_METRICS = "views,reach,likes,comments,shares,saved,total_interactions,ig_reels_avg_watch_time,ig_reels_video_view_total_time"


def safe(fn, note):
    try:
        return fn()
    except Exception as e:  # yeni hesapta/desteklenmeyen metrikte rapor bozulmasın
        return {"note": f"{note} alınamadı: {str(e)[:200]}"}


def media_insights(mid, kind):
    metrics = MEDIA_METRICS if kind == "REELS" else "views,reach,likes,comments,shares,saved,total_interactions"
    d = ig.get(f"{mid}/insights", metric=metrics)
    return {m["name"]: (m.get("values") or [{}])[0].get("value", m.get("total_value", {}).get("value")) for m in d.get("data", [])}


def main():
    acct = ig.me()
    uid = acct.get("user_id") or acct.get("id")
    media = ig.recent_media(15)
    rows = []
    for m in media:
        kind = m.get("media_product_type") or m.get("media_type")
        ins = safe(lambda: media_insights(m["id"], kind), "istatistik")
        rows.append({**m, "insights": ins})
    country = safe(lambda: ig.get(f"{uid}/insights", metric="follower_demographics", period="lifetime",
                                  metric_type="total_value", breakdown="country"), "takipçi ülke")
    import time
    now = int(time.time())
    reach28 = safe(lambda: ig.get(f"{uid}/insights", metric="reach,views,accounts_engaged,total_interactions",
                                  period="day", metric_type="total_value",
                                  since=now - 28 * 86400, until=now), "hesap toplamları")
    rep = {"date": today(), "account": acct, "media": rows, "follower_country": country, "account_totals": reach28}
    out = DATA / "instagram"
    write_json(out / f"rapor_{rep['date']}.json", rep)
    write_json(out / "rapor_latest.json", rep)

    md = [f"# Instagram raporu – {rep['date']}", "",
          f"**@{acct.get('username')}** · {acct.get('followers_count')} takipçi · {acct.get('media_count')} gönderi", "",
          "## Son gönderiler (izlenme / erişim / beğeni / yorum / paylaşım / kaydetme · ort. izleme sn)"]
    for r in rows:
        i = r["insights"] if isinstance(r["insights"], dict) else {}
        cap = (r.get("caption") or "").split("\n")[0][:60]
        avg = i.get("ig_reels_avg_watch_time")
        avg_s = f" · ort. {round(avg / 1000, 1)} sn" if isinstance(avg, (int, float)) else ""
        md.append(f"- {r['timestamp'][:10]} · {cap} — {i.get('views', '?')} / {i.get('reach', '?')} / "
                  f"{i.get('likes', r.get('like_count'))} / {i.get('comments', r.get('comments_count'))} / "
                  f"{i.get('shares', '?')} / {i.get('saved', '?')}{avg_s}"
                  + (f" ({i['note']})" if "note" in i else ""))
    md += ["", "## Son 28 gün (hesap)"]
    try:
        md += [f"- {m['name']}: {m['total_value']['value']}" for m in reach28["data"]]
    except Exception:
        md.append(f"- {reach28.get('note', '(veri yok)')}")
    md += ["", "## Takipçi ülkeleri"]
    try:
        res = country["data"][0]["total_value"]["breakdowns"][0]["results"]
        tot = sum(x["value"] for x in res) or 1
        for x in sorted(res, key=lambda x: -x["value"])[:8]:
            md.append(f"- {x['dimension_values'][0]}: {x['value']} (%{round(100 * x['value'] / tot, 1)})")
    except Exception:
        md.append(f"- {country.get('note', '(henüz veri yok — Instagram 100 takipçiden önce göstermeyebilir)')}")
    write_text(out / f"rapor_{rep['date']}.md", "\n".join(md) + "\n")
    write_text(out / "rapor_latest.md", "\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    try:
        main()
    except BaseException as e:  # Actions günlüğüne erişemeyen ajan için hatayı dosyaya yaz (token içermez)
        write_json(DATA / "instagram" / "hata.json", {"tarih": today(), "adim": "rapor", "hata": str(e)[:500]})
        raise
