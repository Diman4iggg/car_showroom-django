(() => {
    const canvas = document.getElementById('series-chart');
    const download = document.querySelector('[data-series-download]');
    const replay = document.querySelector('[data-series-replay]');
    const error = document.querySelector('[data-series-error]');
    if (!window.Chart || !canvas.getContext('2d')) {
        error.hidden = false;
        return;
    }

    const [left, right] = JSON.parse(document.getElementById('series-points').textContent);
    const points = [...left, { x: 0, exact: null, series: null }, ...right];
    const root = document.documentElement;

    function palette() {
        return root.dataset.theme === 'dark'
            ? { paper: '#171b22', ink: '#f1f5f9', grid: '#3a4454', gap: '#2d3542', exact: '#83bbff', series: '#ffb967' }
            : { paper: '#ffffff', ink: '#273449', grid: '#dee4ee', gap: '#edf1f7', exact: '#1955ac', series: '#a74609' };
    }

    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const drawDuration = 1500;
    let progress = 1;
    let frameId;
    const dataset = (label, key, color, dash) => ({
        label,
        data: points.map(point => ({ x: point.x, y: point[key] })),
        borderColor: color,
        backgroundColor: color,
        borderDash: dash,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
        spanGaps: false,
    });

    const annotation = {
        id: 'domain-annotation',
        beforeDraw({ ctx, width, height }) {
            ctx.save();
            ctx.fillStyle = palette().paper;
            ctx.fillRect(0, 0, width, height);
            ctx.restore();
        },
        beforeDatasetsDraw({ ctx, chartArea, scales }) {
            const start = scales.x.getPixelForValue(-1);
            const end = scales.x.getPixelForValue(1);
            const colors = palette();
            ctx.save();
            ctx.fillStyle = colors.gap;
            ctx.fillRect(start, chartArea.top, end - start, chartArea.height);
            ctx.fillStyle = colors.ink;
            ctx.font = '12px sans-serif';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'top';
            ctx.fillText('[−1; 1]', (start + end) / 2, chartArea.top + 10);
            ctx.restore();
        },
    };

    const revealCurves = {
        id: 'reveal-curves',
        // Clip only the datasets so axes and annotations stay visible.
        beforeDatasetsDraw({ ctx, chartArea }) {
            ctx.save();
            ctx.beginPath();
            ctx.rect(chartArea.left, chartArea.top, chartArea.width * progress, chartArea.height);
            ctx.clip();
        },
        afterDatasetsDraw({ ctx }) {
            ctx.restore();
        },
        beforeEvent() {
            if (progress < 1) return false;
        },
    };

    const colors = palette();
    const chart = new Chart(canvas, {
        type: 'line',
        data: {
            datasets: [
                dataset('Math F(x)', 'exact', colors.exact, []),
                dataset('F(x), ряд', 'series', colors.series, [6, 4]),
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            locale: 'ru-RU',
            color: colors.ink,
            interaction: { mode: 'index', intersect: false },
            scales: {
                x: { type: 'linear', min: -5, max: 5, title: { display: true, text: 'x' }, ticks: { stepSize: 1 } },
                y: { title: { display: true, text: 'F(x)' } },
            },
            plugins: {
                title: { display: true, text: 'Точная функция и сумма ряда' },
                tooltip: { callbacks: { title: items => `x = ${items[0].label}` } },
            },
        },
        plugins: [annotation, revealCurves],
    });

    function applyTheme() {
        const colors = palette();
        chart.options.color = colors.ink;
        chart.options.plugins.title.color = colors.ink;
        chart.options.plugins.legend.labels.color = colors.ink;
        for (const axis of Object.values(chart.options.scales)) {
            axis.grid.color = colors.grid;
            axis.ticks.color = colors.ink;
            axis.title.color = colors.ink;
        }
        chart.data.datasets.forEach((line, index) => {
            line.borderColor = line.backgroundColor = index === 0 ? colors.exact : colors.series;
        });
    }

    applyTheme();
    chart.update('none');
    new MutationObserver(() => {
        applyTheme();
        chart.update('none');
    }).observe(root, { attributes: true, attributeFilter: ['data-theme'] });

    function finishDrawing() {
        cancelAnimationFrame(frameId);
        progress = 1;
        chart.draw();
    }

    function drawCurves() {
        cancelAnimationFrame(frameId);
        if (reducedMotion.matches) {
            finishDrawing();
            return;
        }

        progress = 0;
        chart.draw();
        const started = performance.now();
        function drawFrame(now) {
            progress = Math.min((now - started) / drawDuration, 1);
            chart.draw();
            if (progress < 1) frameId = requestAnimationFrame(drawFrame);
        }
        frameId = requestAnimationFrame(drawFrame);
    }

    reducedMotion.addEventListener('change', () => {
        replay.hidden = reducedMotion.matches;
        if (reducedMotion.matches) finishDrawing();
    });
    replay.addEventListener('click', drawCurves);
    replay.hidden = reducedMotion.matches;
    drawCurves();

    download.addEventListener('click', () => {
        finishDrawing();
        const link = document.createElement('a');
        link.href = chart.toBase64Image();
        link.download = 'logarithm-series-11.png';
        link.click();
    });
    download.disabled = false;
})();
