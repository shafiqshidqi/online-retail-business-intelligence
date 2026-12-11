/**
 * Main Application Controller for Retail Sales & Customer Intelligence Web App
 */
(() => {
  let currentView = "monitoring";

  const VIEW_META = {
    monitoring: {
      title: "Executive Monitoring",
      subtitle: "High-level commercial performance, net revenue trajectory, and top contributors (GBP £).",
    },
    analysis: {
      title: "Business Intelligence Analysis",
      subtitle: "Sales trends, product velocity, geographic AOV, and RFM customer segmentation.",
    },
    management: {
      title: "Transaction Management",
      subtitle: "Server-side paginated invoice line items from the SQLite Star Schema Data Warehouse.",
    },
  };

  function fmtGBP(num) {
    const val = Number(num || 0);
    return `£${val.toLocaleString("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function fmtInt(num) {
    return Number(num || 0).toLocaleString("en-GB");
  }

  function setLoading(isLoading) {
    document.getElementById("global-loading").classList.toggle("hidden", !isLoading);
  }

  function setError(msg) {
    const el = document.getElementById("global-error");
    if (!msg) {
      el.classList.add("hidden");
      el.textContent = "";
    } else {
      el.textContent = `Error: ${msg}`;
      el.classList.remove("hidden");
    }
  }

  function setApiStatus(ok, text) {
    const dot = document.getElementById("api-status-dot");
    const label = document.getElementById("api-status-text");
    dot.classList.remove("connected", "error");
    dot.classList.add(ok ? "connected" : "error");
    label.textContent = text;
  }

  async function loadMonitoring() {
    setLoading(true);
    setError(null);
    try {
      const data = await API.getMonitoring(Filters.getGlobalParams());
      const k = data.kpis;
      document.getElementById("kpi-net-revenue").textContent = fmtGBP(k.net_revenue);
      document.getElementById("kpi-net-sub").textContent = `Gross: ${fmtGBP(k.gross_sales)} | Cancels: ${fmtGBP(k.cancellations)} (${k.cancellation_rate_pct}%)`;
      document.getElementById("kpi-total-orders").textContent = fmtInt(k.total_orders);
      document.getElementById("kpi-unique-customers").textContent = fmtInt(k.unique_customers);
      document.getElementById("kpi-aov").textContent = fmtGBP(k.net_aov);
      document.getElementById("kpi-aov-sub").textContent = `Gross AOV: ${fmtGBP(k.gross_aov)}`;

      Charts.renderMonitoringTrend(data.monthly_trend);

      const prodLabels = data.top_products.map((p) => `${p.stock_code} | ${p.description.slice(0, 22)}`);
      const prodVals = data.top_products.map((p) => p.net_revenue);
      Charts.renderHorizontalBar("chart-monitoring-products", prodLabels, prodVals, "£", "#315B78");

      const geoLabels = data.top_countries.map((g) => g.country);
      const geoVals = data.top_countries.map((g) => g.net_revenue);
      Charts.renderHorizontalBar("chart-monitoring-countries", geoLabels, geoVals, "£", "#4E7794");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadAnalysis() {
    setLoading(true);
    setError(null);
    try {
      const data = await API.getAnalysis(Filters.getAnalysisParams());
      Charts.renderYoYSales(data.sales_by_month);

      // Annual Sales Table
      const annualBody = document.querySelector("#table-annual-sales tbody");
      annualBody.innerHTML = data.sales_by_year
        .map(
          (r) => `<tr>
          <td>${r.year}</td>
          <td class="num">${fmtGBP(r.gross_sales)}</td>
          <td class="num">${fmtGBP(r.cancellations)}</td>
          <td class="num"><strong>${fmtGBP(r.net_revenue)}</strong></td>
          <td class="num">${fmtInt(r.orders)}</td>
          <td class="num">${fmtGBP(r.aov)}</td>
          <td class="num">${r.revenue_share_pct}%</td>
        </tr>`
        )
        .join("");

      // Product Analysis
      const qtyLabels = data.top_products_quantity.map((p) => `${p.stock_code} | ${p.description.slice(0, 22)}`);
      const qtyVals = data.top_products_quantity.map((p) => p.units_sold);
      Charts.renderHorizontalBar("chart-analysis-prod-qty", qtyLabels, qtyVals, "", "#315B78");
      Charts.renderProductScatter(data.top_products_revenue);

      // Geographic Analysis
      Charts.renderGeoScatter(data.geography);
      const geoBody = document.querySelector("#table-geo-breakdown tbody");
      geoBody.innerHTML = data.geography
        .slice(0, 12)
        .map(
          (g) => `<tr>
          <td>${g.country}</td>
          <td class="num">${fmtGBP(g.net_revenue)}</td>
          <td class="num">${fmtInt(g.orders)}</td>
          <td class="num">${fmtInt(g.unique_customers)}</td>
          <td class="num">${fmtGBP(g.aov)}</td>
          <td class="num">${g.revenue_share_pct}%</td>
        </tr>`
        )
        .join("");

      // Customer Intelligence (RFM + K-Means)
      const ci = data.customer_intelligence;
      Charts.renderRfmRevenue(ci.segment_summary);
      Charts.renderRfmFrequency(ci.frequency_distribution);

      const rfmBody = document.querySelector("#table-rfm-summary tbody");
      rfmBody.innerHTML = ci.segment_summary
        .map(
          (s) => `<tr>
          <td><strong>${s.Segment}</strong></td>
          <td class="num">${fmtInt(s.Customers)}</td>
          <td class="num">${Number(s.Customer_Share_Pct).toFixed(2)}%</td>
          <td class="num">${Number(s.Avg_Recency_Days).toFixed(1)}d</td>
          <td class="num">${Number(s.Avg_Frequency).toFixed(2)}</td>
          <td class="num">${fmtGBP(s.Avg_Monetary_GBP)}</td>
          <td class="num"><strong>${fmtGBP(s.Total_Net_Revenue_GBP)}</strong></td>
          <td class="num">${Number(s.Revenue_Share_Pct).toFixed(2)}%</td>
        </tr>`
        )
        .join("");

      const kmBody = document.querySelector("#table-kmeans-eval tbody");
      kmBody.innerHTML = ci.kmeans_evaluation
        .map(
          (k) => `<tr>
          <td>k = ${k.k}</td>
          <td class="num">${Number(k.silhouette_score).toFixed(4)}</td>
          <td class="num">${Number(k.davies_bouldin_index).toFixed(4)}</td>
        </tr>`
        )
        .join("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadManagement() {
    setLoading(true);
    setError(null);
    try {
      const data = await API.getTransactions(Filters.getTransactionParams());
      const tbody = document.querySelector("#table-transactions tbody");
      const emptyEl = document.getElementById("mgmt-empty");

      document.getElementById("mgmt-total-count").textContent = `${fmtInt(data.total_count)} matching records`;
      document.getElementById("mgmt-page-info").textContent = `Page ${data.page} of ${data.total_pages}`;
      document.getElementById("btn-prev-page").disabled = data.page <= 1;
      document.getElementById("btn-next-page").disabled = data.page >= data.total_pages;

      if (!data.rows || data.rows.length === 0) {
        tbody.innerHTML = "";
        emptyEl.classList.remove("hidden");
        return;
      }
      emptyEl.classList.add("hidden");

      tbody.innerHTML = data.rows
        .map((r) => {
          const statusCls =
            r.transaction_status === "SALE"
              ? "status-text-sale"
              : r.transaction_status === "CANCELLATION"
              ? "status-text-cancel"
              : "status-text-other";
          const cust = r.customer_id !== null ? r.customer_id : "Unidentified";
          return `<tr>
            <td>${r.invoice}</td>
            <td>${r.invoice_timestamp}</td>
            <td>${r.stock_code}</td>
            <td>${r.description}</td>
            <td>${cust}</td>
            <td>${r.country}</td>
            <td class="num">${fmtInt(r.quantity)}</td>
            <td class="num">${fmtGBP(r.unit_price)}</td>
            <td class="num">${fmtGBP(r.revenue)}</td>
            <td><span class="${statusCls}">${r.transaction_status}</span></td>
          </tr>`;
        })
        .join("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function switchView(viewName) {
    currentView = viewName;
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewName);
    });
    document.querySelectorAll(".view-section").forEach((sec) => {
      sec.classList.toggle("hidden", sec.id !== `view-${viewName}`);
    });
    document.getElementById("page-title").textContent = VIEW_META[viewName].title;
    document.getElementById("page-subtitle").textContent = VIEW_META[viewName].subtitle;

    // Close mobile sidebar if open
    document.getElementById("sidebar").classList.remove("open");

    if (viewName === "monitoring") loadMonitoring();
    else if (viewName === "analysis") loadAnalysis();
    else if (viewName === "management") loadManagement();
  }

  function refreshCurrentView() {
    Filters.readFromDOM();
    if (currentView === "monitoring") loadMonitoring();
    else if (currentView === "analysis") loadAnalysis();
    else if (currentView === "management") loadManagement();
  }

  async function init() {
    try {
      const [health, meta] = await Promise.all([API.getHealth(), API.getMetadata()]);
      setApiStatus(health.database_connected, "DW Connected");

      document.getElementById("meta-period").textContent = `${meta.min_date} to ${meta.max_date}`;
      document.getElementById("meta-refresh").textContent = meta.last_data_refresh;
      document.getElementById("meta-rows").textContent = fmtInt(meta.total_fact_rows);

      Filters.setDefaults(meta.min_date, meta.max_date);

      const countrySelect = document.getElementById("filter-country");
      meta.countries.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        countrySelect.appendChild(opt);
      });

      const segSelect = document.getElementById("filter-segment");
      meta.rfm_segments.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = s;
        opt.textContent = s;
        segSelect.appendChild(opt);
      });

      const statusSelect = document.getElementById("mgmt-status");
      statusSelect.innerHTML = "";
      meta.transaction_statuses.forEach((st) => {
        const opt = document.createElement("option");
        opt.value = st;
        opt.textContent = st;
        statusSelect.appendChild(opt);
      });

      // Wire events
      document.querySelectorAll(".nav-item").forEach((btn) => {
        btn.addEventListener("click", () => switchView(btn.dataset.view));
      });

      document.getElementById("sidebar-toggle").addEventListener("click", () => {
        document.getElementById("sidebar").classList.toggle("open");
      });

      document.getElementById("btn-apply-filters").addEventListener("click", () => {
        Filters.state.page = 1;
        refreshCurrentView();
      });

      document.getElementById("btn-reset-filters").addEventListener("click", () => {
        Filters.reset();
        refreshCurrentView();
      });

      document.getElementById("filter-segment").addEventListener("change", () => {
        Filters.readFromDOM();
        if (currentView === "analysis") loadAnalysis();
      });

      // Management controls
      let searchTimer = null;
      document.getElementById("mgmt-search").addEventListener("input", (e) => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => {
          Filters.state.search = e.target.value.trim();
          Filters.state.page = 1;
          loadManagement();
        }, 300);
      });

      document.getElementById("mgmt-status").addEventListener("change", (e) => {
        Filters.state.status = e.target.value;
        Filters.state.page = 1;
        loadManagement();
      });

      document.getElementById("mgmt-page-size").addEventListener("change", (e) => {
        Filters.state.page_size = Number(e.target.value);
        Filters.state.page = 1;
        loadManagement();
      });

      document.getElementById("btn-prev-page").addEventListener("click", () => {
        if (Filters.state.page > 1) {
          Filters.state.page -= 1;
          loadManagement();
        }
      });

      document.getElementById("btn-next-page").addEventListener("click", () => {
        Filters.state.page += 1;
        loadManagement();
      });

      document.querySelectorAll("#table-transactions th[data-sort]").forEach((th) => {
        th.addEventListener("click", () => {
          const col = th.dataset.sort;
          if (Filters.state.sort_by === col) {
            Filters.state.sort_dir = Filters.state.sort_dir === "desc" ? "asc" : "desc";
          } else {
            Filters.state.sort_by = col;
            Filters.state.sort_dir = "desc";
          }
          Filters.state.page = 1;
          loadManagement();
        });
      });

      // Initial render (supports ?view=monitoring|analysis|management and &focus=customer-intelligence)
      const urlParams = new URLSearchParams(window.location.search);
      const initialView = urlParams.get("view");
      const focusSection = urlParams.get("focus");
      if (initialView && VIEW_META[initialView]) {
        await switchView(initialView);
        if (focusSection === "customer-intelligence") {
          const target = document.getElementById("section-customer-intelligence");
          if (target) target.scrollIntoView({ behavior: "instant", block: "start" });
        }
      } else {
        await loadMonitoring();
      }
    } catch (err) {
      setApiStatus(false, "API Disconnected");
      setError(`Failed to initialize dashboard: ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
