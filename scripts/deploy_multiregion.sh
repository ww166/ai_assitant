#!/usr/bin/env bash
# v7 多区域部署脚本
# 使用 Kustomize overlays 分别部署到 us-east-1 / eu-west-1 / ap-southeast-1

set -euo pipefail

KUSTOMIZE_DIR="$(dirname "$0")/../ops/kustomize"
REGIONS=("us-east-1" "eu-west-1" "ap-southeast-1")

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查前置依赖
check_prerequisites() {
    log_info "Checking prerequisites..."

    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl not found. Install: https://kubernetes.io/docs/tasks/tools/"
        exit 1
    fi

    if ! command -v kustomize &> /dev/null; then
        log_error "kustomize not found. Install: https://kubectl.docs.kubernetes.io/installation/kustomize/"
        exit 1
    fi

    if ! command -v helm &> /dev/null; then
        log_error "helm not found. Install: https://helm.sh/docs/intro/install/"
        exit 1
    fi

    log_info "Prerequisites OK"
}

# 部署单个区域
deploy_region() {
    local region=$1
    local cluster_context=$2

    log_info "================================================"
    log_info "Deploying to region: $region (context: $cluster_context)"
    log_info "================================================"

    # 切换 kubectl context
    if [ -n "$cluster_context" ]; then
        kubectl config use-context "$cluster_context"
    fi

    # 生成 Kustomize 输出
    log_info "Building kustomize overlay..."
    kustomize build "$KUSTOMIZE_DIR/overlays/$region" > /tmp/v7-$region.yaml

    # 应用(ArgoCD 之外的手动部署)
    log_info "Applying manifests to $region..."
    kubectl apply -f /tmp/v7-$region.yaml

    # 验证部署
    log_info "Waiting for rollout..."
    kubectl rollout status deployment/v7 -n v7-prod-${region%-*} --timeout=5m || true

    # 健康检查
    log_info "Health check..."
    sleep 10
    local endpoint=$(kubectl get svc v7 -n v7-prod-${region%-*} -o jsonpath='{.status.loadBalancer.ingress[0].hostname}' 2>/dev/null || echo "")

    if [ -n "$endpoint" ]; then
        if curl -sf "http://${endpoint}/health/live" > /dev/null; then
            log_info "✓ $region health check passed"
        else
            log_warn "$region health check failed (endpoint: $endpoint)"
        fi
    else
        log_warn "No endpoint available for $region (ClusterIP service?)"
    fi

    log_info "Region $region deployment complete"
}

# 主流程
main() {
    check_prerequisites

    if [ "$#" -eq 0 ]; then
        log_info "Deploying to all 3 regions (default)"
        for region in "${REGIONS[@]}"; do
            cluster_context="v7-prod-${region}"
            deploy_region "$region" "$cluster_context"
        done
    else
        log_info "Deploying to specific regions: $*"
        for region in "$@"; do
            cluster_context="v7-prod-${region}"
            deploy_region "$region" "$cluster_context"
        done
    fi

    log_info "================================================"
    log_info "✓ All requested regions deployed"
    log_info "================================================"
}

main "$@"
