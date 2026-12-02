# ==============================================================================
# SUITE TÉCNICA DE DIAGNÓSTICO EN REFRIGERACIÓN (COMPRESOR + FILTRO SECADOR)
# ==============================================================================

FACTOR_LRA_RLA = 5.5  # Relación típica de referencia (LRA ≈ 5.5 * RLA) en compresores


def pedir_flotante(mensaje: str, permitir_negativo: bool = True) -> float:
    """Solicita un número decimal por terminal validando errores y coma decimal."""
    while True:
        dato = input(mensaje).strip().replace(",", ".")
        try:
            valor = float(dato)
            if not permitir_negativo and valor < 0:
                print("[Aviso] El valor no puede ser negativo. Intenta nuevamente.")
                continue
            return valor
        except ValueError:
            print("[Error] Ingresa un valor numérico válido (ej. 15.5 o -2.0).")


def pedir_flotante_opcional(mensaje: str, permitir_negativo: bool = False):
    """
    Solicita un número decimal opcional. Si se deja en blanco (Enter), devuelve None.
    """
    while True:
        dato = input(mensaje).strip().replace(",", ".")
        if dato == "":
            return None
        try:
            valor = float(dato)
            if not permitir_negativo and valor < 0:
                print("[Aviso] El valor no puede ser negativo. Intenta nuevamente.")
                continue
            return valor
        except ValueError:
            print("[Error] Ingresa un valor numérico válido o deja vacío (Enter).")


def pedir_si_no(mensaje: str) -> bool:
    """Solicita una respuesta booleana clara (s/n) por terminal."""
    while True:
        resp = input(mensaje).strip().lower()
        if resp in ("s", "si", "sí", "1", "true", "t"):
            return True
        if resp in ("n", "no", "0", "false", "f"):
            return False
        print("[Aviso] Respuesta no válida. Escribe 's' para sí o 'n' para no.")


def pedir_opcion(mensaje: str, opciones_validas: dict) -> str:
    """Solicita una opción controlada por terminal y devuelve el valor normalizado."""
    while True:
        resp = input(mensaje).strip().upper()
        if resp in opciones_validas:
            return opciones_validas[resp]
        opciones_str = ", ".join(dict.fromkeys(opciones_validas.values()))
        print(f"[Aviso] Opción no válida. Valores permitidos: {opciones_str}.")


def resolver_rla_lra(rla_ingresado=None, lra_ingresado=None, factor: float = FACTOR_LRA_RLA) -> dict:
    """
    Calcula RLA o LRA cuando solo se dispone de uno de los dos valores.
    Si se ingresan ambos, conserva ambos sin modificarlos.
    """
    rla_calculado = False
    lra_calculado = False

    if rla_ingresado is not None and lra_ingresado is not None:
        rla = rla_ingresado
        lra = lra_ingresado
    elif rla_ingresado is not None and lra_ingresado is None:
        rla = rla_ingresado
        lra = rla * factor
        lra_calculado = True
    elif lra_ingresado is not None and rla_ingresado is None:
        lra = lra_ingresado
        rla = lra / factor if factor > 0 else 0.0
        rla_calculado = True
    else:
        rla = 0.0
        lra = 0.0
        rla_calculado = True
        lra_calculado = True

    return {
        "rla": rla,
        "lra": lra,
        "rla_calculado": rla_calculado,
        "lra_calculado": lra_calculado,
        "factor": factor
    }


def pedir_rla_o_lra() -> dict:
    """
    Solicita RLA y/o LRA de forma flexible:
    - Permite ingresar solo RLA, solo LRA, o ambos.
    - Si falta uno, lo calcula automáticamente y muestra el resultado.
    """
    print("   -> Datos eléctricos de placa (puedes ingresar RLA, LRA o ambos; Enter si no figura):")
    while True:
        rla_val = pedir_flotante_opcional("      * RLA nominal de placa (A) [Enter si no aparece]: ", permitir_negativo=False)
        lra_val = pedir_flotante_opcional("      * LRA rotor bloqueado de placa (A) [Enter si no aparece]: ", permitir_negativo=False)

        if rla_val is None and lra_val is None:
            print("[Aviso] Debes ingresar al menos RLA o LRA para calcular la referencia.")
            continue

        info = resolver_rla_lra(rla_val, lra_val)

        if info["rla_calculado"]:
            print(f"      [Cálculo] RLA estimado desde LRA ({lra_val:.2f} A / {info['factor']}): {info['rla']:.2f} A")
        if info["lra_calculado"]:
            print(f"      [Cálculo] LRA estimado desde RLA ({rla_val:.2f} A × {info['factor']}): {info['lra']:.2f} A")

        return info


