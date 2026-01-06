# Documentación para Agente IA - MaxiKash Ofertas API

Esta carpeta contiene documentación optimizada para que un agente basado en **Google Gemini** pueda interpretar peticiones de usuarios en lenguaje natural y convertirlas en llamadas API estructuradas.

## 📁 Archivos

### 1. `GEMINI_API_GUIDE.md`
**Propósito**: Guía completa y detallada para el agente IA.

**Contenido**:
- Definición completa de la función `buscar_ofertas` en formato JSON Schema
- 10+ casos de uso con ejemplos reales
- Mapeo de vocabulario natural a parámetros API
- Consideraciones de seguridad RBAC
- Manejo de errores
- Mejores prácticas para el agente

**Cuándo usar**:
- Como referencia completa para entender cómo debe funcionar el agente
- Para fine-tuning o prompt engineering avanzado
- Para documentación del equipo

### 2. `gemini_function_declaration.json`
**Propósito**: Definición de función lista para usar en código Gemini.

**Contenido**:
- Esquema JSON compatible con Gemini Function Calling API
- Descripciones optimizadas para que Gemini entienda cuándo usar cada parámetro
- Incluye restricciones, tipos, y ejemplos inline

**Cuándo usar**:
- Cargar directamente en tu código Python/Node.js
- Pasar como `function_declarations` al modelo Gemini
- Implementación rápida sin necesidad de escribir el esquema manualmente

### 3. `gemini_agent_example.py`
**Propósito**: Ejemplo funcional de implementación en Python.

**Contenido**:
- Clase `OfertasAgent` completa
- Integración con Gemini API
- Manejo de function calling
- Procesamiento de respuestas
- Modo interactivo para testing
- Funciones auxiliares para fechas

**Cuándo usar**:
- Como punto de partida para tu implementación
- Para entender el flujo completo
- Para testing rápido del agente

---

## 🚀 Inicio Rápido

### Requisitos Previos

```bash
pip install google-generativeai requests python-dotenv
```

### Configuración

