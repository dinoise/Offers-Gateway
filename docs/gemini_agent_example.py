"""
Ejemplo de implementación de agente con Gemini para consultar ofertas MaxiKash.

Este ejemplo muestra cómo:
1. Cargar la definición de función desde gemini_function_declaration.json
2. Configurar Gemini con la función
3. Procesar peticiones de usuario
4. Hacer llamadas a la API
5. Presentar resultados
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import requests
import google.generativeai as genai

# Configurar Gemini API Key
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

# URL base de tu API
API_BASE_URL = os.environ.get("MAXIKASH_API_URL", "https://your-api-domain.com/api/v1")

# RBAC Filters (obtenido del sistema de autenticación del usuario)
RBAC_FILTERS_HEADER = os.environ.get("X_RBAC_FILTERS")  # Base64 encoded


class OfertasAgent:
    """Agente que usa Gemini para interpretar consultas de ofertas."""

    def __init__(self):
        """Inicializar agente con Gemini."""
        # Cargar definición de función
        with open("gemini_function_declaration.json", "r", encoding="utf-8") as f:
            self.function_declaration = json.load(f)

        # Crear modelo Gemini con function calling
        self.model = genai.GenerativeModel(
            model_name="gemini-2.0-flash-exp",  # O gemini-1.5-pro
            tools=[genai.Tool(function_declarations=[self.function_declaration])]
        )

        # Iniciar conversación
        self.chat = self.model.start_chat(
            history=[],
            enable_automatic_function_calling=False  # Manejamos llamadas manualmente
        )

    def buscar_ofertas(self, **params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Ejecutar búsqueda de ofertas en la API.

        Args:
            **params: Parámetros de búsqueda (etapa, cliente_nombre, etc.)

        Returns:
            Respuesta JSON de la API
        """
        # Construir URL con query params
        query_params = {k: v for k, v in params.items() if v is not None}

        # Headers requeridos
        headers = {
            "X-RBAC-Filters": RBAC_FILTERS_HEADER,
            "Content-Type": "application/json"
        }

        # Hacer request
        response = requests.get(
            f"{API_BASE_URL}/ofertas",
            params=query_params,
            headers=headers,
            timeout=30
        )

        # Parsear respuesta
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 403:
            return {
                "status": "error",
                "message": "No tienes permisos para usar estos filtros",
                "code": 403
            }
        elif response.status_code == 404:
            return {
                "status": "error",
                "message": "No se encontró la entidad buscada",
                "code": 404
            }
        else:
            return {
                "status": "error",
                "message": f"Error en la API: {response.status_code}",
                "code": response.status_code
            }

    def procesar_lenguaje_natural(self, user_query: str) -> str:
        """
        Procesar consulta en lenguaje natural y ejecutar búsqueda.

        Args:
            user_query: Consulta del usuario en lenguaje natural

        Returns:
            Respuesta en texto para el usuario
        """
        # Enviar mensaje a Gemini
        response = self.chat.send_message(user_query)

        # Verificar si Gemini quiere llamar la función
        function_call = None
        for part in response.parts:
            if hasattr(part, 'function_call'):
                function_call = part.function_call
                break

        if not function_call:
            # Gemini respondió directamente sin llamar función
            return response.text

        # Gemini quiere llamar la función buscar_ofertas
        if function_call.name == "buscar_ofertas":
            # Extraer parámetros
            params = dict(function_call.args)

            # Logging para debug
            print(f"🔍 Gemini interpretó los parámetros: {json.dumps(params, indent=2, ensure_ascii=False)}")

            # Ejecutar búsqueda
            api_response = self.buscar_ofertas(**params)

            # Enviar resultado de vuelta a Gemini para que lo interprete
            function_response = genai.protos.FunctionResponse(
                name="buscar_ofertas",
                response={"result": api_response}
            )

            # Gemini procesa la respuesta y genera texto para el usuario
            final_response = self.chat.send_message(
                genai.protos.Content(parts=[
                    genai.protos.Part(function_response=function_response)
                ])
            )

            return final_response.text

        # Función no reconocida
        return "No pude procesar tu consulta. ¿Puedes reformularla?"

    def formatear_oferta(self, oferta: Dict[str, Any]) -> str:
        """Formatear una oferta para mostrar al usuario."""
        return (
            f"• {oferta.get('numero_oferta', 'N/A')} - "
            f"{oferta.get('cliente', 'N/A')} - "
            f"${oferta.get('monto_financiar', 0):,.2f} MXN - "
            f"{oferta.get('etapa', 'N/A')}"
        )