def diagnostico_filtro(temp_entrada, temp_filtro, temp_salida, refrigerante="R404A", ventilacion="forzada"):
    """
    Calcula delta T (caída térmica en el filtro) y genera diagnóstico del filtro secador
    considerando refrigerante y tipo de ventilación.
    """
    ref_norm = refrigerante.strip().upper()
    if ref_norm == "R134A":
        ref_norm = "R134a"
    vent_norm = ventilacion.strip().lower()

    # Caída térmica entre salida del condensador y filtro secador (positivo = filtro más frío)
    caida_T = temp_salida - temp_filtro

    rangos = {
        "R404A": {
            "forzada": {"condensacion": (40, 45), "filtro": (40, 44), "capilar": (41, 43)},
            "no forzada": {"condensacion": (35, 40), "filtro": (35, 38), "capilar": (36, 38)}
        },
        "R134a": {
            "forzada": {"condensacion": (38, 42), "filtro": (38, 41), "capilar": (39, 41)},
            "no forzada": {"condensacion": (33, 38), "filtro": (33, 36), "capilar": (34, 36)}
        }
    }

    if ref_norm not in rangos:
        print("\n[Aviso Filtro] Refrigerante fuera de tabla específica (solo R404A o R134a).")
        return {"Error": "Refrigerante no soportado. Use R404A o R134a."}
    if vent_norm not in rangos[ref_norm]:
        print("\n[Aviso Filtro] Tipo de ventilación no válido. Use 'forzada' o 'no forzada'.")
        return {"Error": "Tipo de ventilación no válido. Use 'forzada' o 'no forzada'."}

    rango = rangos[ref_norm][vent_norm]

    if caida_T < -1:
        diagnostico = "Anomalía térmica: filtro más caliente que la salida del condensador (verificar medición o retorno de calor)."
    elif caida_T <= 3:
        diagnostico = "Normal: ΔT ≤ 3 °C (sin restricción apreciable)."
    elif 3 < caida_T <= 5:
        diagnostico = "Alerta: ΔT entre 3 °C y 5 °C, revisar posible restricción parcial."
    else:
        diagnostico = "Problema: ΔT > 5 °C, expansión prematura por obstrucción o saturación del filtro."

    print("\n" + "=" * 56)
    print("   REPORTE DE DIAGNÓSTICO DE FILTRO SECADOR")
    print("=" * 56)
    print(f"Refrigerante                  : {ref_norm}")
    print(f"Ventilación                   : {vent_norm}")
    print(f"Temp. entrada condensador     : {temp_entrada:.1f} °C")
    print(f"Temp. salida condensador      : {temp_salida:.1f} °C")
    print(f"Temp. filtro secador          : {temp_filtro:.1f} °C")
    print(f"Caída térmica ΔT (Sal - Filt) : {caida_T:.1f} °C")
    print("-" * 56)
    print("Rangos típicos de referencia:")
    print(f"  - Condensación   : {rango['condensacion'][0]}–{rango['condensacion'][1]} °C")
    print(f"  - Filtro secador : {rango['filtro'][0]}–{rango['filtro'][1]} °C")
    print(f"  - Entrada capilar: {rango['capilar'][0]}–{rango['capilar'][1]} °C")
    print("-" * 56)
    print(f"Diagnóstico: {diagnostico}")
    print("=" * 56 + "\n")

    return {"diagnostico": diagnostico, "delta_T": caida_T}


