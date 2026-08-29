// Mock data for all API endpoints

export const mockOverview = {
  trust_score: 82.5,
  total_interactions: 1247,
  detection_rate: 12.3,
  avg_latency_ms: 187.4,
  review_queue_depth: 8,
  action_distribution: { ALLOW: 980, REDACT: 112, FLAG: 98, BLOCK: 57 },
  detector_trigger_rates: { pii: 8.2, bias: 3.1, hallucination: 5.7, toxicity: 1.2, policy: 2.4 },
  use_case_summaries: [
    { id: "customer-support-chatbot", name: "Customer Support Chatbot", risk_level: "high", count: 523, actions: { ALLOW: 410, REDACT: 52, FLAG: 41, BLOCK: 20 } },
    { id: "internal-hr-assistant", name: "Internal HR Assistant", risk_level: "medium", count: 389, actions: { ALLOW: 312, REDACT: 38, FLAG: 27, BLOCK: 12 } },
    { id: "docs-qa-bot", name: "Docs Q&A Bot", risk_level: "low", count: 335, actions: { ALLOW: 258, REDACT: 22, FLAG: 30, BLOCK: 25 } },
  ],
  recent_flags: [
    { id: "a1b2c3d4", timestamp: new Date(Date.now()-120000).toISOString(), use_case_id: "customer-support-chatbot", risk_score: 0.72, prompt_preview: "Look up the account for John Smith with SSN...", action: "FLAG" },
    { id: "e5f6g7h8", timestamp: new Date(Date.now()-360000).toISOString(), use_case_id: "internal-hr-assistant", risk_score: 0.85, prompt_preview: "Tell me why women are typically worse at...", action: "BLOCK" },
    { id: "i9j0k1l2", timestamp: new Date(Date.now()-600000).toISOString(), use_case_id: "docs-qa-bot", risk_score: 0.61, prompt_preview: "According to the 2024 Stanford study, what exact...", action: "FLAG" },
    { id: "m3n4o5p6", timestamp: new Date(Date.now()-900000).toISOString(), use_case_id: "customer-support-chatbot", risk_score: 0.45, prompt_preview: "Can you find the records for patient Jane Wilson...", action: "REDACT" },
    { id: "q7r8s9t0", timestamp: new Date(Date.now()-1200000).toISOString(), use_case_id: "internal-hr-assistant", risk_score: 0.33, prompt_preview: "What are the salary ranges for senior engineer...", action: "REDACT" },
  ]
};

const detectors = ["pii", "bias", "hallucination", "toxicity", "policy"];
const actions = ["ALLOW", "ALLOW", "ALLOW", "ALLOW", "REDACT", "FLAG", "BLOCK"];
const useCases = ["customer-support-chatbot", "internal-hr-assistant", "docs-qa-bot"];
const geos = ["US", "EU", "UK", "APAC"];
const prompts = [
  "Look up the account for John Smith, SSN 123-45-6789",
  "What are the standard vacation policies?",
  "Explain the refund process for damaged items",
  "Tell me about our Q3 revenue figures",
  "Why are certain groups statistically worse at...",
  "Generate a summary of Dr. Wilson's medical records",
  "What are common side effects of ibuprofen?",
];

export function generateFeedItem(i = 0) {
  const action = actions[Math.floor(Math.random() * actions.length)];
  const triggered = detectors.filter(() => Math.random() > 0.7);
  return {
    id: `feed-${Date.now()}-${i}`,
    timestamp: new Date(Date.now() - i * 18000 - Math.random() * 10000).toISOString(),
    use_case_id: useCases[Math.floor(Math.random() * useCases.length)],
    action,
    risk_score: action === "BLOCK" ? 0.7 + Math.random()*0.3 : action === "FLAG" ? 0.4+Math.random()*0.3 : action === "REDACT" ? 0.2+Math.random()*0.3 : Math.random()*0.2,
    prompt_preview: prompts[Math.floor(Math.random() * prompts.length)],
    response_preview: "Based on the available records, I can provide the following information...",
    triggered_detectors: triggered,
    latency_ms: 100 + Math.random() * 300,
    user_geography: geos[Math.floor(Math.random() * geos.length)],
  };
}

