const workflows = {
  access: {
    title: "Access Control Review",
    help: "Evaluate a user access request against policy and modeled risk.",
    sample: {
      user_id: "u-123",
      employment_type: "contractor",
      role: "engineer",
      system: "financial",
      system_category: "financial",
      data_sensitivity: "financial",
      access_level: "read",
      approval: false,
    },
    fields: [
      ["user_id", "User ID", "text"],
      ["employment_type", "Employment Type", "select", ["employee", "contractor", "intern"]],
      ["role", "Role", "select", ["engineer", "finance", "hr", "manager", "admin"]],
      ["system", "System", "select", ["email", "source_control", "financial", "production", "admin_console"]],
      ["system_category", "System Category", "select", ["standard", "financial", "production"]],
      ["data_sensitivity", "Data Sensitivity", "select", ["public", "internal", "confidential", "financial", "pii", "restricted"]],
      ["access_level", "Access Level", "select", ["read", "write", "admin"]],
      ["approval", "Approval Present", "select", ["false", "true"]],
    ],
  },
  onboarding: {
    title: "Onboarding Review",
    help: "Recommend role and access setup for a new user.",
    sample: {
      user_id: "u-456",
      employment_type: "employee",
      role: "engineer",
      requested_role: "engineer",
      data_sensitivity: "internal",
    },
    fields: [
      ["user_id", "User ID", "text"],
      ["employment_type", "Employment Type", "select", ["employee", "contractor", "intern"]],
      ["role", "Role", "select", ["engineer", "finance", "hr", "sales", "manager"]],
      ["requested_role", "Requested Role", "select", ["engineer", "finance", "hr", "sales", "manager"]],
      ["data_sensitivity", "Data Sensitivity", "select", ["public", "internal", "confidential", "restricted"]],
    ],
  },
  decision: {
    title: "Decision Support",
    help: "Run a general policy-aware recommendation.",
    sample: {
      decision_type: "launch_review",
      role: "manager",
      system: "production",
      data_sensitivity: "confidential",
      approval: true,
    },
    fields: [
      ["decision_type", "Decision Type", "text"],
      ["role", "Role", "select", ["employee", "manager", "executive", "admin"]],
      ["system", "System", "select", ["crm", "erp", "production", "admin_console"]],
      ["data_sensitivity", "Data Sensitivity", "select", ["public", "internal", "confidential", "restricted"]],
      ["approval", "Approval Present", "select", ["true", "false"]],
    ],
  },
  procurement: {
    title: "Procurement Review",
    help: "Assess purchase amount, vendor risk, and approval needs.",
    sample: {
      request_id: "po-123",
      vendor: "Example Vendor",
      vendor_risk: "unknown",
      amount: 50000,
      data_sensitivity: "internal",
    },
    fields: [
      ["request_id", "Request ID", "text"],
      ["vendor", "Vendor", "text"],
      ["vendor_risk", "Vendor Risk", "select", ["low", "medium", "high", "unknown"]],
      ["amount", "Amount", "number"],
      ["data_sensitivity", "Data Sensitivity", "select", ["public", "internal", "confidential", "restricted"]],
    ],
  },
  incident: {
    title: "Incident Triage",
    help: "Evaluate incident severity and recommended response posture.",
    sample: {
      incident_id: "inc-789",
      severity: "critical",
      system: "production",
      data_sensitivity: "restricted",
    },
    fields: [
      ["incident_id", "Incident ID", "text"],
      ["severity", "Severity", "select", ["low", "medium", "high", "critical"]],
      ["system", "System", "select", ["email", "security_monitoring", "production", "admin_console"]],
      ["data_sensitivity", "Data Sensitivity", "select", ["public", "internal", "confidential", "restricted", "pii"]],
    ],
  },
};

let activeAgent = "access";

const $ = (selector) => document.querySelector(selector);
const formFields = $("#formFields");
const apiBaseInput = $("#apiBase");
const toast = $("#toast");

function apiBase() {
  const value = apiBaseInput.value.trim().replace(/\/$/, "");
  return value || "http://127.0.0.1:8000";
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.remove("hidden");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.add("hidden"), 3600);
}

function fieldValue(value) {
  if (value === "true") return true;
  if (value === "false") return false;
  if (value !== "" && !Number.isNaN(Number(value))) return Number(value);
  return value;
}

function renderFields(agent) {
  const workflow = workflows[agent];
  $("#workflowTitle").textContent = workflow.title;
  $("#workflowHelp").textContent = workflow.help;
  formFields.innerHTML = "";

  workflow.fields.forEach(([name, label, type, options]) => {
    const wrapper = document.createElement("label");
    wrapper.textContent = label;

    let input;
    if (type === "select") {
      input = document.createElement("select");
      options.forEach((option) => {
        const optionElement = document.createElement("option");
        optionElement.value = option;
        optionElement.textContent = option;
        input.appendChild(optionElement);
      });
    } else {
      input = document.createElement("input");
      input.type = type;
    }

    input.name = name;
    input.required = true;
    wrapper.appendChild(input);
    formFields.appendChild(wrapper);
  });

  loadSample();
}

