# Çal Bakalım – YouTube ajanı

Ücretsiz, kendi kullanımınız için bir YouTube yönetim sistemi.

- **GitHub Actions** (ücretsiz) her sabah kanal verisini, trendleri ve cevaplanmamış yorumları toplar.
- **Claude** bu verileri okuyup haftalık/aylık plan, yorum cevap taslakları ve video metinleri hazırlar.
- Siz onay verince Actions cevapları gönderir ve videoları yükler.

```
config.yaml                 ayarlar (anahtar kelimeler, kategoriler…)
scripts/report.py           kanal analiz raporu
scripts/trends.py           Türkiye trendleri + rakip aramaları
scripts/comments_fetch.py   cevaplanmamış yorumlar
scripts/comments_reply.py   onaylı cevapları gönderir
scripts/upload.py           video yükler
.github/workflows/          zamanlanmış ve tetiklenen işler
data/                       tüm çıktılar (raporlar, trendler, yorumlar, yüklemeler)
plans/                      Claude'un haftalık/aylık planları
CLAUDE.md                   Claude'un çalışma talimatı
```

## Kurulum

### 1. Google Cloud (okan.ilker@gmail.com)
1. https://console.cloud.google.com → yeni proje: `calbakalim-agent`
2. **APIs & Services → Library**: `YouTube Data API v3` ve `YouTube Analytics API` → Enable
3. **OAuth consent screen** (Google Auth Platform):
   - User type: **External**, uygulama adı: `Calbakalim Agent`, destek e-postası: kendi adresiniz
   - **Audience → Test users**: YouTube kanalının bağlı olduğu Gmail adresini ekleyin
   - Sonra **Publish app → In production** yapın. (Testing modunda yetki 7 günde bir düşer.
     Doğrulama gerekmez; giriş sırasında "Google bu uygulamayı doğrulamadı" uyarısında
     *Gelişmiş → devam et* demeniz yeterli.)
4. **Clients → Create client**: tür **Web application**, Authorized redirect URI:
   `https://developers.google.com/oauthplayground`
   Oluşan **Client ID** ve **Client secret** değerlerini not edin.

### 2. Yenileme anahtarı (refresh token)
1. https://developers.google.com/oauthplayground açın → sağ üstte ⚙️
   → **Use your own OAuth credentials** işaretleyin, Client ID ve Client secret'ı girin.
2. Soldaki kutuya şu üç kapsamı (aralarında boşlukla) yazın → **Authorize APIs**:
   ```
   https://www.googleapis.com/auth/youtube.force-ssl https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/youtube.upload
   ```
3. **YouTube kanalının bağlı olduğu hesapla** giriş yapın, kanal seçiminde @CalBakalimOyun'u seçin, izin verin.
4. **Exchange authorization code for tokens** → çıkan **Refresh token** değerini kopyalayın.

(Alternatif: bilgisayarınızda Python varsa `python scripts/get_refresh_token.py client_secret.json`.)

### 3. GitHub
1. GitHub'da **private** bir repo açın: `calbakalim-agent` ve bu dosyaları yükleyin.
2. **Settings → Secrets and variables → Actions → New repository secret** ile üç sır ekleyin:
   `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
3. **Actions** sekmesi → *Günlük veri toplama* → **Run workflow**. Birkaç dakika sonra `data/reports/latest.md` oluşur.

## Video yükleme hakkında önemli not
YouTube, denetimden (audit) geçmemiş API projelerinden yüklenen videoları **kalıcı olarak "özel"** kilitler
ve bu kilit sonradan açılamaz. Bu yüzden:
- Denetim tamamlanana kadar videoları **YouTube Studio'dan elle** yükleyin; başlık, açıklama, etiket ve
  zamanlamayı Claude hazırlar, siz kopyalayıp yapıştırırsınız.
- Denetim ücretsizdir: https://support.google.com/youtube/contact/yt_api_form
  Onay gelince `config.yaml` içinde `upload.audited: true` yapın; otomatik yükleme açılır.

## Güvenlik
- `client_secret*.json` dosyalarını ve token'ları repoya **asla** eklemeyin (.gitignore bunu engeller).
- Token'ı iptal etmek için: https://myaccount.google.com/permissions
