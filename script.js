document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const fileInfo = document.getElementById('file-info');
    const filenameDisplay = document.getElementById('filename');
    const removeFileBtn = document.getElementById('remove-file');
    const analyzeBtn = document.getElementById('analyze-btn');
    const loadingSection = document.getElementById('loading');
    const resultsSection = document.getElementById('results');
    const tableBody = document.querySelector('#results-table tbody');

    let currentFile = null;
    let riskChart = null;
    let timeChart = null;

    // Drag and Drop
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            handleFile(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handleFile(e.target.files[0]);
        }
    });

    function handleFile(file) {
        if (file.type !== 'text/csv' && !file.name.endsWith('.csv')) {
            alert('Please upload a CSV file.');
            return;
        }
        currentFile = file;
        filenameDisplay.textContent = file.name;
        dropZone.classList.add('hidden');
        fileInfo.classList.remove('hidden');
        analyzeBtn.classList.remove('hidden');
    }

    removeFileBtn.addEventListener('click', () => {
        currentFile = null;
        fileInput.value = '';
        dropZone.classList.remove('hidden');
        fileInfo.classList.add('hidden');
        analyzeBtn.classList.add('hidden');
        resultsSection.classList.add('hidden');
    });

    analyzeBtn.addEventListener('click', async () => {
        if (!currentFile) return;

        loadingSection.classList.remove('hidden');
        resultsSection.classList.add('hidden');
        analyzeBtn.disabled = true;

        const formData = new FormData();
        formData.append('file', currentFile);

        try {
            const response = await fetch('/predict', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Analysis failed');
            }

            const data = await response.json();
            displayResults(data);
        } catch (error) {
            console.error(error);
            alert(error.message);
        } finally {
            loadingSection.classList.add('hidden');
            analyzeBtn.disabled = false;
        }
    });

    function displayResults(response) {
        resultsSection.classList.remove('hidden');

        // Use pre-calculated stats from backend
        document.getElementById('high-risk-count').textContent = response.stats.highRiskCount;
        document.getElementById('avg-risk-score').textContent = response.stats.avgRiskScore.toFixed(3);
        document.getElementById('total-analyzed').textContent = response.stats.totalAnalyzed;

        // Populate Table with top transactions
        tableBody.innerHTML = '';
        response.transactions.slice(0, 50).forEach(row => {
            const tr = document.createElement('tr');
            const riskClass = row.final_risk_score > 0.7 ? 'status-high' : 'status-medium';
            const riskLabel = row.final_risk_score > 0.7 ? 'High Risk' : 'Medium Risk';

            tr.innerHTML = `
                <td>#${row.Unnamed_0 || row.id || '?'}</td>
                <td>${row.trans_date_trans_time || 'N/A'}</td>
                <td>$${row.amt ? row.amt.toFixed(2) : '0.00'}</td>
                <td>${row.merchant || 'Unknown'}</td>
                <td>${row.final_risk_score.toFixed(4)}</td>
                <td><span class="status-badge ${riskClass}">${riskLabel}</span></td>
            `;
            tableBody.appendChild(tr);
        });

        // Charts - pass both transactions and distribution
        renderCharts(response.transactions, response.riskDistribution);
    }

    function renderCharts(data, riskDistribution) {
        // Risk Distribution - use pre-calculated distribution from backend
        const ctxRisk = document.getElementById('riskChart').getContext('2d');

        // Extract counts from the distribution data
        const counts = riskDistribution.map(d => d.count);
        const labels = riskDistribution.map(d => d.range);

        if (riskChart) riskChart.destroy();
        riskChart = new Chart(ctxRisk, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Transaction Count',
                    data: counts,
                    backgroundColor: 'rgba(99, 102, 241, 0.5)',
                    borderColor: '#6366f1',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    y: { beginAtZero: true, grid: { color: 'rgba(255,255,255,0.1)' } },
                    x: { grid: { display: false } }
                }
            }
        });

        // Time Distribution
        const ctxTime = document.getElementById('timeChart').getContext('2d');
        const hours = new Array(24).fill(0);
        data.forEach(d => {
            if (d.trans_hour !== undefined) {
                hours[d.trans_hour]++;
            }
        });

        if (timeChart) timeChart.destroy();
        timeChart = new Chart(ctxTime, {
            type: 'line',
            data: {
                labels: Array.from({ length: 24 }, (_, i) => `${i}:00`),
                datasets: [{
                    label: 'Anomalies',
                    data: hours,
                    borderColor: '#f59e0b',
                    backgroundColor: 'rgba(245, 158, 11, 0.1)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    y: { beginAtZero: true, grid: { color: 'rgba(255,255,255,0.1)' } },
                    x: { grid: { display: false } }
                }
            }
        });
    }
});
