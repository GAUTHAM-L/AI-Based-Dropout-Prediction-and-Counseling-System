document.addEventListener('DOMContentLoaded', function () {
    // Check if we are on the dashboard page with stats charts
    const riskChartEl = document.getElementById('riskDistributionChart');
    if (!riskChartEl) return; // Exit if not on admin dashboard page
    
    // Load Dashboard Statistics via API
    fetch('/api/dashboard-stats')
        .then(response => response.json())
        .then(data => {
            // Update Card Stats in UI
            document.getElementById('total-students-count').textContent = data.total_students;
            document.getElementById('low-risk-count').textContent = data.low_risk;
            document.getElementById('med-risk-count').textContent = data.medium_risk;
            document.getElementById('high-risk-count').textContent = data.high_risk;
            document.getElementById('counseling-count').textContent = data.requiring_counseling;
            
            // Build Chart 1: Risk Distribution (Doughnut Chart)
            new Chart(riskChartEl, {
                type: 'doughnut',
                data: {
                    labels: ['Low Risk', 'Medium Risk', 'High Risk', 'Unassessed'],
                    datasets: [{
                        data: [data.low_risk, data.medium_risk, data.high_risk, data.unassessed],
                        backgroundColor: ['#10b981', '#f59e0b', '#f43f5e', '#94a3b8'],
                        borderWidth: 2,
                        borderColor: '#ffffff'
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { position: 'bottom' }
                    },
                    cutout: '65%'
                }
            });
            
            // Build Chart 2: Department-wise Risk Distribution (Stacked Bar Chart)
            const deptCanvas = document.getElementById('deptRiskChart');
            if (deptCanvas) {
                const depts = Object.keys(data.dept_distribution);
                const lowData = [];
                const medData = [];
                const highData = [];
                
                depts.forEach(dept => {
                    lowData.push(data.dept_distribution[dept]['Low'] || 0);
                    medData.push(data.dept_distribution[dept]['Medium'] || 0);
                    highData.push(data.dept_distribution[dept]['High'] || 0);
                });
                
                new Chart(deptCanvas, {
                    type: 'bar',
                    data: {
                        labels: depts,
                        datasets: [
                            { label: 'Low Risk', data: lowData, backgroundColor: '#10b981' },
                            { label: 'Medium Risk', data: medData, backgroundColor: '#f59e0b' },
                            { label: 'High Risk', data: highData, backgroundColor: '#f43f5e' }
                        ]
                    },
                    options: {
                        responsive: true,
                        scales: {
                            x: { stacked: true },
                            y: { stacked: true }
                        },
                        plugins: {
                            legend: { position: 'bottom' }
                        }
                    }
                });
            }
            
            // Build Chart 3 & 4: Attendance vs Risk & CGPA vs Risk (Scatter Chart)
            const scatterCanvas = document.getElementById('attendanceRiskChart');
            if (scatterCanvas) {
                const scatterPoints = data.scatter_data.map(item => ({
                    x: item.attendance,
                    y: item.risk_prob,
                    label: item.name
                }));
                
                new Chart(scatterCanvas, {
                    type: 'scatter',
                    data: {
                        datasets: [{
                            label: 'Students (Attendance % vs Risk %)',
                            data: scatterPoints,
                            backgroundColor: '#2563eb',
                            pointRadius: 6,
                            pointHoverRadius: 8
                        }]
                    },
                    options: {
                        responsive: true,
                        scales: {
                            x: { title: { display: true, text: 'Overall Attendance Percentage (%)' }, min: 40, max: 100 },
                            y: { title: { display: true, text: 'Dropout Risk Probability (%)' }, min: 0, max: 100 }
                        },
                        plugins: {
                            tooltip: {
                                callbacks: {
                                    label: function(ctx) {
                                        return `${ctx.raw.label}: Attendance: ${ctx.raw.x}%, Risk: ${ctx.raw.y.toFixed(1)}%`;
                                    }
                                }
                            }
                        }
                    }
                });
            }
            
            const cgpaCanvas = document.getElementById('cgpaRiskChart');
            if (cgpaCanvas) {
                const cgpaPoints = data.scatter_data.map(item => ({
                    x: item.cgpa,
                    y: item.risk_prob,
                    label: item.name
                }));
                
                new Chart(cgpaCanvas, {
                    type: 'scatter',
                    data: {
                        datasets: [{
                            label: 'Students (CGPA vs Risk %)',
                            data: cgpaPoints,
                            backgroundColor: '#f59e0b',
                            pointRadius: 6,
                            pointHoverRadius: 8
                        }]
                    },
                    options: {
                        responsive: true,
                        scales: {
                            x: { title: { display: true, text: 'Cumulative GPA (CGPA)' }, min: 4, max: 10 },
                            y: { title: { display: true, text: 'Dropout Risk Probability (%)' }, min: 0, max: 100 }
                        },
                        plugins: {
                            tooltip: {
                                callbacks: {
                                    label: function(ctx) {
                                        return `${ctx.raw.label}: CGPA: ${ctx.raw.x.toFixed(2)}, Risk: ${ctx.raw.y.toFixed(1)}%`;
                                    }
                                }
                            }
                        }
                    }
                });
            }
            
            // Build Chart 5: Monthly Activity Trends (Line Chart)
            const trendCanvas = document.getElementById('activityTrendChart');
            if (trendCanvas) {
                new Chart(trendCanvas, {
                    type: 'line',
                    data: {
                        labels: data.trends.months,
                        datasets: [
                            {
                                label: 'Predictions Performed',
                                data: data.trends.predictions,
                                borderColor: '#2563eb',
                                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                                tension: 0.3,
                                fill: true
                            },
                            {
                                label: 'Counseling Sessions',
                                data: data.trends.counseling,
                                borderColor: '#10b981',
                                backgroundColor: 'rgba(16, 185, 129, 0.1)',
                                tension: 0.3,
                                fill: true
                            }
                        ]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: { position: 'bottom' }
                        },
                        scales: {
                            y: { ticks: { stepSize: 1 } }
                        }
                    }
                });
            }
        })
        .catch(err => {
            console.error('Error fetching dashboard stats:', err);
        });
});
