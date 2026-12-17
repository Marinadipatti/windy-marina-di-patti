import os
import requests

r = requests.get(
    "https://api.weather.com/v2/pws/observations/all/1day",
    params={
        "stationId": "IPATTI27",
        "format": "json",
        "units": "m",
        "numericPrecision": "decimal",
        "apiKey": os.environ["WU_API_KEY"]
    },
    timeout=30
)

print("Risposta Weather Underground:", r.status_code)

if r.status_code != 200:
    raise SystemExit("Errore lettura storico")

obs = r.json()["observations"]

print("Numero rilevazioni:", len(obs))

for o in sorted(obs, key=lambda x: x["epoch"])[-20:]:
    m = o.get("metric", {})
    print(
        o.get("obsTimeLocal"),
        "Accumulo:", m.get("precipTotal"),
        "Intensita:", m.get("precipRate")
    )

print("Test completato. Nessun dato inviato a Windy.")
