import os
import json
import urllib.request
import urllib.parse
import urllib.error

api_key = os.environ["WU_API_KEY"]

params = urllib.parse.urlencode({
    "stationId": "IPATTI27",
    "format": "json",
    "units": "m",
    "numericPrecision": "decimal",
    "apiKey": api_key
})

url = "https://api.weather.com/v2/pws/observations/current?" + params

try:
    with urllib.request.urlopen(url, timeout=30) as response:
        data = json.load(response)
except urllib.error.HTTPError as error:
    raise SystemExit(f"Errore HTTP: {error.code}") from None
except urllib.error.URLError:
    raise SystemExit("Errore di connessione") from None

observations = data.get("observations", [])

if not observations:
    raise SystemExit("Nessuna osservazione disponibile")

obs = observations[0]

print("TEST WEATHER UNDERGROUND")
print("Stazione: IPATTI27")
print("----------------------------")
print(json.dumps(obs, indent=2, ensure_ascii=False))
print("----------------------------")
print("Lettura completata correttamente")
print("Nessun dato trasmesso a Windy")