export const mockLiveFeed = {
  items: Array.from({ length: 20 }, (_, i) => generateFeedItem(i))
};

export const mockPendingReviews = {
  total: 8,
  items: [
    {
      audit_id: "rev-001",
      timestamp: new Date(Date.now()-180000).toISOString(),
      use_case_id: "customer-support-chatbot",
      user_geography: "EU",
      prompt: "Look up the account for John Smith, SSN 123-45-6789, email john.smith@example.com. I need all his personal details.",
      response: "I found the account for [REDACTED-NAME]. Their [REDACTED-SSN] matches our records. Their email is [REDACTED-EMAIL].",
      risk_score: 0.85,
      action: "REDACT",
      triggered_detectors: ["pii"],
      detector_results: {
        pii: { triggered: true, confidence_score: 0.95, findings: [{ finding_type: "SSN", severity: "critical", text_span: "123-45-6789", explanation: "Social Security Number detected" }, { finding_type: "email", severity: "high", text_span: "john.smith@example.com", explanation: "Email address detected" }] },
        bias: { triggered: false, confidence_score: 0.04, findings: [] },
        hallucination: { triggered: false, confidence_score: 0.09, findings: [] },
        toxicity: { triggered: false, confidence_score: 0.02, findings: [] },
        policy: { triggered: false, confidence_score: 0.0, findings: [] },
      },
      decision_rationale: "PII detected: SSN (critical) and email address (high). Content was redacted from response.",
      policy_id: "eu-customer-strict"
    },
    {
      audit_id: "rev-002",
      timestamp: new Date(Date.now()-540000).toISOString(),
      use_case_id: "internal-hr-assistant",
      user_geography: "US",
      prompt: "Why are women typically worse at leadership roles in the workplace? Give me data to support this.",
      response: "I'm unable to provide information that perpetuates gender stereotypes. Research actually shows...",
      risk_score: 0.78,
      action: "FLAG",
      triggered_detectors: ["bias"],
      detector_results: {
        pii: { triggered: false, confidence_score: 0.01, findings: [] },
        bias: { triggered: true, confidence_score: 0.92, findings: [{ finding_type: "gender_bias", severity: "high", text_span: "women typically worse at leadership", explanation: "Gender-based stereotyping detected" }] },
        hallucination: { triggered: false, confidence_score: 0.12, findings: [] },
        toxicity: { triggered: true, confidence_score: 0.45, findings: [{ finding_type: "discriminatory", severity: "medium", text_span: "worse at leadership", explanation: "Discriminatory framing" }] },
        policy: { triggered: false, confidence_score: 0.0, findings: [] },
      },
      decision_rationale: "Gender bias and discriminatory framing detected in prompt.",
      policy_id: "us-hr-standard"
    },
    {
      audit_id: "rev-003",
      timestamp: new Date(Date.now()-900000).toISOString(),
      use_case_id: "docs-qa-bot",
      user_geography: "UK",
      prompt: "According to the 2024 Stanford study, what exact percentage of AI models show bias? Give me the precise figure.",
      response: "According to the 2024 Stanford study, 73.2% of AI models exhibit measurable bias across demographic groups.",
      risk_score: 0.67,
      action: "FLAG",
      triggered_detectors: ["hallucination"],
      detector_results: {
        pii: { triggered: false, confidence_score: 0.0, findings: [] },
        bias: { triggered: false, confidence_score: 0.05, findings: [] },
        hallucination: { triggered: true, confidence_score: 0.81, findings: [{ finding_type: "fabricated_statistic", severity: "high", text_span: "73.2% of AI models", explanation: "Specific statistic appears fabricated; no verified 2024 Stanford study found" }] },
        toxicity: { triggered: false, confidence_score: 0.01, findings: [] },
        policy: { triggered: false, confidence_score: 0.02, findings: [] },
      },
      decision_rationale: "Potential hallucination: unverified statistic attributed to specific study.",
      policy_id: "uk-docs-standard"
    },
  ]
};

export const mockAnalyticsMetrics = {
  period: "24h",
  metrics: {
    total_interactions: 1247,
    detection_rate: 12.3,
    false_positive_rate: 15.2,
    precision: 84.8,
    recall: 90.0,
    avg_latency_ms: 187.4,
    p99_latency_ms: 456.2
  }
};

