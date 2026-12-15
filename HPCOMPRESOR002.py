from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Literal, Optional

WATTS_POR_HP = 745.6998715822702
RAIZ_3 = math.sqrt(3.0)

RegimenTrabajo = Literal["LBP", "MBP", "HBP", "LBP/MBP"]
TipoMotor = Literal["AUTO", "RSIR", "CSIR", "PSC", "CSR", "TRIFASICO"]


@dataclass(frozen=True)
class TamanoHP:
    etiqueta: str
    hp: float


CATALOGO_HP: tuple[TamanoHP, ...] = (
    TamanoHP("1/12", 1.0 / 12.0),
    TamanoHP("1/10", 1.0 / 10.0),
    TamanoHP("1/8", 1.0 / 8.0),
    TamanoHP("1/6", 1.0 / 6.0),
    TamanoHP("1/5", 1.0 / 5.0),
    TamanoHP("1/4", 1.0 / 4.0),
    TamanoHP("1/3", 1.0 / 3.0),
    TamanoHP("3/8", 3.0 / 8.0),
    TamanoHP("1/2", 1.0 / 2.0),
    TamanoHP("3/4", 3.0 / 4.0),
    TamanoHP("1", 1.0),
    TamanoHP("1-1/4", 1.25),
    TamanoHP("1-1/2", 1.5),
    TamanoHP("2", 2.0),
    TamanoHP("2-1/2", 2.5),
    TamanoHP("3", 3.0),
    TamanoHP("4", 4.0),
    TamanoHP("5", 5.0),
    TamanoHP("6", 6.0),
    TamanoHP("7-1/2", 7.5),
    TamanoHP("10", 10.0),
    TamanoHP("12", 12.0),
    TamanoHP("15", 15.0),
    TamanoHP("20", 20.0),
    TamanoHP("25", 25.0),
    TamanoHP("30", 30.0),
    TamanoHP("40", 40.0),
    TamanoHP("50", 50.0),
    TamanoHP("60", 60.0),
)

FACTOR_CARGA_REGIMEN: dict[RegimenTrabajo, float] = {
    "LBP": 0.70,
    "LBP/MBP": 0.72,
    "MBP": 0.75,
    "HBP": 0.78,
}

PERFIL_REFRIGERANTE: dict[str, tuple[RegimenTrabajo, str, str]] = {
    "R134A": ("MBP", "Aceite POE", "Presión media (doméstica / comercial)"),
    "R600A": ("LBP", "Aceite Mineral / AB", "Presión baja - Inflamable A3"),
    "R290": ("LBP/MBP", "Aceite POE / Mineral según fabricante", "Presión media-alta - Inflamable A3"),
    "R404A": ("LBP/MBP", "Aceite POE", "Presión alta (congelación / media temp.)"),
    "R507": ("LBP/MBP", "Aceite POE", "Presión alta (congelación / media temp.)"),
    "R22": ("MBP", "Aceite Mineral / AB", "Presión media-alta"),
    "R407C": ("HBP", "Aceite POE", "Presión media-alta (deslizamiento térmico)"),
    "R410A": ("HBP", "Aceite POE", "Presión muy alta"),
}


def normalizar_refrigerante(ref: str) -> str:
    return ref.strip().upper().replace("-", "").replace(" ", "")


def _resolver_motor(
    fases: Literal[1, 3],
    tipo_motor: TipoMotor,
    ratio_lra_rla: float,
    hp_aparente_aprox: float,
) -> tuple[str, float, float]:
    if fases == 3 or tipo_motor == "TRIFASICO":
        cos_phi = 0.80 if hp_aparente_aprox < 4.0 else (0.84 if hp_aparente_aprox < 15.0 else 0.87)
        eta = 0.80 if hp_aparente_aprox < 3.0 else (0.86 if hp_aparente_aprox < 15.0 else 0.90)
        return ("Trifásico de inducción (hermético/semihermético)", cos_phi, eta)

    if tipo_motor == "AUTO":
        if ratio_lra_rla < 5.3:
            tipo_inferido = "PSC"
        elif ratio_lra_rla <= 7.2:
            tipo_inferido = "CSR"
        else:
            tipo_inferido = "CSIR"
    else:
        tipo_inferido = tipo_motor

    if tipo_inferido == "PSC":
        return ("Monofásico PSC (capacitor permanente)", 0.88, 0.72)
    if tipo_inferido == "CSR":
        return ("Monofásico CSR/CSCR (capacitor arranque + marcha)", 0.82, 0.72)
    if tipo_inferido == "CSIR":
        return ("Monofásico CSIR (capacitor arranque, marcha inductiva)", 0.74, 0.68)
    return ("Monofásico RSIR (fase partida / PTC)", 0.70, 0.65)


