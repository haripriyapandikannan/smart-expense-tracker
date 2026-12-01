/**
 * Spending Analytics & Forecast Visualizations
 */

let analyticsCategoryChart = null;
let analyticsTrendChart = null;
let analyticsComparisonChart = null;
let analyticsPaymentChart = null;

const PALETTE = [
    '#2563eb', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
    '#06b6d4', '#ec4899', '#f97316', '#64748b', '#14b8a6'
];

function initAnalyticsCharts(data) {
    const analytics = data.analytics;

    // 1. Category Distribution Doughnut
    const catCanvas = document.getElementById('analyticsCategoryChart');
    if (catCanvas) {
        if (analyticsCategoryChart) analyticsCategoryChart.destroy();
        const dist = analytics.category_distribution;

        if (dist.has_data && dist.values.length > 0) {
            analyticsCategoryChart = new Chart(catCanvas, {
                type: 'doughnut',
                data: {
                    labels: dist.labels,
                    datasets: [{
                        data: dist.values,
                        backgroundColor: PALETTE.slice(0, dist.labels.length),
                        borderWidth: 2,
                        borderColor: '#ffffff',
                        hoverOffset: 6
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'right', labels: { boxWidth: 12, padding: 12, font: { size: 11 } } },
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
                    cutout: '65%'
                }
            });
        }
    }

    // 2. Six-Month Trend Line Chart
    const trendCanvas = document.getElementById('analyticsTrendChart');
    if (trendCanvas) {
        if (analyticsTrendChart) analyticsTrendChart.destroy();
        const trend = analytics.six_month_trend;

        analyticsTrendChart = new Chart(trendCanvas, {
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
                        pointRadius: 4
                    },
                    {
                        label: 'Expenses',
                        data: trend.expenses,
                        borderColor: '#ef4444',
                        backgroundColor: 'rgba(239, 68, 68, 0.08)',
                        tension: 0.35,
                        fill: true,
                        pointRadius: 4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'top', labels: { boxWidth: 12, padding: 12 } },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => ` ${ctx.dataset.label}: ${formatINR(ctx.raw)}`
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { callback: (v) => formatINR(v, false) },
                        grid: { color: '#f1f5f9' }
                    },
                    x: { grid: { display: false } }
                }
            }
        });
    }

    // 3. Category Budget vs Actual Comparison Bar
    const compCanvas = document.getElementById('analyticsComparisonChart');
    if (compCanvas && data.budget_data && data.budget_data.budgets.length > 0) {
        if (analyticsComparisonChart) analyticsComparisonChart.destroy();

        const budgets = data.budget_data.budgets;
        const labels = budgets.map(b => b.category);
        const limits = budgets.map(b => b.limit);
        const spent = budgets.map(b => b.spent);

        analyticsComparisonChart = new Chart(compCanvas, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Budget Limit',
                        data: limits,
                        backgroundColor: '#94a3b8',
                        borderRadius: 6
                    },
                    {
                        label: 'Actual Spent',
                        data: spent,
                        backgroundColor: '#ef4444',
                        borderRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'top', labels: { boxWidth: 12, padding: 12 } },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => ` ${ctx.dataset.label}: ${formatINR(ctx.raw)}`
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { callback: (v) => formatINR(v, false) },
                        grid: { color: '#f1f5f9' }
                    },
                    x: { grid: { display: false } }
                }
            }
        });
    }

    // 4. Payment Method Breakdown Chart
    const payCanvas = document.getElementById('analyticsPaymentChart');
    if (payCanvas && data.behavior && data.behavior.has_data) {
        if (analyticsPaymentChart) analyticsPaymentChart.destroy();
        analyticsPaymentChart = new Chart(payCanvas, {
            type: 'bar',
            data: {
                labels: data.behavior.payment_labels,
                datasets: [{
                    label: 'Amount Spent',
                    data: data.behavior.payment_values,
                    backgroundColor: PALETTE.slice(0, data.behavior.payment_labels.length),
                    borderRadius: 6
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: { label: (ctx) => ` ${formatINR(ctx.raw)}` }
                    }
                },
                scales: {
                    x: { beginAtZero: true, ticks: { callback: (v) => formatINR(v, false) }, grid: { color: '#f1f5f9' } },
                    y: { grid: { display: false } }
                }
            }
        });
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const urlParams = new URLSearchParams(window.location.search);
    const month = urlParams.get('month') || window.ANALYTICS_MONTH;
    const year = urlParams.get('year') || window.ANALYTICS_YEAR;

    if (month && year) {
        fetch(`/analytics/api/data?month=${month}&year=${year}`)
            .then(res => res.json())
            .then(res => {
                if (res.success) {
                    initAnalyticsCharts(res);
                }
            })
            .catch(err => console.error('Analytics load error:', err));
    }
});
