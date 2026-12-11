"""(İsteğe bağlı) Yenileme anahtarını kendi bilgisayarınızda almak için.

Kullanım:
  pip install google-auth-oauthlib
  python scripts/get_refresh_token.py client_secret.json

Tarayıcı açılır; YouTube KANALININ bağlı olduğu Google hesabıyla giriş yapıp izin verin.
Ekrana yazılan refresh token'ı GitHub Secrets'a YT_REFRESH_TOKEN olarak ekleyin.
Bu dosyayı ve token'ı kimseyle paylaşmayın, repoya eklemeyin.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent.common import SCOPES  # noqa: E402


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Kullanım: python scripts/get_refresh_token.py client_secret.json")
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    print("\nYT_CLIENT_ID     =", creds.client_id)
    print("YT_REFRESH_TOKEN =", creds.refresh_token)
    print("\n(YT_CLIENT_SECRET, client_secret.json dosyasındaki 'client_secret' değeridir.)")


if __name__ == "__main__":
    main()
