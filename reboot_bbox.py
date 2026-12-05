import os
import sys
import requests
import urllib3

# Désactive les avertissements liés au certificat auto-signé de la Bbox
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- CONFIGURATION ---
# Tu peux soit définir la variable d'environnement BBOX_PASSWORD,
# soit remplacer "TON_MOT_DE_PASSE_ADMIN" directement ici.
PASSWORD = os.environ.get("BBOX_PASSWORD", "TON_MOT_DE_PASSE_ADMIN")

# Adresses possibles de la Bbox (testées dans l'ordre)
URLS = [
    "https://mabbox.bytel.fr",
    "https://192.168.1.254",
    "http://192.168.1.254",
]
# ---------------------


def try_login(session: requests.Session, base_url: str, password: str):
    """Tente de se connecter à la Bbox via plusieurs formats supportés selon le firmware."""
    login_url = f"{base_url}/api/v1/login"
    payloads = [
        {"password": password},
        {"password": password, "remember": 1},
    ]

    last_response = None
    for payload in payloads:
        try:
            resp = session.post(login_url, data=payload, timeout=8)
            last_response = resp
            if resp.status_code == 200:
                return resp, None
            if resp.status_code == 429:
                return resp, "Trop de requêtes (HTTP 429). Patiente 10 à 15 minutes avant de réessayer."
        except requests.RequestException as exc:
            last_response = exc

    return last_response, None


def extract_btoken(session: requests.Session, base_url: str):
    """Récupère le btoken nécessaire pour valider l'action de redémarrage."""
    token_url = f"{base_url}/api/v1/device/token"
    try:
        res_token = session.get(token_url, timeout=8)
    except requests.RequestException as exc:
        print(f"❌ Erreur réseau lors de la récupération du token : {exc}")
        return None

    if res_token.status_code != 200:
        print(f"❌ Échec récupération token (HTTP {res_token.status_code}) : {res_token.text}")
        return None

    btoken = None
    try:
        data = res_token.json()
        if isinstance(data, list) and data:
            btoken = data[0].get("device", {}).get("token") or data[0].get("token")
        elif isinstance(data, dict):
            btoken = (
                data.get("device", {}).get("token")
                or data.get("token")
                or data.get("btoken")
            )
    except ValueError:
        pass

    if not btoken and res_token.text:
        btoken = res_token.text.strip().strip('"')

    return btoken


def reboot_bbox():
    if not PASSWORD or PASSWORD == "TON_MOT_DE_PASSE_ADMIN":
        print("⚠️ Renseigne ton mot de passe admin dans PASSWORD ou via BBOX_PASSWORD.")
        sys.exit(1)

    session = requests.Session()
    session.verify = False
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    active_url = None
    for base_url in URLS:
        print(f"⏳ Tentative de connexion via {base_url}...")
        res_login, error_msg = try_login(session, base_url, PASSWORD)

        if error_msg:
            print(f"❌ {error_msg}")
            sys.exit(1)

        if isinstance(res_login, requests.Response):
            if res_login.status_code == 200:
                active_url = base_url
                break
            print(
                f"⚠️ Échec sur {base_url} (HTTP {res_login.status_code}) : {res_login.text.strip()}"
            )
        else:
            print(f"⚠️ {base_url} inaccessible ({res_login})")

    if not active_url:
        print("❌ Impossible de s'authentifier auprès de la Bbox.")
        sys.exit(1)

    print("🔑 Authentification réussie. Récupération du token de sécurité...")
    btoken = extract_btoken(session, active_url)
    if not btoken:
        print("❌ Impossible de récupérer le 'btoken'.")
        sys.exit(1)

    print("⚡ Token obtenu. Envoi de l'ordre de redémarrage...")
    reboot_url = f"{active_url}/api/v1/device/reboot?btoken={btoken}"
    try:
        res_reboot = session.post(reboot_url, timeout=8)
    except requests.RequestException as exc:
        print(f"❌ Erreur lors de l'envoi du redémarrage : {exc}")
        sys.exit(1)

    if res_reboot.status_code == 200:
        print("✅ Ordre envoyé : la Bbox va redémarrer dans quelques secondes.")
    else:
        print(
            f"❌ Échec de la commande de redémarrage (HTTP {res_reboot.status_code}) : {res_reboot.text.strip()}"
        )
        sys.exit(1)


if __name__ == "__main__":
    reboot_bbox()