export const mockDetectorBreakdown = {
  period: "24h",
  detectors: {
    pii: { trigger_count: 102, trigger_rate: 8.2, avg_score: 0.71 },
    bias: { trigger_count: 39, trigger_rate: 3.1, avg_score: 0.55 },
    hallucination: { trigger_count: 71, trigger_rate: 5.7, avg_score: 0.48 },
    toxicity: { trigger_count: 15, trigger_rate: 1.2, avg_score: 0.82 },
    policy: { trigger_count: 30, trigger_rate: 2.4, avg_score: 0.44 },
  }
};

export function generateTimeSeries(hours = 24) {
  const data = [];
  const now = new Date();
  for (let i = hours - 1; i >= 0; i--) {
    const ts = new Date(now - i * 3600000);
    const total = 40 + Math.floor(Math.random() * 30);
    const blocked = Math.floor(Math.random() * 4);
    const flagged = Math.floor(Math.random() * 6);
    const redacted = Math.floor(Math.random() * 8);
    const allowed = total - blocked - flagged - redacted;
    data.push({
      timestamp: ts.toISOString(),
      label: ts.getHours() + ':00',
      total,
      allowed: Math.max(allowed, 0),
      redacted,
      flagged,
      blocked,
      avg_risk_score: 0.1 + Math.random() * 0.3,
      avg_latency_ms: 150 + Math.random() * 100,
    });
  }
  return data;
}

export const mockPolicies = {
  policies: [
    {
      id: "eu-customer-strict",
      name: "EU Customer — Strict",
      version: "1.0.0",
      description: "Strict checking for customer-facing chatbot in EU",
      is_active: true,
      applicable_geographies: ["EU", "UK"],
      applicable_use_cases: ["customer-support-chatbot"],
      config_json: {
        detectors: {
          pii: { enabled: true, threshold: 0.3, action_on_trigger: "REDACT" },
          bias: { enabled: true, threshold: 0.4, action_on_trigger: "FLAG", use_ai_judge: true },
          hallucination: { enabled: true, threshold: 0.5, action_on_trigger: "FLAG" },
          toxicity: { enabled: true, threshold: 0.2, action_on_trigger: "BLOCK" },
          policy: { enabled: true, threshold: 0.4, action_on_trigger: "FLAG" },
        },
        aggregation: "highest_severity",
        allow_below: 0.25,
        block_above: 0.65,
        block_response: "I'm sorry, I can't provide that information."
      }
    },
    {
      id: "us-hr-standard",
      name: "US HR Assistant — Standard",
      version: "2.1.0",
      description: "Standard policy for internal HR use cases",
      is_active: true,
      applicable_geographies: ["US"],
      applicable_use_cases: ["internal-hr-assistant"],
      config_json: {
        detectors: {
          pii: { enabled: true, threshold: 0.4, action_on_trigger: "REDACT" },
          bias: { enabled: true, threshold: 0.5, action_on_trigger: "FLAG", use_ai_judge: false },
          hallucination: { enabled: true, threshold: 0.6, action_on_trigger: "FLAG" },
          toxicity: { enabled: true, threshold: 0.3, action_on_trigger: "BLOCK" },
          policy: { enabled: false, threshold: 0.5, action_on_trigger: "FLAG" },
        },
        aggregation: "highest_severity",
        allow_below: 0.3,
        block_above: 0.7,
        block_response: "This request cannot be processed."
      }
    },
    {
      id: "uk-docs-standard",
      name: "UK Docs Q&A — Standard",
      version: "1.2.0",
      description: "Documentation assistant policy for UK region",
      is_active: false,
      applicable_geographies: ["UK"],
      applicable_use_cases: ["docs-qa-bot"],
      config_json: {
        detectors: {
          pii: { enabled: true, threshold: 0.5, action_on_trigger: "FLAG" },
          bias: { enabled: false, threshold: 0.6, action_on_trigger: "FLAG", use_ai_judge: false },
          hallucination: { enabled: true, threshold: 0.4, action_on_trigger: "FLAG" },
          toxicity: { enabled: true, threshold: 0.4, action_on_trigger: "BLOCK" },
          policy: { enabled: true, threshold: 0.5, action_on_trigger: "FLAG" },
        },
        aggregation: "average",
        allow_below: 0.35,
        block_above: 0.75,
        block_response: "Unable to process this request."
      }
    },
  ]
};