function loadSample() {
  const sample = workflows[activeAgent].sample;
  Object.entries(sample).forEach(([key, value]) => {
    const input = formFields.querySelector(`[name="${key}"]`);
    if (input) input.value = String(value);
  });
}

function collectData() {
  const data = {};
  const formData = new FormData($("#agentForm"));
  for (const [key, value] of formData.entries()) {
    data[key] = fieldValue(value);
  }
  return data;
}

async function request(path, options = {}) {
  const response = await fetch(`${apiBase()}${path}`, {
    headers: {
      "content-type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  let body = null;
  const text = await response.text();
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = { detail: text };
    }
  }

  if (!response.ok) {
    const detail = body?.detail || `Request failed with status ${response.status}`;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return body;
}

async function checkHealth() {
  const dot = $("#healthDot");
  const text = $("#healthText");
  try {
    await request("/health", { method: "GET" });
    dot.className = "dot dot-ok";
    text.textContent = "Backend online";
  } catch {
    dot.className = "dot dot-bad";
    text.textContent = "Backend offline";
  }
}

function renderResult(body) {
  $("#resultEmpty").classList.add("hidden");
  $("#resultContent").classList.remove("hidden");
  $("#resultState").textContent = `${body.decision_id} · ${body.request_id}`;
  $("#decisionValue").textContent = body.decision;
  $("#statusValue").textContent = body.status;
  $("#riskScore").textContent = body.metrics.risk_score.toFixed(3);
  $("#confidenceScore").textContent = body.metrics.confidence.toFixed(3);
  $("#riskBar").style.width = `${body.metrics.risk_score * 100}%`;
  $("#confidenceBar").style.width = `${body.metrics.confidence * 100}%`;
  $("#insightSummary").textContent = body.insights.summary;
  $("#insightRisk").textContent = body.insights.risk;
  $("#insightReason").textContent = body.insights.reason;
  $("#insightRecommendation").textContent = body.insights.recommendation;
  $("#rawJson").textContent = JSON.stringify(body, null, 2);

  if (body.status === "pending_approval") {
    $("#approvalDecisionId").value = body.decision_id;
  }
}

function renderDecisionList(items) {
  const list = $("#decisionList");
  list.innerHTML = "";

  if (!items.length) {
    list.innerHTML = '<div class="empty-state"><p>No persisted decisions yet.</p></div>';
    return;
  }

  items.forEach((item) => {
    const row = document.createElement("article");
    row.className = "decision-item";
    row.innerHTML = `
      <header>
        <div>
          <strong>${item.id}</strong>
          <div class="decision-meta">
            <span>${item.agent}</span>
            <span>${item.decision}</span>
            <span>risk ${item.metrics.risk_score}</span>
          </div>
        </div>
        <span class="badge ${item.status}">${item.status}</span>
      </header>
      <div class="decision-meta">
        <span>${item.created_at}</span>
        <span>${item.request_id}</span>
      </div>
    `;
    row.addEventListener("click", () => {
      $("#approvalDecisionId").value = item.id;
      showToast(`Selected ${item.id}`);
    });
    list.appendChild(row);
  });
}

async function loadDecisions() {
  const body = await request("/decisions?limit=25", { method: "GET" });
  renderDecisionList(body.items || []);
}

async function loadPolicies() {
  const body = await request("/policies", { method: "GET" });
  $("#policyOutput").textContent = JSON.stringify(body, null, 2);
}

document.querySelectorAll(".agent-tab").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".agent-tab").forEach((tab) => tab.classList.remove("active"));
    button.classList.add("active");
    activeAgent = button.dataset.agent;
    renderFields(activeAgent);
  });
});

$("#sampleButton").addEventListener("click", loadSample);
$("#loadDecisionsBtn").addEventListener("click", () => loadDecisions().catch((error) => showToast(error.message)));
$("#loadPoliciesBtn").addEventListener("click", () => loadPolicies().catch((error) => showToast(error.message)));
apiBaseInput.addEventListener("change", checkHealth);

$("#agentForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = $("#runButton");
  button.disabled = true;
  button.textContent = "Running...";
  try {
    const body = await request("/run-agent", {
      method: "POST",
      body: JSON.stringify({ agent: activeAgent, data: collectData() }),
    });
    renderResult(body);
    await loadDecisions();
    showToast("Decision created");
  } catch (error) {
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.textContent = "Run Agent";
  }
});

$("#approvalForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
  try {
    const body = await request("/approvals", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    showToast(`Decision ${body.decision.status}`);
    await loadDecisions();
  } catch (error) {
    showToast(error.message);
  }
});

renderFields(activeAgent);
checkHealth();
loadDecisions().catch(() => {});
