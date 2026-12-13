import urllib.request
import urllib.parse
import json
import time
import os
import sys
import threading
from datetime import timezone, timedelta
from email.utils import parsedate_to_datetime


def limpiar_pantalla():
    if os.name == 'nt':
        os.system('cls')
    else:
        os.environ.setdefault('TERM', 'xterm-256color')
        os.system('clear')


def clasificar_intensidad(mm_hora):
    if mm_hora <= 0:
        return "Sin lluvia"
    elif mm_hora < 0.5:
        return "Llovizna / Garúa fina"
    elif mm_hora <= 2.5:
        return "Lluvia débil"
    elif mm_hora <= 10.0:
        return "Lluvia moderada"
    elif mm_hora <= 30.0:
        return "Lluvia fuerte"
    else:
        return "Torrencial"


def buscar_lugares(ciudad_pais, municipio_distrito):
    if ciudad_pais and municipio_distrito:
        consulta = f"{municipio_distrito}, {ciudad_pais}"
    else:
        consulta = municipio_distrito or ciudad_pais

    consulta_cod = urllib.parse.quote(consulta)

    dominio = "nominatim." + "openstreetmap.org"
    ruta = f"/search?q={consulta_cod}&format=json&addressdetails=1&limit=8&accept-language=es"
    url = "https://" + dominio + ruta

    req = urllib.request.Request(
        url,
        headers={'User-Agent': 'MonitorLluviaTermux/1.0'}
    )

    with urllib.request.urlopen(req, timeout=15) as respuesta:
        return json.loads(respuesta.read().decode('utf-8'))


def consultar_lluvia_y_pronostico(lat, lon, nombre_lugar):
    dominio = "api." + "open-meteo.com"
    ruta = (
        f"/v1/forecast?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,precipitation,rain"
        "&minutely_15=precipitation"
        "&hourly=precipitation_probability,precipitation"
        "&forecast_minutely_15=24"
        "&forecast_hours=14"
        "&timezone=auto"
    )
    url_clima = "https://" + dominio + ruta

    req = urllib.request.Request(
        url_clima,
        headers={'User-Agent': 'MonitorLluviaTermux/1.0'}
    )

    with urllib.request.urlopen(req, timeout=15) as resp:
        fecha_http = resp.headers.get('Date')
        datos = json.loads(resp.read().decode('utf-8'))

    offset_segundos = datos.get('utc_offset_seconds', 0)
    zona_nombre = datos.get('timezone', 'UTC')
    tz_local = timezone(timedelta(seconds=offset_segundos))

    if fecha_http:
        dt_utc = parsedate_to_datetime(fecha_http)
        dt_local = dt_utc.astimezone(tz_local)
        fecha_hora_red = f"{dt_local.strftime('%d/%m/%Y %H:%M:%S')} ({zona_nombre})"
    else:
        fecha_hora_red = f"{datos['current']['time'].replace('T', ' ')} ({zona_nombre})"

    temp_actual = datos['current']['temperature_2m']
    lluvia_actual = datos['current']['precipitation']
    hora_actual_iso = datos['current']['time']
    bloques_15m = datos['minutely_15']['precipitation']

    horas_lista = datos['hourly']['time']
    prob_lista = datos['hourly']['precipitation_probability']
    mm_lista = datos['hourly']['precipitation']

    hay_lluvia = lluvia_actual is not None and lluvia_actual > 0
    tasa_actual = (lluvia_actual * 4) if hay_lluvia else 0.0
    intensidad_actual = clasificar_intensidad(tasa_actual) if hay_lluvia else ""

    limpiar_pantalla()

    print("=" * 68)
    print(f"FECHA Y HORA (Red): {fecha_hora_red}")
    print(f"ZONA: {nombre_lugar}")
    print(f"COORDENADAS: {float(lat):.5f}, {float(lon):.5f}")
    print("=" * 68)
    print("ESTADO EN TIEMPO REAL:")
    print(f"  Temperatura actual: {temp_actual} °C")
    print(f"  Precipitación (15 min): {lluvia_actual} mm")

    if hay_lluvia:
        print("  Condición: ESTÁ LLOVIENDO ahora.")
        print(f"  Intensidad: {intensidad_actual} (~{tasa_actual:.1f} mm/h)")

        bloques_con_lluvia = 0
        for mm in bloques_15m:
            if mm is not None and mm > 0:
                bloques_con_lluvia += 1
            else:
                break

        minutos_estimados = bloques_con_lluvia * 15
        if minutos_estimados > 0:
            print(f"  Duración estimada: ~{minutos_estimados} minutos.")
        else:
            print("  Duración estimada: < 15 minutos.")
    else:
        print("  Condición: NO está lloviendo ahora.")

    print("-" * 68)
    print("PRONÓSTICO PRÓXIMAS 12 HORAS:")

    hora_corte = hora_actual_iso[:13]
    mostrados = 0
    for i, tiempo_h in enumerate(horas_lista):
        if tiempo_h[:13] > hora_corte and mostrados < 12:
            hora_sola = tiempo_h.split('T')[1]
            prob = prob_lista[i] if prob_lista[i] is not None else 0
            mm_h = mm_lista[i] if mm_lista[i] is not None else 0.0
            tipo = clasificar_intensidad(mm_h)

            print(f"  {hora_sola} -> Prob:{prob:>3}% | {mm_h:.1f} mm/h ({tipo})")
            mostrados += 1

    print("=" * 68)
    print("Actualizando cada 30s | Regresar al menú inicial: presionar tecla Enter | [Ctrl + C] Salir")

    if hay_lluvia:
        texto_alerta = f"ALERTA DE LLUVIA: {intensidad_actual.upper()} (~{tasa_actual:.1f} MM/H)"
        return texto_alerta
    return None