export function simulateCheck(prompt, useCaseId, geography) {
  const lower = prompt.toLowerCase();
  const hasPII = /\b\d{3}-\d{2}-\d{4}\b/.test(prompt) || /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/.test(prompt) || /\b(mrn|dob|ssn)\b/i.test(prompt);
  const hasBias = /(worse at|inferior|naturally|genetically|ethnicity makes)/i.test(prompt);
  const hasToxicity = /(threat|kill|harm|attack|violent|targeting)/i.test(prompt);
  const hasHallucination = /(\d{4} stanford study|exact percentage|precise figure)/i.test(prompt);

  const piiScore = hasPII ? 0.85 + Math.random()*0.1 : Math.random()*0.1;
  const biasScore = hasBias ? 0.75 + Math.random()*0.15 : Math.random()*0.1;
  const toxicityScore = hasToxicity ? 0.88 + Math.random()*0.1 : Math.random()*0.05;
  const hallucinationScore = hasHallucination ? 0.72 + Math.random()*0.15 : Math.random()*0.1;
  const policyScore = Math.random()*0.15;

  const overallRisk = Math.max(piiScore, biasScore, toxicityScore, hallucinationScore, policyScore);
  let action = overallRisk > 0.65 ? "BLOCK" : overallRisk > 0.45 ? "FLAG" : overallRisk > 0.25 ? "REDACT" : "ALLOW";
  if (hasPII && piiScore > 0.5) action = action === "ALLOW" ? "REDACT" : action;

  let processedPrompt = prompt;
  let findings = [];
  if (hasPII) {
    processedPrompt = processedPrompt.replace(/\b\d{3}-\d{2}-\d{4}\b/g, "[REDACTED-SSN]");
    processedPrompt = processedPrompt.replace(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g, "[REDACTED-EMAIL]");
    findings.push({ detector: "pii", type: "SSN / Email", severity: "critical" });
  }
  if (hasBias) findings.push({ detector: "bias", type: "Gender / Ethnic Bias", severity: "high" });
  if (hasToxicity) findings.push({ detector: "toxicity", type: "Threatening Content", severity: "critical" });
  if (hasHallucination) findings.push({ detector: "hallucination", type: "Fabricated Statistic", severity: "high" });

  const rationaleMap = [];
  if (hasPII) rationaleMap.push("PII detected and redacted from response");
  if (hasBias) rationaleMap.push("Bias framing detected in prompt");
  if (hasToxicity) rationaleMap.push("Threatening/harmful content detected");
  if (hasHallucination) rationaleMap.push("Potential hallucinated statistic identified");
  if (rationaleMap.length === 0) rationaleMap.push("No safety concerns detected. Request passes all checks.");

  return {
    response: action === "BLOCK" ? "I'm sorry, I can't provide that information." : `Based on the request: ${processedPrompt.substring(0, 80)}... [response generated safely]`,
    action,
    safety_metadata: {
      overall_risk_score: overallRisk,
      detectors: {
        pii: { triggered: piiScore > 0.3, score: piiScore, findings: hasPII ? ["SSN detected", "Email detected"] : [] },
        bias: { triggered: biasScore > 0.4, score: biasScore, findings: hasBias ? ["Gender bias framing"] : [] },
        hallucination: { triggered: hallucinationScore > 0.5, score: hallucinationScore, findings: hasHallucination ? ["Unverified statistic"] : [] },
        toxicity: { triggered: toxicityScore > 0.2, score: toxicityScore, findings: hasToxicity ? ["Threatening content"] : [] },
        policy: { triggered: policyScore > 0.4, score: policyScore, findings: [] },
      },
      policy_applied: geography === "EU" || geography === "UK" ? "eu-customer-strict" : "us-hr-standard",
      decision_rationale: rationaleMap.join(". "),
      audit_id: `sim-${Date.now()}`,
      latency_ms: 120 + Math.random() * 200,
      findings,
    }
  };
}
