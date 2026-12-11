/**
 * Editorial Enterprise BI Charts (Plotly.js + Stephen Few Principles)
 */
const Charts = (() => {
  const PALETTE = {
    accent: "#315B78",
    accentDark: "#203F54",
    accentMuted: "#6F8FA6",
    text: "#20252B",
    secondary: "#697386",
    grid: "#EDF0F3",
    positive: "#39785B",
    warning: "#C58A38",
    critical: "#B94A48",
  };

  const BASE_LAYOUT = {
    font: { family: "Inter, -apple-system, BlinkMacSystemFont, sans-serif", size: 12, color: PALETTE.text },
    paper_bgcolor: "#FFFFFF",
    plot_bgcolor: "#FFFFFF",
    margin: { l: 54, r: 20, t: 16, b: 46 },
    hovermode: "closest",
    xaxis: { gridcolor: PALETTE.grid, zeroline: false, linecolor: "#E5E7EB" },
    yaxis: { gridcolor: PALETTE.grid, zeroline: false, linecolor: "#E5E7EB" },
  };

  const CONFIG = { responsive: true, displayModeBar: false };

  function renderEmpty(elId, message = "No data available for selected filters.") {
    const el = document.getElementById(elId);
    if (!el) return;
    if (window.Plotly) Plotly.purge(el);
    el.innerHTML = `<div class="state-banner">${message}</div>`;
  }

  function renderMonitoringTrend(rows) {
    if (!rows || rows.length === 0) return renderEmpty("chart-monitoring-trend");
    const el = document.getElementById("chart-monitoring-trend");
    el.innerHTML = "";
    const x = rows.map((r) => r.year_month);
    const net = rows.map((r) => r.net_revenue);
    const cancels = rows.map((r) => r.cancellations);

    Plotly.newPlot(
      el,
      [
        {
          x,
          y: net,
          type: "scatter",
          mode: "lines+markers",
          name: "Net Revenue (£)",
          line: { color: PALETTE.accent, width: 2.4 },
          marker: { size: 5, color: PALETTE.accent },
          hovertemplate: "%{x}<br>Net Revenue: £%{y:,.2f}<extra></extra>",
        },
        {
          x,
          y: cancels,
          type: "scatter",
          mode: "lines+markers",
          name: "Cancellations (£)",
          line: { color: PALETTE.critical, width: 1.6, dash: "dot" },
          marker: { size: 4, color: PALETTE.critical },
          hovertemplate: "%{x}<br>Cancellations: £%{y:,.2f}<extra></extra>",
        },
      ],
      {
        ...BASE_LAYOUT,
        height: 330,
        legend: { orientation: "h", y: 1.12, x: 0 },
        yaxis: { ...BASE_LAYOUT.yaxis, tickprefix: "£", separatetousands: true },
        xaxis: { ...BASE_LAYOUT.xaxis, tickangle: -35 },
      },
      CONFIG
    );
  }

  function renderHorizontalBar(elId, labels, values, valuePrefix = "£", color = PALETTE.accent) {
    if (!labels || labels.length === 0) return renderEmpty(elId);
    const el = document.getElementById(elId);
    el.innerHTML = "";
    const revLabels = [...labels].reverse();
    const revVals = [...values].reverse();

    Plotly.newPlot(
      el,
      [
        {
          x: revVals,
          y: revLabels,
          type: "bar",
          orientation: "h",
          marker: { color },
          hovertemplate: `%{y}<br>${valuePrefix}%{x:,.2f}<extra></extra>`,
        },
      ],
      {
        ...BASE_LAYOUT,
        height: 350,
        margin: { l: 185, r: 20, t: 10, b: 40 },
        xaxis: { ...BASE_LAYOUT.xaxis, tickprefix: valuePrefix },
        yaxis: { ...BASE_LAYOUT.yaxis, automargin: true },
      },
      CONFIG
    );
  }

  function renderYoYSales(rows) {
    if (!rows || rows.length === 0) return renderEmpty("chart-analysis-yoy");
    const el = document.getElementById("chart-analysis-yoy");
    el.innerHTML = "";
    const years = [...new Set(rows.map((r) => r.year))];
    const yearColors = { 2009: PALETTE.secondary, 2010: PALETTE.accentMuted, 2011: PALETTE.accent };
    const traces = years.map((yr) => {
      const sub = rows.filter((r) => r.year === yr);
      return {
        x: sub.map((r) => r.month),
        y: sub.map((r) => r.net_revenue),
        type: "scatter",
        mode: "lines+markers",
        name: String(yr),
        line: { color: yearColors[yr] || PALETTE.accent, width: 2 },
        hovertemplate: `${yr} - Month %{x}<br>Net Revenue: £%{y:,.2f}<extra></extra>`,
      };
    });

    Plotly.newPlot(
      el,
      traces,
      {
        ...BASE_LAYOUT,
        height: 330,
        legend: { orientation: "h", y: 1.12, x: 0 },
        xaxis: { ...BASE_LAYOUT.xaxis, dtick: 1, title: "Month" },
        yaxis: { ...BASE_LAYOUT.yaxis, tickprefix: "£" },
      },
      CONFIG
    );
  }

  function renderProductScatter(rows) {
    if (!rows || rows.length === 0) return renderEmpty("chart-analysis-prod-scatter");
    const el = document.getElementById("chart-analysis-prod-scatter");
    el.innerHTML = "";
    const valid = rows.filter((r) => r.unique_invoices > 0);
    if (valid.length === 0) return renderEmpty("chart-analysis-prod-scatter");

    Plotly.newPlot(
      el,
      [
        {
          x: valid.map((r) => r.units_sold),
          y: valid.map((r) => r.net_revenue),
          text: valid.map((r) => `${r.stock_code} — ${r.description}`),
          type: "scatter",
          mode: "markers",
          marker: {
            size: valid.map((r) => Math.max(8, Math.min(28, Math.sqrt(r.unique_invoices) * 0.4))),
            color: PALETTE.accent,
            opacity: 0.8,
          },
          hovertemplate: "%{text}<br>Units: %{x:,}<br>Net Revenue: £%{y:,.2f}<extra></extra>",
        },
      ],
      {
        ...BASE_LAYOUT,
        height: 350,
        xaxis: { ...BASE_LAYOUT.xaxis, title: "Units Sold" },
        yaxis: { ...BASE_LAYOUT.yaxis, title: "Net Revenue (£)", tickprefix: "£" },
      },
      CONFIG
    );
  }

  function renderGeoScatter(rows) {
    if (!rows || rows.length === 0) return renderEmpty("chart-analysis-geo-scatter");
    const valid = rows.filter((r) => r.orders > 0 && r.net_revenue > 0);
    if (valid.length === 0) return renderEmpty("chart-analysis-geo-scatter");
    const el = document.getElementById("chart-analysis-geo-scatter");
    el.innerHTML = "";

    Plotly.newPlot(
      el,
      [
        {
          x: valid.map((r) => r.orders),
          y: valid.map((r) => r.aov),
          text: valid.map((r) => r.country),
          type: "scatter",
          mode: "markers",
          marker: {
            size: valid.map((r) => Math.max(8, Math.min(34, Math.sqrt(r.net_revenue) * 0.008))),
            color: PALETTE.accent,
            opacity: 0.8,
          },
          hovertemplate: "%{text}<br>Orders: %{x:,}<br>Net AOV: £%{y:,.2f}<extra></extra>",
        },
      ],
      {
        ...BASE_LAYOUT,
        height: 350,
        xaxis: { ...BASE_LAYOUT.xaxis, type: "log", title: "Total Orders (Log)" },
        yaxis: { ...BASE_LAYOUT.yaxis, title: "Net AOV (£)", tickprefix: "£" },
      },
      CONFIG
    );
  }

  function renderRfmRevenue(summaryRows) {
    if (!summaryRows || summaryRows.length === 0) return renderEmpty("chart-rfm-revenue");
    const el = document.getElementById("chart-rfm-revenue");
    el.innerHTML = "";
    const sorted = [...summaryRows].sort((a, b) => a.Total_Net_Revenue_GBP - b.Total_Net_Revenue_GBP);
    const segColors = {
      Champions: PALETTE.accentDark,
      "Loyal Customers": PALETTE.accent,
      "Potential Loyalists": PALETTE.accentMuted,
      "Recent Customers": "#8FA7B8",
      Others: PALETTE.secondary,
      "At Risk": PALETTE.warning,
      Hibernating: PALETTE.critical,
    };

    Plotly.newPlot(
      el,
      [
        {
          x: sorted.map((r) => r.Total_Net_Revenue_GBP),
          y: sorted.map((r) => r.Segment),
          type: "bar",
          orientation: "h",
          marker: { color: sorted.map((r) => segColors[r.Segment] || PALETTE.accent) },
          hovertemplate: "%{y}<br>Net Revenue: £%{x:,.2f}<extra></extra>",
        },
      ],
      {
        ...BASE_LAYOUT,
        height: 330,
        margin: { l: 135, r: 20, t: 10, b: 40 },
        xaxis: { ...BASE_LAYOUT.xaxis, tickprefix: "£" },
      },
      CONFIG
    );
  }

  function renderRfmFrequency(freqRows) {
    if (!freqRows || freqRows.length === 0) return renderEmpty("chart-rfm-frequency");
    const el = document.getElementById("chart-rfm-frequency");
    el.innerHTML = "";

    Plotly.newPlot(
      el,
      [
        {
          x: freqRows.map((r) => Number(r.frequency)),
          y: freqRows.map((r) => Number(r.customers)),
          type: "bar",
          marker: { color: PALETTE.accent },
          hovertemplate: "Orders: %{x}<br>Customers: %{y:,}<extra></extra>",
        },
      ],
      {
        ...BASE_LAYOUT,
        height: 330,
        xaxis: { ...BASE_LAYOUT.xaxis, type: "linear", title: "Valid SALE Invoices (Capped at 30)" },
        yaxis: { ...BASE_LAYOUT.yaxis, type: "linear", title: "Customers" },
      },
      CONFIG
    );
  }

  return {
    renderMonitoringTrend,
    renderHorizontalBar,
    renderYoYSales,
    renderProductScatter,
    renderGeoScatter,
    renderRfmRevenue,
    renderRfmFrequency,
  };
})();