1. **Obtener API Key de Gemini**:
   - Ve a [Google AI Studio](https://aistudio.google.com/app/apikey)
   - Crea una API key
   - Guárdala de forma segura

2. **Configurar Variables de Entorno**:

```bash
export GEMINI_API_KEY="tu-gemini-api-key"
export MAXIKASH_API_URL="https://your-api-domain.com/api/v1"
export X_RBAC_FILTERS="base64-encoded-rbac-filters"
```

O crea un archivo `.env`:
```ini
GEMINI_API_KEY=tu-gemini-api-key
MAXIKASH_API_URL=https://your-api-domain.com/api/v1
X_RBAC_FILTERS=base64-encoded-rbac-filters
```

3. **Ejecutar el Ejemplo**:

```bash
python gemini_agent_example.py
```

---

## 💻 Uso en Código

### Opción 1: Usar el Ejemplo Completo

```python
from gemini_agent_example import OfertasAgent

# Crear agente
agent = OfertasAgent()

# Procesar consulta
respuesta = agent.procesar_lenguaje_natural(
    "Muéstrame las ofertas de Juan Pérez del último mes"
)

print(respuesta)
```

### Opción 2: Integración Personalizada

```python
import json
import google.generativeai as genai

# Cargar definición de función
with open("gemini_function_declaration.json", "r") as f:
    function_def = json.load(f)

# Configurar modelo
model = genai.GenerativeModel(
    model_name="gemini-2.0-flash-exp",
    tools=[genai.Tool(function_declarations=[function_def])]
)

# Iniciar chat
chat = model.start_chat()

# Enviar consulta
response = chat.send_message("Busca ofertas mayores a 50 mil pesos")

# Procesar function call
if response.parts[0].function_call:
    params = dict(response.parts[0].function_call.args)
    # Hacer llamada a tu API con params
    # ...
```

---

## 📋 Casos de Uso Soportados

El agente puede interpretar consultas como:

### Búsquedas Simples
- ✅ "Muéstrame las ofertas en seguimiento"
- ✅ "Dame las ofertas canceladas"
- ✅ "Consulta las ofertas activas"

### Búsqueda por Cliente
- ✅ "Busca las ofertas de Juan Pérez"
- ✅ "Quiero ver las ofertas de María"
- ✅ "Ofertas de BALDEMAR AGUILAR"

### Búsqueda por Ubicación
- ✅ "Dame las ofertas de la sucursal de Morelia"
- ✅ "Ofertas de Vento Morelia Chapultepec"
- ✅ "Muéstrame ofertas de Guadalajara"

### Filtros por Monto
- ✅ "Ofertas mayores a 50 mil pesos"
- ✅ "Busca ofertas entre 30 mil y 100 mil"
- ✅ "Ofertas de más de 1 millón"

### Filtros por Fecha
- ✅ "Ofertas de enero de 2024"
- ✅ "Muéstrame ofertas del último trimestre"
- ✅ "Ofertas desde el 1 de enero hasta hoy"
- ✅ "Ofertas de esta semana"

### Consultas Complejas (Múltiples Filtros)
- ✅ "Ofertas autorizadas de Vento Morelia mayores a 30 mil del último trimestre"
- ✅ "Busca ofertas activas de Juan Pérez en seguimiento"
- ✅ "Dame ofertas de Italika mayores a 50 mil de este mes"

---

## 🔐 Seguridad y Permisos

### Sistema RBAC (Row-Level Security)

La API aplica automáticamente filtros de seguridad basados en el nivel del usuario:

| Nivel | Rol | Acceso |
|-------|-----|--------|
| 1-2 | Dirección | Todas las ofertas, todos los filtros |
| 3-4 | Regional/Divisional | Solo región asignada, todos los filtros |
| 5-6 | Supervisión | Solo sucursales supervisadas, todos los filtros |
| 7 | Análisis | Solo área funcional, todos los filtros |
| 8-9 | Operaciones | Solo ofertas propias, filtros limitados |

### Restricciones por Nivel

**Usuarios nivel 8-9 NO pueden filtrar por**:
- ❌ `sucursal_nombre`
- ❌ `distribuidor_nombre`

**El agente debe**:
- Detectar el nivel del usuario desde `X-RBAC-Filters`
- Omitir filtros prohibidos automáticamente
- Informar al usuario amablemente sobre la restricción

---

## 🎯 Mejores Prácticas

### 1. Confirmación Antes de Buscar
Antes de ejecutar la búsqueda, el agente debe confirmar los filtros:

```
Usuario: "Busca ofertas de Juan Pérez de Morelia"
Agente: "Voy a buscar ofertas del cliente 'Juan Pérez' en la sucursal 'Morelia'. ¿Procedo?"
```

### 2. Manejo de Errores Elegante

```
Usuario: "Busca ofertas de la sucursal XYZ"
API: 404 - Sucursal no encontrada
Agente: "No encontré una sucursal llamada 'XYZ'. ¿Puedes verificar el nombre?
         Tal vez quisiste decir 'Vento Morelia' o 'Guadalajara Centro'?"
```

### 3. Búsqueda Incremental

```
Usuario: "Busca ofertas de Juan Pérez"
API: 0 resultados
Agente: "No encontré ofertas para 'Juan Pérez'.
         ¿Quieres que busque solo por 'Juan' o 'Pérez'?
         O puedes ampliar la búsqueda sin filtro de cliente."
```

### 4. Paginación Proactiva

```
API: 50 resultados (de 150 totales)
Agente: "Encontré 150 ofertas. Mostrando las primeras 50:
         [lista de ofertas]

         ¿Quieres ver las siguientes 50?"
```

### 5. Presentación Clara de Resultados

```
Agente: "Encontré 42 ofertas autorizadas de Vento Morelia:

1. OF-2024-001234
   Cliente: Juan Pérez García
   Monto: $75,000 MXN
   Estado: Autorización
   Fecha: 15/01/2024

2. OF-2024-001235
   Cliente: María López Sánchez
   Monto: $50,000 MXN
   Estado: Autorización
   Fecha: 16/01/2024

[...]

Total: 42 ofertas | Mostrando 1-10
¿Quieres ver más detalles de alguna oferta?"
```

---

## 🐛 Debugging

### Activar Logging Detallado

En `gemini_agent_example.py`, descomenta estas líneas:

```python
# Logging para debug
print(f"🔍 Gemini interpretó los parámetros: {json.dumps(params, indent=2, ensure_ascii=False)}")
```

### Verificar Function Call

```python
import json

# Ver qué función llamó Gemini
for part in response.parts:
    if hasattr(part, 'function_call'):
        print(f"Función: {part.function_call.name}")
        print(f"Parámetros: {json.dumps(dict(part.function_call.args), indent=2)}")
```

### Probar API Directamente

```bash
curl -X GET "https://your-api-domain.com/api/v1/ofertas?cliente_nombre=Juan%20Pérez" \
  -H "X-RBAC-Filters: base64-encoded-filters" \
  -H "Content-Type: application/json"
```

---

## 📊 Métricas y Evaluación

### KPIs para el Agente

- **Tasa de éxito de interpretación**: % de consultas correctamente interpretadas
- **Precisión de parámetros**: % de parámetros correctos vs esperados
- **Tiempo de respuesta**: Latencia total (Gemini + API)
- **Satisfacción del usuario**: Feedback sobre resultados

### Casos de Test

Incluye en tu suite de tests:

```python
test_cases = [
    {
        "consulta": "Ofertas de Juan Pérez",
        "esperado": {"cliente_nombre": "Juan Pérez"}
    },
    {
        "consulta": "Ofertas mayores a 50 mil",
        "esperado": {"monto_min": 50000}
    },
    {
        "consulta": "Ofertas autorizadas de Morelia del último mes",
        "esperado": {
            "etapa": "Autorización",
            "sucursal_nombre": "Morelia",
            "fecha_desde": "2024-12-01",  # Calculado dinámicamente
            "fecha_hasta": "2024-12-31"
        }
    }
]
```

---

## 🔄 Actualización y Mantenimiento

### Agregar Nuevos Parámetros

1. Actualizar `gemini_function_declaration.json`:
   ```json
   {
     "nuevo_parametro": {
       "type": "string",
       "description": "Descripción clara para Gemini..."
     }
   }
   ```

2. Actualizar `GEMINI_API_GUIDE.md` con ejemplos

3. Agregar casos de uso en `gemini_agent_example.py`

### Modificar Comportamiento

Ajusta las descripciones en `function_declaration.json` para guiar mejor a Gemini:

```json
{
  "cliente_nombre": {
    "description": "NUEVO COMPORTAMIENTO: Usa cuando... [instrucciones mejoradas]"
  }
}
```

---

## 📚 Referencias

- [Gemini Function Calling Documentation](https://ai.google.dev/gemini-api/docs/function-calling)
- [Google AI Studio](https://aistudio.google.com/)
- [Gemini API Python Quickstart](https://ai.google.dev/gemini-api/docs/quickstart?lang=python)
- [MaxiKash API Documentation](../README.md)

---

## 🤝 Soporte

Si tienes problemas con la implementación:

1. Revisa el archivo `GEMINI_API_GUIDE.md` para casos de uso detallados
2. Ejecuta `gemini_agent_example.py` en modo debug
3. Verifica que las variables de entorno estén configuradas correctamente
4. Prueba la API directamente con `curl` para descartar problemas de red

---

**Última actualización**: 2026-01-06
**Versión**: 1.0
