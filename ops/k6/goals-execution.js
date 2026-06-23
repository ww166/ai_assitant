// k6 负载测试 — v7 Goal 执行(POST /v1/run)
//
// 模拟多用户并发提交 Goal,验证 Goal 端点吞吐量和响应时间
//
// 运行方式:
//   k6 run --env V7_URL=https://v7.example.com --env ANTHROPIC_API_KEY=sk-... \
//          ops/k6/goals-execution.js

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';

const goalDuration = new Trend('goal_duration');
const goalErrors = new Rate('goal_errors');
const goalAccepted = new Counter('goal_accepted');
const goalCompleted = new Counter('goal_completed');

const GOAL_TEMPLATES = [
  { description: 'Write a Python hello world function', difficulty: 'easy' },
  { description: 'Generate pytest tests for a factorial function', difficulty: 'easy' },
  { description: 'Refactor class to use dependency injection', difficulty: 'medium' },
  { description: 'Fix off-by-one error in loop indexing', difficulty: 'easy' },
  { description: 'Implement async context manager', difficulty: 'medium' },
  { description: 'Write GitHub Actions CI workflow', difficulty: 'medium' },
  { description: 'Compute rolling 7-day average from time series', difficulty: 'medium' },
  { description: 'Design REST API for user management', difficulty: 'medium' },
];

export const options = {
  stages: [
    { duration: '1m', target: 50 },   // ramp to 50 VUs
    { duration: '5m', target: 50 },   // steady 50 VUs (real-world load)
    { duration: '1m', target: 100 },  // spike to 100
    { duration: '2m', target: 100 },
    { duration: '1m', target: 0 },    // ramp down
  ],
  thresholds: {
    // Goal 端点 SLO
    'http_req_duration{endpoint:goal}': ['p(50)<500', 'p(95)<2000', 'p(99)<5000'],
    'goal_errors': ['rate<0.05'],  // < 5% 错误
    'http_req_failed': ['rate<0.05'],
  },
};

const V7_URL = __ENV.V7_URL || 'http://localhost:8080';

export default function () {
  const template = GOAL_TEMPLATES[Math.floor(Math.random() * GOAL_TEMPLATES.length)];

  const payload = JSON.stringify({
    description: template.description,
    model: 'anthropic/claude-sonnet-4-6',
    budget: 10.0,
  });

  const params = {
    headers: {
      'Content-Type': 'application/json',
      'X-V7-Session-Id': `k6-session-${__VU}-${__ITER}`,
    },
    tags: { endpoint: 'goal', difficulty: template.difficulty },
  };

  const start = Date.now();
  const res = http.post(`${V7_URL}/v1/run`, payload, params);
  const duration = Date.now() - start;
  goalDuration.add(duration);

  const ok = check(res, {
    'goal status 200': (r) => r.status === 200,
    'goal has goal_id': (r) => {
      try {
        const body = JSON.parse(r.body);
        return body.goal_id !== undefined;
      } catch {
        return false;
      }
    },
    'goal accepted': (r) => {
      try {
        return JSON.parse(r.body).status === 'accepted';
      } catch {
        return false;
      }
    },
  });

  goalErrors.add(!ok);
  if (ok) {
    goalAccepted.add(1);
    const body = JSON.parse(res.body);
    if (body.goal_id) {
      // 模拟轮询直到完成(简化:直接当完成)
      goalCompleted.add(1);
    }
  }

  // Think time between requests
  sleep(Math.random() * 2 + 1);  // 1-3 秒
}

export function handleSummary(data) {
  return {
    'stdout': textSummary(data, { indent: ' ', enableColors: true }),
    'ops/k6/results/goals-summary.json': JSON.stringify(data, null, 2),
  };
}

function textSummary(data, options) {
  const indent = options.indent || '';
  const enableColors = options.enableColors;
  // 简化版本(实际用 k6 自带 textSummary)
  return JSON.stringify({
    metrics: {
      'http_reqs': data.metrics['http_reqs']?.values,
      'http_req_duration_p95': data.metrics['http_req_duration']?.values?.['p(95)'],
      'goal_errors': data.metrics['goal_errors']?.values,
      'goal_accepted': data.metrics['goal_accepted']?.values,
    },
  }, null, 2);
}
