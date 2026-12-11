/**
 * API Client for Retail Sales & Customer Intelligence Backend
 */
const API = (() => {
  function buildQuery(params) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val === null || val === undefined || val === "") return;
      if (Array.isArray(val)) {
        val.forEach((item) => {
          if (item !== null && item !== undefined && item !== "") {
            qs.append(key, item);
          }
        });
      } else {
        qs.append(key, String(val));
      }
    });
    const str = qs.toString();
    return str ? `?${str}` : "";
  }

  async function getJSON(endpoint, params = {}) {
    const url = `${endpoint}${buildQuery(params)}`;
    const response = await fetch(url, { headers: { Accept: "application/json" } });
    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try {
        const err = await response.json();
        if (err && err.detail) detail = err.detail;
      } catch (_) {
        // ignore JSON parse error
      }
      throw new Error(detail);
    }
    return response.json();
  }

  return {
    getHealth: () => getJSON("/api/health"),
    getMetadata: () => getJSON("/api/metadata"),
    getMonitoring: (filters) => getJSON("/api/monitoring", filters),
    getAnalysis: (filters) => getJSON("/api/analysis", filters),
    getTransactions: (params) => getJSON("/api/transactions", params),
  };
})();
