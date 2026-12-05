import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

PASSWORD = "Brezzo13@13"
BASE_URL = "https://mabbox.bytel.fr"


def reboot_bbox():
    session = requests.Session()
    session.verify = False

    print("⏳ Connexion à la Bbox...")
    res_login = session.post(f"{BASE_URL}/api/v1/login", data={"Brezzo13@13": PASSWORD})

    if res_login.status_code != 200:
        print(f"❌ Échec de la connexion (Code HTTP: {res_login.status_code})")
        return

    print("🔑 Authentification réussie. Récupération du token de sécurité...")
    res_token = session.get(f"{BASE_URL}/api/v1/device/token")

    btoken = None
    if res_token.status_code == 200:
        try:
            data = res_token.json()
            if isinstance(data, list) and len(data) > 0:
                btoken = data[0].get("device", {}).get("token")
            elif isinstance(data, dict):
                btoken = (
                    data.get("device", {}).get("token")
                    or data.get("token")
                    or data.get("btoken")
                )
        except Exception as e:
            print(f"⚠️ Erreur lors de la lecture du JSON : {e}")

    if not btoken and res_token.text:
        btoken = res_token.text.strip().replace('"', "")

    if not btoken:
        print("❌ Impossible de récupérer le 'btoken'.")
        return

    print("⚡ Token obtenu. Envoi de l'ordre de redémarrage...")
    res_reboot = session.post(f"{BASE_URL}/api/v1/device/reboot?btoken={btoken}")

    if res_reboot.status_code == 200:
        print("✅ La Bbox va redémarrer dans quelques secondes.")
    else:
        print(f"❌ Échec de la commande de redémarrage (Code HTTP: {res_reboot.status_code})")


if __name__ == "__main__":
    reboot_bbox()
