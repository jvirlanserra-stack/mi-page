import json
from pathlib import Path


class CerebroAdivinador:
    """
    Cerebro para adivinar enteros sin un límite conocido.

    No conoce el número pensado. Usa únicamente las pistas recibidas:
    '<' = el número pensado es menor que el intento.
    '>' = el número pensado es mayor que el intento.
    '=' = ha acertado.
    """

    def __init__(self, archivo_memoria=None):
        self.archivo_memoria = Path(
            archivo_memoria or Path(__file__).with_name("aprendizaje.json")
        )
        self.memoria = self._cargar_memoria()
        self.reiniciar_partida()

    def _cargar_memoria(self):
        if self.archivo_memoria.exists():
            try:
                datos = json.loads(self.archivo_memoria.read_text(encoding="utf-8"))
                if isinstance(datos, dict):
                    datos.setdefault("partidas", 0)
                    datos.setdefault("aciertos", 0)
                    datos.setdefault("intentos_totales", 0)
                    datos.setdefault("historial", [])
                    datos.setdefault("respuestas", {"<": 0, "=": 0, ">": 0})
                    return datos
            except (OSError, json.JSONDecodeError):
                pass

        return {
            "partidas": 0,
            "aciertos": 0,
            "intentos_totales": 0,
            "respuestas": {"<": 0, "=": 0, ">": 0},
            "historial": []
        }

    def _guardar_memoria(self):
        self.archivo_memoria.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.archivo_memoria.with_suffix(".tmp")
        temporal.write_text(
            json.dumps(self.memoria, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        temporal.replace(self.archivo_memoria)

    def reiniciar_partida(self):
        self.intentos = 0
        self.limite_inferior = None  # El número pensado es mayor que este valor.
        self.limite_superior = None  # El número pensado es menor que este valor.
        self.direccion = None
        self.paso = 1
        self.terminada = False
        self.ultimo_intento = None

    def pensar(self):
        if self.terminada:
            raise RuntimeError("La partida ya ha terminado.")

        # Si ya conoce un intervalo, prueba el punto medio.
        if self.limite_inferior is not None and self.limite_superior is not None:
            if self.limite_superior - self.limite_inferior <= 1:
                raise RuntimeError(
                    "Las pistas recibidas son contradictorias o el intervalo está vacío."
                )
            intento = (self.limite_inferior + self.limite_superior) // 2

        # Si todavía no tiene un intervalo, explora en la dirección indicada.
        elif self.direccion == ">":
            intento = self.limite_inferior + self.paso
            self.paso *= 2

        elif self.direccion == "<":
            intento = self.limite_superior - self.paso
            self.paso *= 2

        else:
            intento = 0

        self.ultimo_intento = intento
        self.intentos += 1
        return intento

    def recibir_respuesta(self, respuesta):
        if self.ultimo_intento is None or self.terminada:
            raise RuntimeError("Primero debe realizar un intento.")

        respuesta = respuesta.strip()
        if respuesta not in ("<", "=", ">"):
            raise ValueError("La respuesta debe ser <, = o >.")

        self.memoria["respuestas"][respuesta] += 1

        if respuesta == "=":
            self.terminada = True
            self.memoria["partidas"] += 1
            self.memoria["aciertos"] += 1
            self.memoria["intentos_totales"] += self.intentos
            self.memoria["historial"].append({
                "intentos": self.intentos,
                "numero_adivinado": str(self.ultimo_intento)
            })
            self.memoria["historial"] = self.memoria["historial"][-1000:]
            self._guardar_memoria()
            return "acierto"

        if respuesta == ">":
            # El número pensado es mayor que el intento actual.
            if self.limite_inferior is not None and self.ultimo_intento <= self.limite_inferior:
                raise ValueError("Esa pista contradice una respuesta anterior.")
            self.limite_inferior = self.ultimo_intento
            self.direccion = ">"
        else:
            # El número pensado es menor que el intento actual.
            if self.limite_superior is not None and self.ultimo_intento >= self.limite_superior:
                raise ValueError("Esa pista contradice una respuesta anterior.")
            self.limite_superior = self.ultimo_intento
            self.direccion = "<"

        if (self.limite_inferior is not None and
                self.limite_superior is not None and
                self.limite_inferior >= self.limite_superior):
            raise ValueError("Las pistas recibidas son contradictorias.")

        self._guardar_memoria()
        return "continua"

    def estadisticas(self):
        partidas = self.memoria["partidas"]
        media = (
            self.memoria["intentos_totales"] / partidas
            if partidas else 0
        )
        return {
            "partidas": partidas,
            "media_intentos": media,
            "respuestas": dict(self.memoria["respuestas"])
        }
