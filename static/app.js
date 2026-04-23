(function () {
  const data = window.analysisData;
  if (!data) return;

  const monthFilter = document.getElementById("month-filter");
  const categoryFilter = document.getElementById("category-filter");

  const monthlyCtx = document.getElementById("monthlyChart");
  const categoryCtx = document.getElementById("categoryChart");

  let monthlyChart;
  let categoryChart;

  const numberFmt = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });

  function filterRecords() {
    const monthValue = monthFilter.value;
    const categoryValue = categoryFilter.value;

    return data.records.filter((r) => {
      const monthOk = monthValue === "all" || r.month === monthValue;
      const categoryOk = categoryValue === "all" || r.category === categoryValue;
      return monthOk && categoryOk;
    });
  }

  function updateKpis(records) {
    const revenue = records.reduce((sum, row) => sum + Number(row.revenue || 0), 0);
    const orders = new Set(records.map((r) => r.order_id)).size;
    const customers = new Set(records.map((r) => r.customer_id)).size;

    document.getElementById("kpi-revenue").textContent = numberFmt.format(revenue);
    document.getElementById("kpi-orders").textContent = orders;
    document.getElementById("kpi-customers").textContent = customers;
  }

  function aggregate(records, key) {
    const buckets = {};
    records.forEach((r) => {
      const k = r[key];
      buckets[k] = (buckets[k] || 0) + Number(r.revenue || 0);
    });
    return Object.entries(buckets)
      .map(([label, value]) => ({ label, value }))
      .sort((a, b) => String(a.label).localeCompare(String(b.label)));
  }

  function renderCharts(records) {
    const monthData = aggregate(records, "month");
    const categoryData = aggregate(records, "category");

    if (monthlyChart) monthlyChart.destroy();
    if (categoryChart) categoryChart.destroy();

    monthlyChart = new Chart(monthlyCtx, {
      type: "line",
      data: {
        labels: monthData.map((d) => d.label),
        datasets: [{
          label: "Revenue by Month",
          data: monthData.map((d) => d.value),
          borderColor: "#2563eb",
          fill: false
        }]
      }
    });

    categoryChart = new Chart(categoryCtx, {
      type: "bar",
      data: {
        labels: categoryData.map((d) => d.label),
        datasets: [{
          label: "Revenue by Category",
          data: categoryData.map((d) => d.value),
          backgroundColor: "#10b981"
        }]
      }
    });
  }

  function refresh() {
    const records = filterRecords();
    updateKpis(records);
    renderCharts(records);
  }

  monthFilter.addEventListener("change", refresh);
  categoryFilter.addEventListener("change", refresh);

  refresh();
})();
