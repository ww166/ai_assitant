// k6 负载测试 — v7 Health Endpoints
// 验证在 100 VUs 下 health/live 和 health/ready 端点的稳定性和响应时间
//
// 运行方式:
//   k6 run --env V7_URL=https://v7.example.com ops/k6/health-check.js
//
// 输出指标:
//   http_req_duration (P50/P95/P99)
//   http_req_failed (错误率)
//   http_reqs (吞吐量)

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// 自定义指标
const errorRate = new Rate('errors');
const liveDuration = new Trend('live_duration');
const readyDuration = new Trend('ready_duration');

export const options = {
  stages: [
    // Ramp up 30s
    { duration: '30s', target: 100 },
    // Steady 2min
    { duration: '2m', target: 100 },
    // Spike 30s
    { duration: '30s', target: 500 },
    // Recovery 30s
    { duration: '30s', target: 100 },
    // Ramp down
    { duration: '30s', target: 0 },
  ],
  thresholds: {
    // 健康检查 SLOs
    'http_req_duration{endpoint:live}': ['p(95)<50', 'p(99)<100'],  // 95% < 50ms, 99% < 100ms
    'http_req_duration{endpoint:ready}': ['p(95)<100', 'p(99)<200'],
    'http_req_failed': ['rate<0.001'],  // 错误率 < 0.1%
    'errors': ['rate<0.001'],
  },
};

const V7_URL = __ENV.V7_URL || 'http://localhost:8080';

export default function () {
  // Test 1: liveness probe(must be fast + always 200)
  const liveRes = http.get(`${V7_URL}/health/live`, {
    tags: { endpoint: 'live' },
  });
  liveDuration.add(liveRes.timings.duration);
  const liveOk = check(liveRes, {
    'live status 200': (r) => r.status === 200,
    'live response time < 50ms': (r) => r.timings.duration < 50,
    'live body has status': (r) => r.body.includes('alive'),
  });
  errorRate.add(!liveOk);

  // Test 2: readiness probe(can be slower)
  const readyRes = http.get(`${V7_URL}/health/ready`, {
    tags: { endpoint: 'ready' },
  });
  readyDuration.add(readyRes.timings.duration);
  const readyOk = check(readyRes, {
    'ready status 200': (r) => r.status === 200,
    'ready response time < 100ms': (r) => r.timings.duration < 100,
    'ready body has status': (r) => r.body.includes('ready'),
  });
  errorRate.add(!readyOk);

  // Sleep 模拟真实流量(20 RPS per VU)
  sleep(0.05);
}