def analizar_compresor_refrigeracion(
    voltaje_min_v: float,
    voltaje_max_v: float,
    fases: Literal[1, 3],
    frecuencia_hz: float,
    rla_placa_a: float,
    lra_placa_a: float,
    refrigerante: str,
    regimen: Optional[RegimenTrabajo] = None,
    tipo_motor: TipoMotor = "AUTO",
    voltaje_referencia_v: Optional[float] = None,
    frecuencia_red_hz: float = 60.0,
    doble_frecuencia_placa: bool = False,
    rla_medido_campo_a: Optional[float] = None,
) -> None:
    if voltaje_min_v <= 0 or voltaje_max_v <= 0 or rla_placa_a <= 0 or lra_placa_a <= 0 or frecuencia_hz <= 0:
        raise ValueError("Voltajes, frecuencia, RLA y LRA deben ser mayores que cero.")
    if voltaje_max_v < voltaje_min_v:
        raise ValueError("El voltaje máximo no puede ser menor que el voltaje mínimo.")
    if fases not in (1, 3):
        raise ValueError("Fases debe ser 1 o 3.")
    if lra_placa_a <= rla_placa_a:
        raise ValueError("LRA debe ser mayor que RLA.")

    v_ref = (
        voltaje_referencia_v
        if voltaje_referencia_v is not None
        else 0.5 * (voltaje_min_v + voltaje_max_v)
    )
    if not (voltaje_min_v <= v_ref <= voltaje_max_v):
        raise ValueError("El voltaje de referencia debe estar dentro del rango de placa.")

    ref_norm = normalizar_refrigerante(refrigerante)
    regimen_defecto, aceite_ref, presion_ref = PERFIL_REFRIGERANTE.get(
        ref_norm, ("LBP/MBP", "Verificar ficha técnica", "Verificar rango de presión")
    )
    regimen_usado: RegimenTrabajo = regimen if regimen is not None else regimen_defecto

    factor_fase = 1.0 if fases == 1 else RAIZ_3
    ratio_lra_rla = lra_placa_a / rla_placa_a
    mcc_estimado_a = rla_placa_a * 1.56

    if rla_medido_campo_a is not None and rla_medido_campo_a > 0:
        i_nominal_op_a = rla_medido_campo_a
        fuente_i_op = f"Medida en campo ({rla_medido_campo_a:.2f} A)"
    else:
        k_reg = FACTOR_CARGA_REGIMEN[regimen_usado]
        i_nominal_op_a = rla_placa_a * k_reg
        fuente_i_op = f"Estimada régimen {regimen_usado} ({k_reg*100:.0f}% de RLA placa)"

    s_ref_va = v_ref * i_nominal_op_a * factor_fase
    hp_ap_aprox = s_ref_va / WATTS_POR_HP
    desc_motor, cos_phi, eta_motor = _resolver_motor(fases, tipo_motor, ratio_lra_rla, hp_ap_aprox)

    ratio_freq = frecuencia_red_hz / frecuencia_hz
    if not doble_frecuencia_placa and abs(ratio_freq - 1.0) > 1e-6:
        eta_ajustada = max(0.45, eta_motor * (0.96 ** (abs(1.0 - ratio_freq) * 10.0)))
    else:
        eta_ajustada = eta_motor

    def evaluar_punto(v: float) -> tuple[float, float, float]:
        p_elec_nom_w = v * i_nominal_op_a * factor_fase * cos_phi
        hp_cat_est = (p_elec_nom_w * eta_ajustada) / WATTS_POR_HP
        p_elec_max_w = v * rla_placa_a * factor_fase * cos_phi
        return p_elec_nom_w, hp_cat_est, p_elec_max_w

    p_nom_min, hp_cat_min, _ = evaluar_punto(voltaje_min_v)
    p_nom_ref, hp_cat_ref, p_max_ref = evaluar_punto(v_ref)
    p_nom_max, hp_cat_max, _ = evaluar_punto(voltaje_max_v)

    hp_catalogo_sel = min(CATALOGO_HP, key=lambda item: abs(item.hp - hp_cat_ref))
    hp_catalogo_sup = next(
        (item for item in CATALOGO_HP if item.hp >= hp_cat_max - 1e-9),
        CATALOGO_HP[-1],
    )

    rpm_2p = (120.0 * frecuencia_red_hz) / 2.0
    rpm_4p = (120.0 * frecuencia_red_hz) / 4.0

    print("\n" + "=" * 72)
    print("   SELECCIÓN TÉCNICA DE COMPRESOR DE REFRIGERACIÓN (PLACA + RÉGIMEN)")
    print("=" * 72)
    print(f" Placa eléctrica     : {voltaje_min_v:.0f}-{voltaje_max_v:.0f} V | {fases} Ph | {frecuencia_hz:.0f} Hz (Red: {frecuencia_red_hz:.0f} Hz)")
    print(f" Refrigerante        : {refrigerante.upper()} | Régimen: {regimen_usado}")
    print(f" RLA placa / MCC est.: {rla_placa_a:.2f} A / {mcc_estimado_a:.2f} A (LRA: {lra_placa_a:.2f} A, Ratio: {ratio_lra_rla:.2f}x)")
    print(f" Corriente nominal op: {i_nominal_op_a:.2f} A [{fuente_i_op}]")
    print(f" Arquitectura motor  : {desc_motor}")
    print(f" cos(phi) / Eficiencia: {cos_phi:.2f} / {eta_ajustada:.2f} | Vel. síncrona: {rpm_2p:.0f}/{rpm_4p:.0f} RPM")
    print("-" * 72)
    print(f" A {voltaje_min_v:6.1f} V (mín.) : P_nom = {p_nom_min:6.1f} W  -->  HP catálogo est.: {hp_cat_min:.3f} HP")
    print(f" A {v_ref:6.1f} V (ref.) : P_nom = {p_nom_ref:6.1f} W  -->  HP catálogo est.: {hp_cat_ref:.3f} HP (P_max RLA: {p_max_ref:.1f} W)")
    print(f" A {voltaje_max_v:6.1f} V (máx.) : P_nom = {p_nom_max:6.1f} W  -->  HP catálogo est.: {hp_cat_max:.3f} HP")
    print("-" * 72)
    print(f" POTENCIA COMERCIAL ESTIMADA (Catálogo) : {hp_catalogo_sel.etiqueta} HP ({hp_catalogo_sel.hp:.4f} HP)")
    print(f" Cota superior en rango ({voltaje_max_v:.0f} V)        : {hp_catalogo_sup.etiqueta} HP ({hp_catalogo_sup.hp:.4f} HP)")
    print("-" * 72)
    print(" DATOS PARA REEMPLAZO Y PROTECCIÓN:")
    print(f"  * Lubricante / Presión : {aceite_ref} | {presion_ref}")
    print(f"  * Protección térmica   : Dimensionar para RLA = {rla_placa_a:.2f} A (MCC ≈ {mcc_estimado_a:.2f} A)")
    print("=" * 72)


