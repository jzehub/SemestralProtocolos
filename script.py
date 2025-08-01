import requests, json
from requests.auth import HTTPBasicAuth
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

IP = "10.0.0.5"
AUTH = HTTPBasicAuth("admin", "Protocolos321")
HEADERS = {"Accept": "application/yang-data+json", "Content-Type": "application/yang-data+json"}
BASE = f"https://{IP}/restconf/data"


def patch(uri, payload):
    r = requests.patch(BASE + uri, auth=AUTH, headers=HEADERS, json=payload, verify=False)
    print(uri, "→", r.status_code)
    if r.status_code not in [200, 204]:
        print("   Error:", r.text)


def get_and_save(uri, fname):
    r = requests.get(BASE + uri, auth=AUTH, headers=HEADERS, verify=False)
    print(uri, "→", r.status_code)
    if r.status_code == 200:
        with open(fname, "w") as f:
            json.dump(r.json(), f, indent=4)
        print("   Saved:", fname)
    else:
        print("   No data available or endpoint not present.")


def config_eigrp(asn=100, rid="1.1.1.1", interfaces=["GigabitEthernet1"]):
    uri = "/Cisco-IOS-XE-native:native/router/Cisco-IOS-XE-eigrp:eigrp"
    payload = {
        "Cisco-IOS-XE-eigrp:eigrp": [{
            "id": asn,
            "address-family": {
                "ipv6": [{
                    "af-name": "ipv6",
                    "vrf": "default",
                    "type": "unicast",
                    "autonomous-system": asn,
                    "router-id": rid,
                    "eigrp-interface": [{"name": i} for i in interfaces]
                }]
            }
        }]
    }
    patch(uri, payload)


def main():
    print(" Configurando EIGRP IPv6...")
    config_eigrp()

    print("\n Estado de interfaces:")
    get_and_save("/Cisco-IOS-XE-eigrp:eigrp", "eigrp_config.json")

    print("\n Tabla de rutas (IPv6 incluidas):")
    get_and_save("/Cisco-IOS-XE-eigrp-oper:eigrp-oper-data", "eigrp_neighbors.json")

    print("\n Proceso terminado. Evidencias generadas.")

if __name__ == "__main__":
    main()