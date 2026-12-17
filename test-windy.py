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
