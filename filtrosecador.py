# Diagnóstico de filtro secador en refrigeración (R404A y R134a)
# Incluye opción de ventilación forzada o no forzada
# Genera reporte impreso en pantalla
# Autor: Copilot para Edgardo

def diagnostico_filtro(temp_entrada, temp_filtro, temp_salida, refrigerante="R404A", ventilacion="forzada"):
    """
    Calcula delta T y genera diagnóstico del filtro secador considerando refrigerante y tipo de ventilación.
    """
    delta_T = temp_filtro - temp_salida
    
    # Rangos típicos según refrigerante y ventilación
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
    
    if refrigerante not in rangos:
        return {"Error": "Refrigerante no soportado. Use R404A o R134a."}
    if ventilacion not in rangos[refrigerante]:
        return {"Error": "Tipo de ventilación no válido. Use 'forzada' o 'no forzada'."}
    
    rango = rangos[refrigerante][ventilacion]
    
    # Diagnóstico según delta T
    if delta_T < 0:
        diagnostico = "Expansión prematura o humedad atrapada (filtro más frío que salida del condensador)."
    elif delta_T <= 3:
        diagnostico = "Normal: ΔT ≤ 3 °C."
    elif 3 < delta_T <= 5:
        diagnostico = "Alerta: ΔT ligeramente elevado, revisar posible restricción."
    elif delta_T > 5:
        diagnostico = "Problema: ΔT > 5 °C, probable obstrucción o restricción interna."
    else:
        diagnostico = "Dato fuera de rango."
    
    # Reporte impreso en pantalla
    print("\n=== REPORTE DE DIAGNÓSTICO ===")
    print(f"Refrigerante: {refrigerante}")
    print(f"Ventilación: {ventilacion}")
    print(f"Temperatura entrada condensador: {temp_entrada:.1f} °C")
    print(f"Temperatura salida condensador: {temp_salida:.1f} °C")
    print(f"Temperatura filtro secador: {temp_filtro:.1f} °C")
    print(f"Delta T (Filtro - Salida): {delta_T:.1f} °C")
    print("\n--- Rangos esperados ---")
    print(f"Condensación: {rango['condensacion'][0]}–{rango['condensacion'][1]} °C")
    print(f"Filtro secador: {rango['filtro'][0]}–{rango['filtro'][1]} °C")
    print(f"Entrada capilar: {rango['capilar'][0]}–{rango['capilar'][1]} °C")
    print("\n--- Diagnóstico ---")
    print(diagnostico)
    print("==============================\n")

# Ejemplo de uso
if __name__ == "__main__":
    print("=== Diagnóstico de Filtro Secador (R404A / R134a) ===")
    temp_ent = float(input("Ingrese temperatura de entrada al condensador (°C): "))
    temp_sal = float(input("Ingrese temperatura de salida del condensador (°C): "))
    temp_filt = float(input("Ingrese temperatura del filtro secador (°C): "))
    refri = input("Ingrese tipo de refrigerante (R404A o R134a): ")
    vent = input("Ingrese tipo de ventilación (forzada / no forzada): ")
    
    diagnostico_filtro(temp_ent, temp_filt, temp_sal, refri, vent)