def diagnosticar_sistema(
    refrigerante: str,
    presion_baja_marcha: float,
    presion_reposo: float,
    amperaje_medido: float,
    amperaje_nominal: float,
    temp_ambiente: float,
    temp_salida_cond: float,
    temp_filtro: float,
    temp_cabina: float,
    cond_tiene_ventilador: bool,
    vent_condensador_ok: bool,
    evap_tiene_ventilador: bool,
    vent_evaporador_ok: bool,
    lra_referencia: float = None,
    rla_es_estimado: bool = False
) -> dict:
    """
    Motor de diagnóstico técnico-comercial basado en termodinámica,
    mecánica de compresores herméticos y transferencia de calor.
    """
    ref = refrigerante.upper().strip()
    ratio_amp = amperaje_medido / amperaje_nominal if amperaje_nominal > 0 else 1.0
    salto_filtro = temp_salida_cond - temp_filtro
    subenfriamiento_aprox = temp_salida_cond - temp_ambiente

    presiones_reposo_min = {
        "R134A": 60.0,
        "R404A": 135.0,
        "R290": 105.0,
        "R22": 115.0
    }
    p_rep_esperada = presiones_reposo_min.get(ref, 60.0)

    diagnostico = []
    estado_valvulas = "BUENAS (Sello y compresión verificados)"
    accion_recomendada = []

    # 1. EVALUACIÓN DE FUGA SEVERA DE REFRIGERANTE
    if presion_baja_marcha < 0 and presion_reposo < (p_rep_esperada * 0.65) and salto_filtro < 4:
        diagnostico.append("FUGA SEVERA DE REFRIGERANTE (Falta de masa líquida en el sistema)")
        estado_valvulas = f"BUENAS (El compresor logra generar vacío de {presion_baja_marcha:.1f} PSI)"
        accion_recomendada.extend([
            "Presurizar con nitrógeno seco (150-200 PSI) y localizar fuga.",
            "Cambiar filtro secador obligatoriamente (ingresó humedad por trabajar en vacío).",
            "Realizar vacío profundo (<500 micrones) y cargar por peso según placa."
        ])

    # 2. EVALUACIÓN DE OBSTRUCCIÓN EN FILTRO SECADOR O TUBO CAPILAR
    if presion_baja_marcha < 2 and (salto_filtro >= 5 or temp_filtro < temp_ambiente - 2):
        diagnostico.append("OBSTRUCCIÓN EN FILTRO SECADOR O TUBO CAPILAR")
        estado_valvulas = f"BUENAS (Logra succionar hasta {presion_baja_marcha:.1f} PSI)"
        accion_recomendada.extend([
            f"Caída térmica detectada en filtro ({salto_filtro:.1f} °C de diferencia por expansión prematura).",
            "Recuperar gas, reemplazar filtro secador y verificar flujo libre en capilar/VET.",
            "Hacer barrido con nitrógeno seco si hay presencia de humedad o residuos."
        ])

    # 3. EVALUACIÓN DE FALLA MECÁNICA EN VÁLVULAS DEL COMPRESOR
    if presion_baja_marcha > 25 and ratio_amp < 0.65 and temp_cabina > 8:
        diagnostico.append("FALLA MECÁNICA EN VÁLVULAS DEL COMPRESOR (Pérdida de eficiencia volumétrica)")
        estado_valvulas = "DAÑADAS (No comprime ni evacúa; baja corriente con presión de succión alta)"
        accion_recomendada.extend([
            "Confirmar si las presiones se igualan en menos de 15 segundos al detener el equipo.",
            "Reemplazar compresor hermético.",
            "Instalar filtro secador antiácido si hubo recalentamiento severo de aceite."
        ])

    # 4. PROBLEMA DE CONDENSACIÓN (Diferenciado por tipo de convección)
    if not vent_condensador_ok or (subenfriamiento_aprox > 18 and ratio_amp > 1.15):
        if cond_tiene_ventilador:
            diagnostico.append("PROBLEMA DE CONDENSACIÓN FORZADA (Falla de ventilador o condensador obstruido)")
            accion_recomendada.extend([
                "Revisar motor forzador del condensador, aspas, capacitor y limpieza del serpentín.",
                "La alta presión de descarga está elevando el amperaje y reduciendo el rendimiento."
            ])
        else:
            diagnostico.append("PROBLEMA DE CONDENSACIÓN ESTÁTICA (Mala disipación por convección natural)")
            accion_recomendada.extend([
                "Verificar separación mínima de la parrilla/pared trasera respecto a la pared y fuentes de calor.",
                "Limpiar polvo acumulado en la parrilla condensadora y verificar ventilación del recinto."
            ])

    # 5. PROBLEMA DE EVAPORACIÓN (Diferenciado por tipo de convección)
    if not vent_evaporador_ok or (presion_baja_marcha < 5 and temp_cabina > 8 and presion_reposo >= p_rep_esperada):
        if evap_tiene_ventilador:
            diagnostico.append("PROBLEMA DE INTERCAMBIO EN EVAPORADOR FORZADO (Forzador detenido o bloqueo de hielo)")
            accion_recomendada.extend([
                "Revisar motor forzador del evaporador, resistencia de deshielo, bimetálico o sensor.",
                "Evitar retorno de líquido (golpe de líquido) hacia el compresor."
            ])
        else:
            diagnostico.append("PROBLEMA DE INTERCAMBIO EN EVAPORADOR ESTÁTICO / PLACA FRÍA")
            accion_recomendada.extend([
                "Verificar exceso de escarcha aislante (>5 mm) sobre las paredes o placa evaporadora.",
                "Revisar estado de burletes de puerta (infiltración de aire húmedo) y termostato."
            ])

    # 6. OPERACIÓN DENTRO DE RANGO NORMAL
    if not diagnostico:
        diagnostico.append("PARÁMETROS DENTRO DE RANGO OPERATIVO NORMAL")
        accion_recomendada.append("Continuar monitoreo de temperatura de corte por termostato.")

    tipo_cond_str = "Forzado (con ventilador)" if cond_tiene_ventilador else "Estático (convección natural)"
    tipo_evap_str = "Forzado (con ventilador)" if evap_tiene_ventilador else "Estático / Placa fría"

    etiqueta_rla = "RLA est." if rla_es_estimado else "RLA nominal"
    extra_lra = f" | LRA ref: {lra_referencia:.2f}A" if lra_referencia is not None else ""

    return {
        "Diagnostico_Principal": " | ".join(diagnostico),
        "Estado_Valvulas_Compresor": estado_valvulas,
        "Configuracion_Intercambiadores": f"Condensador {tipo_cond_str} | Evaporador {tipo_evap_str}",
        "Consumo_Relativo_RLA": f"{ratio_amp*100:.0f}% ({amperaje_medido:.2f}A vs {amperaje_nominal:.2f}A {etiqueta_rla}{extra_lra})",
        "Salto_Termico_Filtro": f"{salto_filtro:.1f} °C",
        "Acciones_Tecnicas": accion_recomendada
    }


