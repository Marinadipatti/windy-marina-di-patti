import os
import requests

params = {
    "stationId": "IPATTI27",
    "format": "json",
    "units": "m",
    "numericPrecision": "decimal",
    "apiKey": os.environ["WU_API_KEY"]
}

# Lettura Weather Underground
r = requests.get(
    "https://api.weather.com/v2/pws/observations/current",
    params=params,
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

# Calcolo precipitazioni ultima ora
try:
    storico = requests.get(
        "https://api.weather.com/v2/pws/observations/all/1day",
        params=params,
        timeout=30
    )
    storico.raise_for_status()

    fine = obs["epoch"]
    inizio = fine - 3600

    rilevazioni = {}

    for o in storico.json()["observations"] + [obs]:
        totale = o.get("metric", {}).get("precipTotal")
        if totale is not None and totale >= 0:
            rilevazioni[o["epoch"]] = (
                totale,
                o["obsTimeLocal"][:10]
            )

    precedenti = [
        t for t in rilevazioni
        if t <= inizio
    ]

    if not precedenti:
        raise ValueError("Storico insufficiente")

    base = max(precedenti)

    if inizio - base > 600:
        raise ValueError("Storico incompleto")

    tempi = sorted(
        t for t in rilevazioni
        if base <= t <= fine
    )

    if tempi[-1] != fine:
        raise ValueError("Accumulo attuale mancante")

    pioggia = 0.0

    for a, b in zip(tempi, tempi[1:]):
        if b - a > 600:
            raise ValueError("Interruzione rilevazioni")

        prima, giorno_a = rilevazioni[a]
        dopo, giorno_b = rilevazioni[b]

        if giorno_a != giorno_b:
            incremento = dopo
        elif dopo >= prima:
            incremento = dopo - prima
        else:
            raise ValueError("Accumulo anomalo")

        frazione = (b - max(a, inizio)) / (b - a)
        pioggia += incremento * frazione

    dati["precip"] = round(pioggia, 2)
    print("Pioggia ultima ora:", dati["precip"], "mm")

except Exception:
    print("Pioggia oraria non disponibile: dato omesso")

dati = {k: v for k, v in dati.items() if v is not None}

# Trasmissione Windy API v2
windy_ok = False
pws_ok = False

try:
    risposta = requests.get(
        "https://stations.windy.com/api/v2/observation/update",
        params=dati,
        headers={
            "Authorization": "Bearer " + os.environ["WINDY_PASSWORD"]
        },
        timeout=30
    )

    print("Risposta Windy:", risposta.status_code)
    windy_ok = risposta.status_code == 200

    if windy_ok:
        print("Trasmissione accettata da Windy!")

except Exception:
    print("Errore di trasmissione Windy")
if not windy_ok:
    raise SystemExit("Trasmissione Windy non riuscita")

raise SystemExit(0)
# Trasmissione PWSWeather
from datetime import datetime, timezone

def converti(valore, fattore, offset=0):
    if valore is None:
        return None
    return round(valore * fattore + offset, 4)

try:
    dati_pws = {
        "ID": "PWL8PBI1L",
        "PASSWORD": os.environ["PWS_API_KEY"],
        "dateutc": datetime.fromtimestamp(
            obs["epoch"], timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S"),
        "tempf": converti(m.get("temp"), 1.8, 32),
        "dewptf": converti(m.get("dewpt"), 1.8, 32),
        "humidity": obs.get("humidity"),
        "baromin": converti(m.get("pressure"), 0.029529983),
        "winddir": obs.get("winddir"),
        "windspeedmph": converti(m.get("windSpeed"), 0.621371),
        "windgustmph": converti(m.get("windGust"), 0.621371),
        "rainin": converti(dati.get("precip"), 1 / 25.4),
        "dailyrainin": converti(m.get("precipTotal"), 1 / 25.4),
        "solarradiation": obs.get("solarRadiation"),
        "UV": obs.get("uv"),
        "softwaretype": "Ventus W850",
        "action": "updateraw"
    }

    dati_pws = {
        k: v for k, v in dati_pws.items()
        if v is not None
    }

    risposta_pws = requests.get(
        "https://pwsupdate.pwsweather.com/api/v1/submitwx",
        params=dati_pws,
        timeout=30,
        allow_redirects=False
    )

    print("Risposta PWSWeather:", risposta_pws.status_code)

    pws_ok = (
        risposta_pws.status_code == 200
        and risposta_pws.text.strip().lower().startswith("success")
    )

    if pws_ok:
        print("Trasmissione accettata da PWSWeather!")
    else:
        print("PWSWeather: accettazione da verificare")

except Exception:
    print("Errore di trasmissione PWSWeather")

if not windy_ok or not pws_ok:
    raise SystemExit("Una o piu trasmissioni da verificare")
