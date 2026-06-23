#!/usr/bin/env bash
# k6 负载测试运行脚本
# 依次运行所有 k6 测试套件

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RESULTS_DIR="${SCRIPT_DIR}/results"
mkdir -p "${RESULTS_DIR}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

V7_URL="${V7_URL:-http://localhost:8080}"

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_test() {
    echo -e "${BLUE}[TEST]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查 k6 是否安装
check_k6() {
    if ! command -v k6 &> /dev/null; then
        log_error "k6 not found. Install:"
        echo "  macOS:  brew install k6"
        echo "  Linux:  sudo apt-key adv --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69"
        echo "          echo 'deb https://dl.k6.io/deb stable main' | sudo tee /etc/apt/sources.list.d/k6.list"
        echo "          sudo apt-get update && sudo apt-get install k6"
        echo "  Docker: docker run -i grafana/k6 run -"
        exit 1
    fi
    log_info "k6 version: $(k6 version --quiet 2>/dev/null || echo unknown)"
}

# 验证 v7 可达
check_v7() {
    log_info "Checking v7 at $V7_URL..."
    if ! curl -sf "${V7_URL}/health/live" > /dev/null; then
        log_error "v7 not reachable at $V7_URL"
        exit 1
    fi
    log_info "v7 is healthy"
}

# 运行测试套件
run_test() {
    local test_file=$1
    local test_name=$(basename "$test_file" .js)

    log_test "Running $test_name..."
    k6 run \
        --out json="${RESULTS_DIR}/${test_name}.json" \
        --summary-trend-stats="avg,med,p(90),p(95),p(99)" \
        --env V7_URL="$V7_URL" \
        "$test_file" 2>&1 | tee "${RESULTS_DIR}/${test_name}.log"

    local exit_code=${PIPESTATUS[0]}
    if [ $exit_code -eq 0 ]; then
        log_info "✓ $test_name passed"
    else
        log_warn "✗ $test_name failed (exit=$exit_code)"
    fi

    return $exit_code
}

main() {
    log_info "================================================"
    log_info "v7 Load Test Suite"
    log_info "Target: $V7_URL"
    log_info "Results: $RESULTS_DIR"
    log_info "================================================"

    check_k6
    check_v7

    local failed=0
    for test_file in "${SCRIPT_DIR}"/*.js; do
        if ! run_test "$test_file"; then
            ((failed++)) || true
        fi
    done

    log_info "================================================"
    log_info "Summary: $((4 - failed))/4 test suites passed"
    log_info "================================================"

    if [ "$failed" -gt 0 ]; then
        exit 1
    fi
}

main "$@"
