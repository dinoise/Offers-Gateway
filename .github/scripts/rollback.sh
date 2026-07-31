#!/bin/bash
# Script de Rollback para Cloud Run
# Uso: ./rollback.sh <SERVICE_NAME> <REGION> [TRAFFIC_PERCENT]

set -e  # Exit on error

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Función de logging
log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Validar argumentos
if [ $# -lt 2 ]; then
    log_error "Uso: $0 <SERVICE_NAME> <REGION> [TRAFFIC_PERCENT]"
    log_info "Ejemplo: $0 mk-api-prod us-central1 100"
    exit 1
fi

SERVICE_NAME=$1
REGION=$2
TRAFFIC_PERCENT=${3:-100}

log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "INICIANDO ROLLBACK DE CLOUD RUN"
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "Servicio: $SERVICE_NAME"
log_info "Región: $REGION"
log_info "Tráfico a revertir: $TRAFFIC_PERCENT%"
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Verificar que gcloud esté instalado
if ! command -v gcloud &> /dev/null; then
    log_error "gcloud CLI no está instalado"
    exit 1
fi

# Verificar autenticación
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" &> /dev/null; then
    log_error "No hay cuenta de GCP autenticada"
    log_info "Ejecuta: gcloud auth login"
    exit 1
fi

log_success "Autenticación verificada"

# Obtener lista de revisiones
log_info "Obteniendo lista de revisiones..."
REVISIONS=$(gcloud run services describe "$SERVICE_NAME" \
    --region="$REGION" \
    --format='value(status.traffic[].revisionName)')

if [ -z "$REVISIONS" ]; then
    log_error "No se pudieron obtener revisiones del servicio"
    exit 1
fi

# Convertir a array
REVISIONS_ARRAY=($REVISIONS)
REVISION_COUNT=${#REVISIONS_ARRAY[@]}

log_success "Se encontraron $REVISION_COUNT revisiones"

# Mostrar revisiones actuales
echo ""
log_info "Distribución actual de tráfico:"
gcloud run services describe "$SERVICE_NAME" \
    --region="$REGION" \
    --format='table(status.traffic[].revisionName,status.traffic[].percent,status.traffic[].latestRevision)'

echo ""

# Validar que hay al menos 2 revisiones
if [ "$REVISION_COUNT" -lt 2 ]; then
    log_error "No hay revisión anterior disponible para rollback"
    log_info "Solo existe 1 revisión: ${REVISIONS_ARRAY[0]}"
    exit 1
fi

# Identificar revisiones
CURRENT_REVISION="${REVISIONS_ARRAY[0]}"
PREVIOUS_REVISION="${REVISIONS_ARRAY[1]}"

log_info "Revisión actual (a desactivar): $CURRENT_REVISION"
log_info "Revisión anterior (a activar): $PREVIOUS_REVISION"
echo ""

# Confirmación del usuario (si es interactivo)
if [ -t 0 ]; then
    read -p "¿Confirmar rollback de $CURRENT_REVISION a $PREVIOUS_REVISION? (y/N): " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_warning "Rollback cancelado por el usuario"
        exit 0
    fi
fi

# Realizar rollback
log_info "Ejecutando rollback..."
if gcloud run services update-traffic "$SERVICE_NAME" \
    --region="$REGION" \
    --to-revisions="$PREVIOUS_REVISION=$TRAFFIC_PERCENT" \
    --quiet; then

    log_success "Rollback ejecutado correctamente"
else
    log_error "Falló el rollback"
    exit 1
fi

# Esperar a que el cambio se aplique
log_info "Esperando que el cambio se aplique (5 segundos)..."
sleep 5

# Verificar estado final
echo ""
log_info "Distribución de tráfico después del rollback:"
gcloud run services describe "$SERVICE_NAME" \
    --region="$REGION" \
    --format='table(status.traffic[].revisionName,status.traffic[].percent,status.traffic[].latestRevision)'

echo ""

# Obtener URL del servicio
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
    --region="$REGION" \
    --format='value(status.url)')

log_info "URL del servicio: $SERVICE_URL"

# Health check opcional
echo ""
read -p "¿Realizar health check del servicio? (y/N): " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    log_info "Realizando health check..."

    ENDPOINTS=("/" "/health" "/docs")
    SUCCESS=false

    for endpoint in "${ENDPOINTS[@]}"; do
        log_info "Probando: ${SERVICE_URL}${endpoint}"
        if curl -sf -m 10 "${SERVICE_URL}${endpoint}" > /dev/null 2>&1; then
            log_success "Endpoint ${endpoint} respondió correctamente"
            SUCCESS=true
            break
        else
            log_warning "Endpoint ${endpoint} no respondió"
        fi
    done

    if [ "$SUCCESS" = true ]; then
        log_success "Health check exitoso"
    else
        log_warning "Ningún endpoint respondió. Verifica manualmente el servicio."
    fi
fi

# Resumen final
echo ""
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_success "ROLLBACK COMPLETADO"
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "Servicio: $SERVICE_NAME"
log_info "Revisión activa: $PREVIOUS_REVISION ($TRAFFIC_PERCENT%)"
log_info "Revisión desactivada: $CURRENT_REVISION"
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Logs recientes (opcional)
read -p "¿Ver logs recientes del servicio? (y/N): " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    log_info "Últimos 20 logs del servicio:"
    gcloud logging read \
        "resource.type=cloud_run_revision AND resource.labels.service_name=$SERVICE_NAME" \
        --limit=20 \
        --format="table(timestamp,severity,textPayload)" \
        --region="$REGION" || log_warning "No se pudieron obtener logs"
fi

echo ""
log_success "Script completado exitosamente"
exit 0