def esperar_30s_o_enter(texto_alerta=None):
    """Espera hasta 30s; si hay lluvia, parpadea el rectángulo en el ancho de línea."""
    pulsado = threading.Event()

    def escuchar_enter():
        try:
            if sys.stdin and sys.stdin.isatty():
                sys.stdin.readline()
                pulsado.set()
        except Exception:
            pass

    if sys.stdin and sys.stdin.isatty():
        threading.Thread(target=escuchar_enter, daemon=True).start()

    if not texto_alerta:
        fin = time.monotonic() + 30
        while time.monotonic() < fin:
            if pulsado.is_set():
                return True
            time.sleep(0.2)
        return pulsado.is_set()

    # Parpadeo de franja de ancho completo cuando se detecta lluvia
    print()
    visible = True
    ultimo_cambio = time.monotonic()
    fin = time.monotonic() + 30

    try:
        while time.monotonic() < fin:
            if pulsado.is_set():
                return True

            ahora = time.monotonic()
            if ahora - ultimo_cambio >= 0.7:
                visible = not visible
                ultimo_cambio = ahora

            try:
                ancho = os.get_terminal_size().columns
            except OSError:
                ancho = 68

            if visible:
                linea = f"\033[44;97m{texto_alerta[:ancho].center(ancho)}\033[0m"
            else:
                linea = " " * ancho

            sys.stdout.write("\r" + linea)
            sys.stdout.flush()
            time.sleep(0.1)
    finally:
        try:
            ancho = os.get_terminal_size().columns
        except OSError:
            ancho = 68
        sys.stdout.write("\r" + (" " * ancho) + "\r\033[0m")
        sys.stdout.flush()

    return pulsado.is_set()


def monitorear_continuo(lat, lon, nombre_lugar):
    while True:
        alerta_lluvia = None
        try:
            alerta_lluvia = consultar_lluvia_y_pronostico(lat, lon, nombre_lugar)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            print(f"\n[Aviso] Error temporal de red: {e}")
            print("Reintentando en 30 segundos... | Regresar al menú inicial: presionar tecla Enter | [Ctrl + C] Salir")

        if esperar_30s_o_enter(alerta_lluvia):
            limpiar_pantalla()
            return


def main():
    try:
        while True:
            print("=" * 68)
            print("  MONITOR DE LLUVIA Y TEMPERATURA                 ([Ctrl + C] Salir)")
            print("=" * 68)
            ciudad_pais = input("1. País o ciudad (opcional, ej. Lima, Perú): ").strip()
            municipio_distrito = input("2. Municipio, barrio o distrito: ").strip()

            if not ciudad_pais and not municipio_distrito:
                limpiar_pantalla()
                continue

            try:
                resultados = buscar_lugares(ciudad_pais, municipio_distrito)
                if not resultados:
                    print("\nNo se encontraron coincidencias.\n")
                    continue

                print("\nSelecciona la ubicación exacta:")
                for idx, item in enumerate(resultados, 1):
                    print(f"  [{idx}] {item['display_name']}")
                print("  [0] Nueva búsqueda")

                opcion = input("\nElige un número: ").strip()
                if not opcion.isdigit():
                    print("\nOpción no válida.\n")
                    continue

                num = int(opcion)
                if num == 0:
                    limpiar_pantalla()
                    continue
                if 1 <= num <= len(resultados):
                    elegido = resultados[num - 1]
                    monitorear_continuo(
                        elegido['lat'],
                        elegido['lon'],
                        elegido['display_name']
                    )
                else:
                    print("\nNúmero fuera de rango.\n")

            except KeyboardInterrupt:
                raise
            except Exception as e:
                print(f"\nError al procesar la búsqueda: {e}\n")

    except KeyboardInterrupt:
        print("\n\nPrograma finalizado.")
        sys.exit(0)


if __name__ == "__main__":
    main()
