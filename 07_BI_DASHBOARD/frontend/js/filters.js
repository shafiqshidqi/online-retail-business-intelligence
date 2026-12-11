/**
 * Filter & State Management
 */
const Filters = (() => {
  const state = {
    defaultMinDate: "",
    defaultMaxDate: "",
    start_date: "",
    end_date: "",
    countries: [],
    product_kw: "",
    exclude_non_product: false,
    segments: [],
    // Management table state
    search: "",
    status: "ALL",
    sort_by: "invoice_timestamp",
    sort_dir: "desc",
    page: 1,
    page_size: 25,
  };

  function setDefaults(minDate, maxDate) {
    state.defaultMinDate = minDate;
    state.defaultMaxDate = maxDate;
    state.start_date = minDate;
    state.end_date = maxDate;
    document.getElementById("filter-start-date").value = minDate;
    document.getElementById("filter-end-date").value = maxDate;
  }

  function readFromDOM() {
    state.start_date = document.getElementById("filter-start-date").value || state.defaultMinDate;
    state.end_date = document.getElementById("filter-end-date").value || state.defaultMaxDate;
    const countryVal = document.getElementById("filter-country").value;
    state.countries = countryVal ? [countryVal] : [];
    state.product_kw = document.getElementById("filter-product").value.trim();
    state.exclude_non_product = document.getElementById("filter-exclude-nonprod").checked;
    const segVal = document.getElementById("filter-segment").value;
    state.segments = segVal ? [segVal] : [];
  }

  function reset() {
    document.getElementById("filter-start-date").value = state.defaultMinDate;
    document.getElementById("filter-end-date").value = state.defaultMaxDate;
    document.getElementById("filter-country").value = "";
    document.getElementById("filter-product").value = "";
    document.getElementById("filter-exclude-nonprod").checked = false;
    document.getElementById("filter-segment").value = "";
    state.page = 1;
    readFromDOM();
  }

  function getGlobalParams() {
    return {
      start_date: state.start_date,
      end_date: state.end_date,
      countries: state.countries,
      product_kw: state.product_kw,
      exclude_non_product: state.exclude_non_product,
    };
  }

  function getAnalysisParams() {
    return {
      ...getGlobalParams(),
      segments: state.segments,
    };
  }

  function getTransactionParams() {
    return {
      ...getGlobalParams(),
      status: state.status,
      search: state.search,
      sort_by: state.sort_by,
      sort_dir: state.sort_dir,
      page: state.page,
      page_size: state.page_size,
    };
  }

  return { state, setDefaults, readFromDOM, reset, getGlobalParams, getAnalysisParams, getTransactionParams };
})();
