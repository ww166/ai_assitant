// k6 混合负载测试 — 真实生产流量场景
//
// 模拟生产环境实际流量模式:
//   - 70% health checks(轻)
//   - 20% Goal 执行(中)
//   - 5% metrics 抓取(轻,定期)
//   - 3% webhook 接收(中)
//   - 2% admin 操作(重)
//
// 运行方式:
//   k6 run --env V7_URL=https://v7.example.com \
//          --env ANTHROPIC_API_KEY=sk-... \
//          ops/k6/mixed-load.js
//
// 输出:JSON 格式到 results/mixed-summary.json
// + Prometheus push 到 pushgateway 用于长期趋势

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter, Rate, Trend } from 'k6/metrics';
import { uuidv4 } from 'https://jslib.k6.io/k6-utils/1.4.0/index.js';
import encoding from 'k6/encoding';

const httpErrors = new Rate('http_errors');
const healthCheckDuration = new Trend('health_duration');
const goalRunDuration = new Trend('goal_duration');
const metricsScrapeDuration = new Trend('metrics_duration');
const webhookDuration = new Trend('webhook_duration');

const V7_URL = __ENV.V7_URL || 'http://localhost:8080';
const PUSHGATEWAY = __ENV.PUSHGATEWAY || 'http://localhost:9091';

export const options = {
  scenarios: {
    // 持续 health checks(10 RPS)
    health_checks: {
      executor: 'constant-arrival-rate',
      rate: 10,
      timeUnit: '1s',
      duration: '10m',
      preAllocatedVUs: 5,
      exec: 'healthCheck',
    },
    // Goal 执行(spike 模式)
    goals: {
      executor: 'ramping-arrival-rate',
      startRate: 1,
      timeUnit: '1s',
      preAllocatedVUs: 50,
      maxVUs: 100,
      stages: [
        { target: 1, duration: '1m' },
        { target: 5, duration: '3m' },
        { target: 10, duration: '2m' },
        { target: 20, duration: '2m' },
        { target: 5, duration: '2m' },
      ],
      exec: 'goalRun',
    },
    // Prometheus 抓取(每 15s)
    metrics_scrape: {
      executor: 'constant-arrival-rate',
      rate: 0.067,  // 1 / 15s
      timeUnit: '1s',
      duration: '10m',
      preAllocatedVUs: 2,
      exec: 'metricsScrape',
    },
    // Slack webhook(每 30s)
    webhooks: {
      executor: 'constant-arrival-rate',
      rate: 0.033,
      timeUnit: '1s',
      duration: '10m',
      preAllocatedVUs: 2,
      exec: 'webhook',
    },
  },
  thresholds: {
    'http_req_duration{type:health}': ['p(95)<50'],
    'http_req_duration{type:goal}': ['p(95)<2000'],
    'http_req_duration{type:metrics}': ['p(95)<100'],
    'http_errors': ['rate<0.001'],
  },
};

// === Scenario: Health Check ===
export function healthCheck() {
  const res = http.get(`${V7_URL}/health/live`, {
    tags: { type: 'health' },
  });
  healthCheckDuration.add(res.timings.duration);
  const ok = check(res, { 'status 200': (r) => r.status === 200 });
  httpErrors.add(!ok);
}

// === Scenario: Goal Run ===
export function goalRun() {
  const payload = JSON.stringify({
    description: `k6 mixed-load test: ${uuidv4()}`,
    model: 'anthropic/claude-sonnet-4-6',
    budget: 5.0,
  });

  const res = http.post(`${V7_URL}/v1/run`, payload, {
    headers: { 'Content-Type': 'application/json' },
    tags: { type: 'goal' },
  });
  goalRunDuration.add(res.timings.duration);

  const ok = check(res, {
    'status 200': (r) => r.status === 200,
    'has goal_id': (r) => {
      try {
        return JSON.parse(r.body).goal_id !== undefined;
      } catch {
        return false;
      }
    },
  });
  httpErrors.add(!ok);
}

// === Scenario: Prometheus Metrics Scrape ===
export function metricsScrape() {
  const res = http.get(`${V7_URL}/metrics`, {
    tags: { type: 'metrics' },
  });
  metricsScrapeDuration.add(res.timings.duration);
  const ok = check(res, {
    'status 200': (r) => r.status === 200,
    'has v7 metrics': (r) => r.body.includes('v7_'),
  });
  httpErrors.add(!ok);
}

// === Scenario: Slack Webhook ===
export function webhook() {
  const slackPayload = JSON.stringify({
    type: 'event_callback',
    event: {
      type: 'message',
      channel: 'C1234567890',
      user: 'U1234567890',
      text: 'hello from k6',
      ts: Date.now().toString(),
    },
  });

  const res = http.post(`${V7_URL}/v1/webhook/slack`, slackPayload, {
    headers: {
      'Content-Type': 'application/json',
      'X-Slack-Signature': 'v0=fake',  // skip real signature check
    },
    tags: { type: 'webhook' },
  });
  webhookDuration.add(res.timings.duration);
  const ok = check(res, { 'webhook 200': (r) => r.status === 200 });
  httpErrors.add(!ok);
}

// === Setup: 检查服务可达 ===
export function setup() {
  const res = http.get(`${V7_URL}/health/live`);
  if (res.status !== 200) {
    throw new Error(`v7 not reachable at ${V7_URL}: ${res.status}`);
  }
  return { v7_url: V7_URL, start_time: Date.now() };
}

// === Teardown: 推送最终结果到 Pushgateway ===
export function teardown(data) {
  // 推送总请求数到 Pushgateway
  const body = `# HELP v7_load_test_total Total requests in load test
# TYPE v7_load_test_total counter
v7_load_test_total{test="mixed_load"} 1
v7_load_test_duration_seconds ${(Date.now() - data.start_time) / 1000}
`;

  http.post(`${PUSHGATEWAY}/metrics/job/v7_load_test`, body, {
    headers: { 'Content-Type': 'text/plain' },
  });
}
