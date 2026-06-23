// k6 Spike Test — v7 突发流量测试
//
// 模拟突发流量(从 0 直接跳到 1000 VUs),
// 验证 v7 的 auto-scaling 和 graceful degradation
//
// 运行方式:
//   k6 run --env V7_URL=https://v7.example.com ops/k6/spike-test.js

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const spikeErrors = new Rate('spike_errors');

export const options = {
  stages: [
    { duration: '10s', target: 0 },     // warm up
    { duration: '5s', target: 1000 },   // 突发到 1000 VUs
    { duration: '30s', target: 1000 },  // 保持
    { duration: '5s', target: 0 },     // 快速回落
    { duration: '30s', target: 0 },     // cool down
  ],
  thresholds: {
    'http_req_duration': ['p(99)<10000'],  // P99 < 10s under spike
    'spike_errors': ['rate<0.10'],  // 错误率 < 10% even under spike
  },
};

const V7_URL = __ENV.V7_URL || 'http://localhost:8080';

export default function () {
  const endpoint = Math.random() < 0.7 ? '/health/live' : '/v1/run';
  let res;

  if (endpoint === '/health/live') {
    res = http.get(`${V7_URL}${endpoint}`);
  } else {
    res = http.post(
      `${V7_URL}${endpoint}`,
      JSON.stringify({ description: 'spike test', budget: 1.0 }),
      { headers: { 'Content-Type': 'application/json' } }
    );
  }

  const ok = check(res, {
    'spike: status not 5xx': (r) => r.status < 500,
  });
  spikeErrors.add(!ok);
}
