const BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function get(endpoint) {
  const res = await fetch(`${BASE}${endpoint}`);
  if (!res.ok) throw new Error(`GET ${endpoint} failed: ${res.status}`);
  return res.json();
}

async function post(endpoint, data) {
  const res = await fetch(`${BASE}${endpoint}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`POST ${endpoint} failed: ${res.status}`);
  return res.json();
}

async function put(endpoint, data) {
  const res = await fetch(`${BASE}${endpoint}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`PUT ${endpoint} failed: ${res.status}`);
  return res.json();
}

export const API = {
  // Dashboard
  getDashboardOverview:   ()                          => get('/v1/dashboard/overview'),
  getLiveFeed:            (limit = 20)                => get(`/v1/dashboard/live-feed?limit=${limit}`),
  getUseCases:            ()                          => get('/v1/dashboard/use-cases'),

  // Reviews
  getPendingReviews:      ()                          => get('/v1/reviews/pending'),
  getReviewDetail:        (auditId)                   => get(`/v1/reviews/${auditId}`),
  submitReview:           (auditId, decision, notes)  => post(`/v1/reviews/${auditId}/decision`, { decision, reviewer_id: 'admin', notes }),

  // Analytics
  getMetrics:             (period = '24h')            => get(`/v1/analytics/metrics?period=${period}`),
  getDetectorBreakdown:   (period = '24h')            => get(`/v1/analytics/detector-breakdown?period=${period}`),
  getTimeSeries:          (period = '24h', interval = '1h') => get(`/v1/analytics/time-series?period=${period}&interval=${interval}`),

  // Policies
  getPolicies:            ()                          => get('/v1/policies'),
  getPolicy:              (id)                        => get(`/v1/policies/${id}`),
  updatePolicy:           (id, configJson)            => put(`/v1/policies/${id}`, { config_json: configJson }),

  // Simulator
  simulateCheck:          (prompt, useCaseSlug, geography = 'US') => post('/v1/check/simulate', {
                            prompt,
                            use_case_slug: useCaseSlug,
                            metadata: { user_geography: geography },
                          }),

  // Health
  healthCheck:            ()                          => get('/v1/health'),
};