def flujo_solo_filtro():
    print("\n" + "=" * 68)
    print("   MÓDULO 1: DIAGNÓSTICO DE FILTRO SECADOR (R404A / R134a)")
    print("=" * 68)

    temp_ent = pedir_flotante("1. Temperatura de entrada al condensador (°C): ")
    temp_sal = pedir_flotante("2. Temperatura de salida del condensador (°C): ")
    temp_filt = pedir_flotante("3. Temperatura del filtro secador (°C): ")
    refri = pedir_opcion(
        "4. Tipo de refrigerante (R404A / R134a): ",
        {"R404A": "R404A", "404": "R404A", "R134A": "R134a", "134": "R134a"}
    )
    vent = pedir_opcion(
        "5. Tipo de ventilación (forzada / no forzada): ",
        {"FORZADA": "forzada", "F": "forzada", "NO FORZADA": "no forzada", "NF": "no forzada", "ESTATICA": "no forzada"}
    )

    diagnostico_filtro(temp_ent, temp_filt, temp_sal, refri, vent)


def flujo_diagnostico_integral():
    print("\n" + "=" * 68)
    print("   MÓDULO 2: DIAGNÓSTICO INTEGRAL (COMPRESOR + SISTEMA + FILTRO)")
    print("=" * 68)

    ref = pedir_opcion(
        "1. Refrigerante (R134a, R404A, R290, R22): ",
        {
            "R134A": "R134a", "134": "R134a",
            "R404A": "R404A", "404": "R404A",
            "R290": "R290", "290": "R290",
            "R22": "R22", "22": "R22"
        }
    )
    presion_baja_marcha = pedir_flotante("2. Presión de baja en marcha (PSI, ej. -5 si es vacío): ")
    presion_reposo = pedir_flotante("3. Presión en reposo / ecualizada (PSI): ", permitir_negativo=False)
    amperaje_medido = pedir_flotante("4. Amperaje medido en marcha (A): ", permitir_negativo=False)
    datos_placa = pedir_rla_o_lra()
    amperaje_nominal = datos_placa["rla"]
    temp_ambiente = pedir_flotante("6. Temperatura ambiente (°C): ")
    temp_salida_cond = pedir_flotante("7. Temperatura salida del condensador (°C): ")
    temp_filtro = pedir_flotante("8. Temperatura del filtro secador (°C): ")
    temp_cabina = pedir_flotante("9. Temperatura interior de cabina / cámara (°C): ")

    cond_tiene_ventilador = pedir_si_no("10. ¿El condensador tiene ventilador? (s/n): ")
    vent_condensador_ok = (
        pedir_si_no("11. ¿El ventilador del condensador funciona correctamente? (s/n): ")
        if cond_tiene_ventilador
        else True
    )

    evap_tiene_ventilador = pedir_si_no("12. ¿El evaporador tiene ventilador? (s/n): ")
    vent_evaporador_ok = (
        pedir_si_no("13. ¿El ventilador del evaporador funciona correctamente? (s/n): ")
        if evap_tiene_ventilador
        else True
    )

    resultado = diagnosticar_sistema(
        refrigerante=ref,
        presion_baja_marcha=presion_baja_marcha,
        presion_reposo=presion_reposo,
        amperaje_medido=amperaje_medido,
        amperaje_nominal=amperaje_nominal,
        temp_ambiente=temp_ambiente,
        temp_salida_cond=temp_salida_cond,
        temp_filtro=temp_filtro,
        temp_cabina=temp_cabina,
        cond_tiene_ventilador=cond_tiene_ventilador,
        vent_condensador_ok=vent_condensador_ok,
        evap_tiene_ventilador=evap_tiene_ventilador,
        vent_evaporador_ok=vent_evaporador_ok,
        lra_referencia=datos_placa["lra"],
        rla_es_estimado=datos_placa["rla_calculado"]
    )

    print("\n" + "=" * 68)
    print("   RESULTADO DEL DIAGNÓSTICO INTEGRAL")
    print("=" * 68)
    print(f"Diagnóstico principal : {resultado['Diagnostico_Principal']}")
    print(f"Válvulas compresor    : {resultado['Estado_Valvulas_Compresor']}")
    print(f"Intercambiadores      : {resultado['Configuracion_Intercambiadores']}")
    print(f"Consumo relativo (RLA): {resultado['Consumo_Relativo_RLA']}")
    print(f"Salto térmico filtro  : {resultado['Salto_Termico_Filtro']}")
    print("-" * 68)
    print("Acciones técnicas recomendadas:")
    for i, accion in enumerate(resultado["Acciones_Tecnicas"], start=1):
        print(f"  {i}. {accion}")
    print("=" * 68 + "\n")


def menu_principal():
    while True:
        print("=" * 68)
        print("   SUITE TÉCNICA DE DIAGNÓSTICO EN REFRIGERACIÓN")
        print("=" * 68)
        print("  [1] Diagnóstico rápido de filtro secador (R404A / R134a)")
        print("  [2] Diagnóstico integral (Compresor + Sistema + Filtro)")
        print("  [0] Salir")
        print("-" * 68)

        opcion = input("Selecciona una opción: ").strip()
        if opcion == "1":
            flujo_solo_filtro()
        elif opcion == "2":
            flujo_diagnostico_integral()
        elif opcion == "0":
            print("\nSaliendo de la suite de diagnóstico...\n")
            break
        else:
            print("\n[Aviso] Opción no válida. Elige 1, 2 o 0.\n")


if __name__ == "__main__":
    try:
        menu_principal()
    except KeyboardInterrupt:
        print("\n\nEjecución interrumpida por el usuario.\n")