def main():
    """Ejemplo de uso del agente."""
    print("🤖 Agente MaxiKash Ofertas con Gemini")
    print("=" * 50)

    # Crear agente
    agent = OfertasAgent()

    # Ejemplos de consultas
    ejemplos = [
        "Muéstrame las ofertas en seguimiento",
        "Busca las ofertas de Juan Pérez",
        "Dame las ofertas de la sucursal de Morelia",
        "Quiero ver ofertas mayores a 50 mil pesos del último trimestre",
        "Muéstrame ofertas autorizadas de Vento Morelia con montos mayores a 30 mil",
    ]

    print("\n📋 Ejecutando consultas de ejemplo:\n")

    for i, consulta in enumerate(ejemplos, 1):
        print(f"\n{i}. Usuario: {consulta}")
        print("-" * 50)

        try:
            respuesta = agent.procesar_lenguaje_natural(consulta)
            print(f"Agente: {respuesta}")
        except Exception as e:
            print(f"❌ Error: {e}")

        print()

    # Modo interactivo
    print("\n" + "=" * 50)
    print("💬 Modo interactivo (escribe 'salir' para terminar)")
    print("=" * 50 + "\n")

    while True:
        try:
            user_input = input("Usuario: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["salir", "exit", "quit"]:
                print("👋 ¡Hasta luego!")
                break

            respuesta = agent.procesar_lenguaje_natural(user_input)
            print(f"\nAgente: {respuesta}\n")

        except KeyboardInterrupt:
            print("\n\n👋 ¡Hasta luego!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


# Funciones auxiliares para procesamiento de fechas
def calcular_fecha_relativa(termino: str) -> tuple[str, str]:
    """
    Calcular rangos de fechas para términos relativos.

    Args:
        termino: "hoy", "esta semana", "este mes", "último trimestre", etc.

    Returns:
        Tupla (fecha_desde, fecha_hasta) en formato YYYY-MM-DD
    """
    hoy = datetime.now().date()

    if termino == "hoy":
        return (hoy.isoformat(), hoy.isoformat())

    elif termino == "esta semana":
        # Lunes de esta semana
        inicio_semana = hoy - timedelta(days=hoy.weekday())
        # Domingo de esta semana
        fin_semana = inicio_semana + timedelta(days=6)
        return (inicio_semana.isoformat(), fin_semana.isoformat())

    elif termino == "este mes":
        # Primer día del mes
        inicio_mes = hoy.replace(day=1)
        # Último día del mes
        if hoy.month == 12:
            fin_mes = hoy.replace(year=hoy.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            fin_mes = hoy.replace(month=hoy.month + 1, day=1) - timedelta(days=1)
        return (inicio_mes.isoformat(), fin_mes.isoformat())

    elif termino == "último trimestre":
        # Calcular trimestre anterior
        mes_actual = hoy.month
        trimestre_actual = (mes_actual - 1) // 3

        if trimestre_actual == 0:
            # Q4 del año anterior
            año_trimestre = hoy.year - 1
            mes_inicio = 10
        else:
            año_trimestre = hoy.year
            mes_inicio = (trimestre_actual - 1) * 3 + 1

        inicio_trimestre = datetime(año_trimestre, mes_inicio, 1).date()

        # Fin del trimestre anterior
        mes_fin = mes_inicio + 2
        if mes_fin == 12:
            fin_trimestre = datetime(año_trimestre, 12, 31).date()
        else:
            fin_trimestre = datetime(año_trimestre, mes_fin + 1, 1).date() - timedelta(days=1)

        return (inicio_trimestre.isoformat(), fin_trimestre.isoformat())

    elif termino == "este año":
        inicio_año = hoy.replace(month=1, day=1)
        fin_año = hoy.replace(month=12, day=31)
        return (inicio_año.isoformat(), fin_año.isoformat())

    else:
        # Por defecto, retornar fecha actual
        return (hoy.isoformat(), hoy.isoformat())


if __name__ == "__main__":
    # Verificar variables de entorno
    if not os.environ.get("GEMINI_API_KEY"):
        print("❌ Error: GEMINI_API_KEY no está configurada")
        print("Configura: export GEMINI_API_KEY='tu-api-key'")
        exit(1)

    if not os.environ.get("X_RBAC_FILTERS"):
        print("⚠️ Advertencia: X_RBAC_FILTERS no está configurada")
        print("La API puede rechazar las peticiones sin este header")

    main()