def _leer_float(mensaje: str, defecto: Optional[float] = None) -> float:
    while True:
        raw = input(mensaje).strip().replace(",", ".")
        if not raw and defecto is not None:
            return defecto
        try:
            return float(raw)
        except ValueError:
            print("  [!] Ingrese un número válido.")


def _leer_float_opcional(mensaje: str) -> Optional[float]:
    while True:
        raw = input(mensaje).strip().replace(",", ".")
        if not raw:
            return None
        try:
            return float(raw)
        except ValueError:
            print("  [!] Ingrese un número válido o deje vacío.")


def ejecutar_interactivo() -> None:
    while True:
        print("\n=== INGRESO DE DATOS DEL COMPRESOR ===")
        v_min = _leer_float(" Voltaje mínimo de placa (V) [ej. 208]: ")
        v_max_opt = _leer_float_opcional(" Voltaje máximo de placa (V) [Enter si es único]: ")
        v_max = v_max_opt if v_max_opt is not None else v_min

        v_ref_sugerido = 220.0 if (v_min <= 220.0 <= v_max) else 0.5 * (v_min + v_max)
        v_ref = _leer_float(f" Voltaje de referencia de red (V) [{v_ref_sugerido:.0f}]: ", v_ref_sugerido)

        while True:
            fases_raw = input(" Fases (1 = Monofásico, 3 = Trifásico) [1]: ").strip() or "1"
            if fases_raw in ("1", "3"):
                fases: Literal[1, 3] = 1 if fases_raw == "1" else 3
                break
            print("  [!] Elija 1 o 3.")

        hz_placa = _leer_float(" Frecuencia de placa (Hz) [60]: ", 60.0)
        doble_hz = input(" ¿Placa indica doble frecuencia (ej. 50/60 Hz)? (s/N): ").strip().lower() in ("s", "si", "sí", "y")
        hz_red = _leer_float(" Frecuencia de red local (Hz) [60]: ", 60.0)

        rla = _leer_float(" RLA de placa (A): ")
        lra = _leer_float(" LRA de placa (A): ")
        rla_campo = _leer_float_opcional(" RLA medido en campo con pinza (A) [Enter si no aplica]: ")

        refrigerante = input(" Refrigerante (ej. R-404A, R-134a, R-22, R-410A, R-600a): ").strip() or "R-404A"

        print(" Régimen de trabajo:")
        print("   [Enter] Automático según refrigerante")
        print("   [1] LBP (Baja temp. / Congelación)")
        print("   [2] MBP (Media temp. / Conservación)")
        print("   [3] HBP (Alta temp. / Climatización)")
        print("   [4] LBP/MBP")
        reg_map: dict[str, RegimenTrabajo] = {"1": "LBP", "2": "MBP", "3": "HBP", "4": "LBP/MBP"}
        regimen: Optional[RegimenTrabajo] = None
        while True:
            op_reg = input(" Seleccione régimen: ").strip()
            if not op_reg:
                break
            if op_reg in reg_map:
                regimen = reg_map[op_reg]
                break
            print("  [!] Opción inválida.")

        print(" Tipo de motor:")
        print("   [1] AUTO (inferir por LRA/RLA y fases)")
        print("   [2] PSC | [3] CSR | [4] CSIR | [5] RSIR | [6] TRIFASICO")
        motor_map: dict[str, TipoMotor] = {
            "1": "AUTO",
            "2": "PSC",
            "3": "CSR",
            "4": "CSIR",
            "5": "RSIR",
            "6": "TRIFASICO",
        }
        tipo_motor: TipoMotor = "AUTO"
        while True:
            op_mot = input(" Seleccione motor [1]: ").strip() or "1"
            if op_mot in motor_map:
                tipo_motor = motor_map[op_mot]
                break
            print("  [!] Opción inválida.")

        try:
            analizar_compresor_refrigeracion(
                voltaje_min_v=v_min,
                voltaje_max_v=v_max,
                fases=fases,
                frecuencia_hz=hz_placa,
                rla_placa_a=rla,
                lra_placa_a=lra,
                refrigerante=refrigerante,
                regimen=regimen,
                tipo_motor=tipo_motor,
                voltaje_referencia_v=v_ref,
                frecuencia_red_hz=hz_red,
                doble_frecuencia_placa=doble_hz,
                rla_medido_campo_a=rla_campo,
            )
        except ValueError as exc:
            print(f"\n[ERROR DE DATOS] {exc}")

        otra = input("\n¿Evaluar otro compresor? (s/N): ").strip().lower()
        if otra not in ("s", "si", "sí", "y"):
            break


if __name__ == "__main__":
    ejecutar_interactivo()
