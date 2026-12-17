import os
import requests

# Lettura Weather Underground
r = requests.get(
    "https://api.weather.com/v2/pws/observations/current",
    params={
        "stationId": "IPATTI27",
        "format": "json",
        "units": "m",
        "numericPrecision": "decimal",
        "apiKey": os.environ["WU_API_KEY"]
    },
    timeout=30
)

if r.status_code != 200:
    raise SystemExit(f"Errore Weather Underground: {r.status_code}")

obs = r.json()["observations"][0]
m = obs["metric"]

# Preparazione dati Windy
dati = {
    "id": "xMDWN0C",
    "time": obs["obsTimeUtc"],
    "temp": m.get("temp"),
    "humidity": obs.get("humidity"),
    "mbar": m.get("pressure"),
    "winddir": obs.get("winddir"),
    "dewpoint": m.get("dewpt"),
    "uv": obs.get("uv"),
    "solarradiation": obs.get("solarRadiation"),
    "stationtype": "Ventus W850"
}

if m.get("windSpeed") is not None:
    dati["wind"] = m["windSpeed"] / 3.6

if m.get("windGust") is not None:
    dati["gust"] = m["windGust"] / 3.6

dati = {k: v for k, v in dati.items() if v is not None}

# Trasmissione Windy API v2
risposta = requests.get(
    "https://stations.windy.com/api/v2/observation/update",
    params=dati,
    headers={
        "Authorization": "Bearer " + os.environ["WINDY_PASSWORD"]
    },
    timeout=30
)

print("Dati meteorologici:", dati)
print("Risposta Windy:", risposta.status_code)

if risposta.status_code == 200:
    print("Trasmissione accettata da Windy!")
else:
    raise SystemExit("Trasmissione non riuscita")
