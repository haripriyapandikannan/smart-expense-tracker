/**
 * Dashboard Chart.js Visualizations and dynamic data loading
 */

let categoryChartInstance = null;
let incomeExpenseChartInstance = null;
let trendChartInstance = null;

// Palette for Category Doughnut Chart
const CHART_PALETTE = [
    '#2563eb', // Blue
    '#10b981', // Emerald
    '#f59e0b', // Amber
    '#ef4444', // Rose
    '#8b5cf6', // Violet
    '#06b6d4', // Cyan
    '#ec4899', // Pink
    '#f97316', // Orange
    '#64748b', // Slate
    '#14b8a6'  // Teal
];

function initDashboardCharts(data) {
    // 1. Category Expense Distribution (Doughnut)
    const categoryCtx = document.getElementById('categoryDoughnutChart');
    if (categoryCtx) {
        if (categoryChartInstance) categoryChartInstance.destroy();

        const catData = data.category_distribution;
        if (catData.has_data && catData.values.length > 0) {
            document.getElementById('categoryChartEmptyState')?.classList.add('d-none');
            categoryCtx.classList.remove('d-none');

            categoryChartInstance = new Chart(categoryCtx, {
                type: 'doughnut',
                data: {
                    labels: catData.labels,
                    datasets: [{
                        data: catData.values,
                        backgroundColor: CHART_PALETTE.slice(0, catData.labels.length),
                        borderWidth: 2,
                        borderColor: '#ffffff',
                        hoverOffset: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                boxWidth: 12,
                                padding: 14,
                                font: { size: 11 }
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    const val = context.raw || 0;
                                    const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                    const pct = total > 0 ? ((val / total) * 100).toFixed(1) : 0;
                                    return ` ${context.label}: ${formatINR(val)} (${pct}%)`;
                                }
                            }
                        }
                    },
                    cutout: '68%'
                }
            });
        } else {
            categoryCtx.classList.add('d-none');
            document.getElementById('categoryChartEmptyState')?.classList.remove('d-none');
        }
    }

    // 2. Monthly Income vs Expenses (Bar Chart)
    const incExpCtx = document.getElementById('incomeExpenseBarChart');
    if (incExpCtx) {
        if (incomeExpenseChartInstance) incomeExpenseChartInstance.destroy();

        const inc = data.summary.total_income;
        const exp = data.summary.total_expenses;

        incomeExpenseChartInstance = new Chart(incExpCtx, {
            type: 'bar',
            data: {
                labels: ['Income', 'Expenses'],
                datasets: [{
                    label: 'Amount (INR)',
                    data: [inc, exp],
                    backgroundColor: ['#10b981', '#ef4444'],
                    borderRadius: 8,
                    barThickness: 42
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => ` ${formatINR(ctx.raw)}`
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: (v) => formatINR(v, false)
                        },
                        grid: { color: '#f1f5f9' }
                    },
                    x: { grid: { display: false } }
                }
            }
        });
    }

    // 3. Six-Month Trend (Line Chart)
    const trendCtx = document.getElementById('sixMonthTrendChart');
    if (trendCtx) {
        if (trendChartInstance) trendChartInstance.destroy();

        const trend = data.six_month_trend;

        trendChartInstance = new Chart(trendCtx, {
            type: 'line',
            data: {
                labels: trend.labels,
                datasets: [
                    {
                        label: 'Income',
                        data: trend.income,
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.08)',
                        tension: 0.35,
                        fill: true,
                        pointRadius: 4,
                        pointHoverRadius: 6
                    },
                    {
                        label: 'Expenses',
                        data: trend.expenses,
                        borderColor: '#ef4444',
                        backgroundColor: 'rgba(239, 68, 68, 0.08)',
                        tension: 0.35,
                        fill: true,
                        pointRadius: 4,
                        pointHoverRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { boxWidth: 12, padding: 12 }
                    },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => ` ${ctx.dataset.label}: ${formatINR(ctx.raw)}`
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: (v) => formatINR(v, false)
                        },
                        grid: { color: '#f1f5f9' }
                    },
                    x: { grid: { display: false } }
                }
            }
        });
    }
}

document.addEventListener('DOMContentLoaded', () => {
    // Read selected month/year from query params or window globals
    const urlParams = new URLSearchParams(window.location.search);
    const month = urlParams.get('month') || window.DASHBOARD_MONTH;
    const year = urlParams.get('year') || window.DASHBOARD_YEAR;

    if (month && year) {
        fetch(`/dashboard/api/data?month=${month}&year=${year}`)
            .then(res => res.json())
            .then(res => {
                if (res.success) {
                    initDashboardCharts(res);
                }
            })
            .catch(err => console.error('Dashboard load failed:', err));
    }
});
