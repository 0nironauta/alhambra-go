"""Dibuja el calendario de partidas de OGS, al estilo de las contribuciones de GitHub.

Genera perfil/partidas.svg (un año) y perfil/partidas-movil.svg (medio año) para el
perfil de 0nironauta, y perfil/partidas-NUMERO.svg, con fondo propio, para cada INVITADOS.
Para sumar a alguien, añade su número de jugador de OGS a INVITADOS.
Uso: python scripts/partidas_ogs.py [--datos dias.json] [--hoy AAAA-MM-DD]
"""
import argparse
import json
import time
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

JUGADOR = 189523
INVITADOS = {645408: "delightfulagony"}
ZONA = ZoneInfo("Europe/Madrid")
SALIDA = Path(__file__).resolve().parent.parent / "perfil"
API = "https://online-go.com/api/v1/players/{}/games/?ordering=-ended&page_size=100&page={}"

# De 0 partidas a 4 o más: cuanto más brillante, más partidas
COLORES = ["#141a38", "#1b5a78", "#2496b5", "#5eeaff", "#e6fcff"]
MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()
LADO, PASO = 10, 13
IZQ, ARRIBA = 30, 50


def leer(url):
    for intento in range(4):
        try:
            pet = urllib.request.Request(url, headers={"User-Agent": "alhambra-go-calendario/1.0"})
            with urllib.request.urlopen(pet, timeout=60) as r:
                return json.load(r)
        except OSError:
            if intento == 3:
                raise
            time.sleep(10 * (intento + 1))


def descargar(jugador, desde):
    """Partidas terminadas por día (hora de Madrid), sin contar las anuladas."""
    dias, pagina = Counter(), 1
    while True:
        datos = leer(API.format(jugador, pagina))
        for p in datos["results"]:
            if not p["ended"]:
                continue  # en curso
            fin = datetime.fromisoformat(p["ended"].replace("Z", "+00:00")).astimezone(ZONA).date()
            if fin < desde:
                return dias
            if not p["annulled"]:
                dias[fin.isoformat()] += 1
        if not datos["next"]:
            return dias
        pagina += 1
        time.sleep(1)


def plural(n, uno, varios):
    return f"{n} {uno if n == 1 else varios}"


def dibujar(dias, inicio, hoy, periodo, fondo=False):
    lunes = inicio - timedelta(days=inicio.weekday())
    semanas = (hoy - lunes).days // 7 + 1
    ancho = IZQ + semanas * PASO
    alto = ARRIBA + 7 * PASO + 26
    celdas, meses, total, activos = [], [], 0, 0
    ultimo_mes_x = -99
    for i in range((hoy - lunes).days + 1):
        d = lunes + timedelta(days=i)
        if d < inicio:
            continue
        n = dias.get(d.isoformat(), 0)
        total += n
        activos += n > 0
        x, y = IZQ + i // 7 * PASO, ARRIBA + i % 7 * PASO
        celdas.append(f'<rect x="{x}" y="{y}" width="{LADO}" height="{LADO}" rx="1.5" fill="{COLORES[min(n, 4)]}"/>')
        if d.day == 1 and x - ultimo_mes_x > 24 and x < ancho - 20:
            meses.append(f'<text x="{x}" y="{ARRIBA - 8}">{MESES[d.month - 1]}</text>')
            ultimo_mes_x = x
    semana = "".join(
        f'<text x="0" y="{ARRIBA + f * PASO + 9}">{t}</text>' for f, t in ((0, "lun"), (2, "mié"), (4, "vie")))
    ly = ARRIBA + 7 * PASO + 10
    lx = ancho - 3 - 5 * PASO - 28
    leyenda = f'<text x="{lx - 6}" y="{ly + 9}" text-anchor="end">menos</text>' + "".join(
        f'<rect x="{lx + k * PASO}" y="{ly}" width="{LADO}" height="{LADO}" rx="1.5" fill="{c}"/>'
        for k, c in enumerate(COLORES)) + f'<text x="{lx + 5 * PASO + 3}" y="{ly + 9}">más</text>'
    titulo = f'{plural(total, "partida", "partidas")} {periodo}'
    m = 16 if fondo else 0
    w, h = ancho + 2 * m, alto + 2 * m
    caja = (f'<rect x="{0.5 - m}" y="{0.5 - m}" width="{w - 1}" height="{h - 1}" fill="#090c18" stroke="#1f3a4f"/>'
            if fondo else "")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-m} {-m} {w} {h}" width="{w}" height="{h}" role="img" aria-label="{titulo}">{caja}
<g font-family="'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace" font-size="12" fill="#98a2cc">
<text x="0" y="14" font-size="15" font-weight="600" fill="#fff">{titulo}</text>
{"".join(meses)}{semana}
<text x="{IZQ}" y="{ly + 9}">{plural(activos, "día activo", "días activos")}</text>
{leyenda}
</g>
{chr(10).join(celdas)}
</svg>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos")
    ap.add_argument("--hoy", type=date.fromisoformat, default=datetime.now(ZONA).date())
    a = ap.parse_args()
    ano = a.hoy - timedelta(days=364)
    medio = a.hoy - timedelta(days=181)
    dias = json.loads(Path(a.datos).read_text()) if a.datos else descargar(JUGADOR, ano)
    (SALIDA / "partidas.svg").write_text(dibujar(dias, ano, a.hoy, "en el último año"), encoding="utf-8")
    (SALIDA / "partidas-movil.svg").write_text(dibujar(dias, medio, a.hoy, "en seis meses"), encoding="utf-8")
    if a.datos:
        return
    for numero in INVITADOS:
        svg = dibujar(descargar(numero, ano), ano, a.hoy, "en el último año", fondo=True)
        (SALIDA / f"partidas-{numero}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
