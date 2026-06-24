# 16 · 负载测试

> 路径:`ops/k6/`
> 4 个脚本 + 1 个 runner:`goals-execution.js` / `health-check.js` / `mixed-load.js` / `spike-test.js` / `run-load-tests.sh`

---

## 4 个场景

| 脚本 | 流量形态 | 目标 |
|---|---|---|
| `goals-execution.js` | 持续提交 Goal,30min 恒定 50 RPS | 稳态 throughput + 成本 |
| `health-check.js` | 1000 RPS ping `/health/live` | 探针路径 baseline latency |
| `mixed-load.js` | 70% read + 20% write + 10% 状态查询 | 真实流量分布 |
| `spike-test.js` | 0→500 RPS 突发 30s,再回落 | HPA / 限流 / 熔断 |

## runner

```bash
# 装 k6
brew install k6

# 跑单个
k6 run ops/k6/health-check.js

# 跑全部
bash ops/k6/run-load-tests.sh
```

`run-load-tests.sh` 做的事(简化):

1. 等目标服务 ready(curl /health/ready)
2. 依次跑 4 个脚本
3. 每个脚本结果输出到 `results/<timestamp>/<script>.json`
4. 失败时 exit 1(可接入 CI)

## 典型 k6 脚本骨架

`health-check.js` 简化:

```javascript
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 100 },   // 30s 升到 100 RPS
    { duration: '5m', target: 100 },    // 5m 维持
    { duration: '30s', target: 0 },     // 30s 降回 0
  ],
  thresholds: {
    http_req_duration: ['p(99)<500'],   // P99 < 500ms
    http_req_failed: ['rate<0.01'],      // 错误率 < 1%
  },
};

export default function () {
  const res = http.get(`${__ENV.V7_ENDPOINT}/health/live`);
  check(res, {
    'status is 200': (r) => r.status === 200,
  });
}
```

跑:

```bash
V7_ENDPOINT=https://v7-prod-us.example.com \
  k6 run ops/k6/health-check.js
```

## 关键指标

k6 跑完输出:

| 指标 | 期望 |
|---|---|
| `http_req_duration` P50 / P95 / P99 | < 你的 SLO 阈值 |
| `http_req_failed` rate | < 0.5% |
| `iterations` count | ≥ 你期望的总数 |
| `vus` peak | ≤ 服务容量 |
| `data_received` / `data_sent` | 监控带宽 |

## 加一个新场景

例:加"Goal 重试压力"。

1. `ops/k6/goal-retry.js`:

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 20,
  duration: '2m',
};

const GOAL = '故意失败的 Goal 用于压测重试逻辑';

export default function () {
  // 第 1 次故意发空 description,触发 4xx
  let r1 = http.post(`${__ENV.V7_ENDPOINT}/v1/run`, '{}', {
    headers: { 'content-type': 'application/json' },
  });
  check(r1, { 'first attempt fails as expected': (r) => r.status >= 400 });

  sleep(1);

  // 第 2 次修正
  let r2 = http.post(
    `${__ENV.V7_ENDPOINT}/v1/run`,
    JSON.stringify({ description: GOAL }),
    { headers: { 'content-type': 'application/json' } }
  );
  check(r2, { 'second attempt succeeds': (r) => r.status === 200 });
}
```

2. `run-load-tests.sh` 加一行 `k6 run $SCRIPT_DIR/goal-retry.js`
3. PR review → merge

## 跑 k6 的环境要求

```bash
# CPU: k6 单进程能跑 30k~50k RPS,足够压测中型集群
# Memory: ~50MB
# Network: 出站到 V7_ENDPOINT
# 不要在办公网跑(可能触发 WAF),用 staging 或预发环境
```

## 配合 Prometheus 看

k6 跑的时候,同步在另一个终端看 Grafana:

```bash
# 1. 启 k6
k6 run ops/k6/mixed-load.js

# 2. 另开一个 terminal,实时看
watch -n 2 'curl -s "https://prometheus.v7.example.com/api/v1/query?query=rate(v7_http_requests_total[1m])" | jq'

# 3. 看 HPA 状态
kubectl get hpa -n v7-prod-us -w
```

期望:流量上去 → v7_cpu_usage_percent 上 → HPA 扩容 → latency 不爆。

## 失败模式

| 现象 | 可能原因 |
|---|---|
| 错误率突增 | 服务没准备好 / endpoint 错 / WAF 拦截 |
| 延迟 P99 暴涨 | DB 连接池耗尽 / 锁竞争 / 内存压力 |
| k6 自己 OOM | VU 太多,降到 1000 以内 |
| 网络断 | endpoint 不对 / DNS 问题 |
| 跑完 thresholds 全 fail | 服务容量不够,先扩容再压 |
