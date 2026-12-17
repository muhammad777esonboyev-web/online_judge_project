(() => {
    'use strict';

    const canvas = document.getElementById('cyber-bg-canvas');
    if (!canvas) return;

    const context = canvas.getContext('2d', { alpha: true });
    if (!context) return;

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const mobileView = window.matchMedia('(max-width: 640px)');
    const glyphs = '01アイウエオカキクケコサシスセソタチツテト{}[]<>/\\=+-*;:$#@';
    let columns = [];
    let columnWidth = 32;
    let fontSize = 14;
    let frameId = null;
    let width = 0;
    let height = 0;

    function resizeCanvas() {
        const pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = Math.round(width * pixelRatio);
        canvas.height = Math.round(height * pixelRatio);
        canvas.style.width = `${width}px`;
        canvas.style.height = `${height}px`;
        context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);

        columnWidth = mobileView.matches ? 58 : 32;
        fontSize = mobileView.matches ? 11 : 13;
        const count = Math.ceil(width / columnWidth);
        columns = Array.from({ length: count }, () => ({
            y: Math.random() * -height,
            speed: (0.65 + Math.random() * 1.35) * (mobileView.matches ? 0.72 : 1),
            length: 5 + Math.floor(Math.random() * 15),
        }));
        drawFrame(true);
    }

    function drawGrid() {
        const gridStep = mobileView.matches ? 48 : 64;
        context.save();
        context.strokeStyle = 'rgba(42, 190, 185, 0.045)';
        context.lineWidth = 1;
        context.beginPath();
        for (let x = 0.5; x < width; x += gridStep) {
            context.moveTo(x, 0);
            context.lineTo(x, height);
        }
        for (let y = 0.5; y < height; y += gridStep) {
            context.moveTo(0, y);
            context.lineTo(width, y);
        }
        context.stroke();

        const cornerGlow = Math.min(width, height) * 0.48;
        [
            { x: 0, y: 0, color: 'rgba(22, 160, 185, 0.13)' },
            { x: width, y: 0, color: 'rgba(60, 90, 220, 0.12)' },
            { x: 0, y: height, color: 'rgba(15, 155, 140, 0.09)' },
            { x: width, y: height, color: 'rgba(100, 55, 190, 0.11)' },
        ].forEach(({ x, y, color }) => {
            const glow = context.createRadialGradient(x, y, 0, x, y, cornerGlow);
            glow.addColorStop(0, color);
            glow.addColorStop(1, 'rgba(0, 0, 0, 0)');
            context.fillStyle = glow;
            context.fillRect(0, 0, width, height);
        });
        context.restore();
    }

    function drawFrame(stationary = false) {
        context.clearRect(0, 0, width, height);
        drawGrid();
        context.font = `${fontSize}px Consolas, "Courier New", monospace`;
        context.textBaseline = 'top';

        columns.forEach((column, index) => {
            const x = index * columnWidth;
            for (let trailIndex = 0; trailIndex < column.length; trailIndex += 1) {
                const y = column.y - trailIndex * fontSize;
                if (y < -fontSize || y > height) continue;
                const opacity = Math.max(0.045, 0.36 * (1 - trailIndex / column.length));
                context.fillStyle = trailIndex === 0
                    ? `rgba(150, 255, 224, ${Math.min(0.82, opacity + 0.3)})`
                    : `rgba(39, 205, 171, ${opacity})`;
                const glyph = glyphs[Math.floor(Math.random() * glyphs.length)];
                context.fillText(glyph, x, y);
            }

            if (!stationary) {
                column.y += column.speed * (mobileView.matches ? 0.8 : 1);
                if (column.y - column.length * fontSize > height && Math.random() > 0.975) {
                    column.y = Math.random() * -height * 0.35;
                    column.speed = (0.65 + Math.random() * 1.35) * (mobileView.matches ? 0.72 : 1);
                    column.length = 5 + Math.floor(Math.random() * 15);
                }
            }
        });

        if (!stationary) {
            frameId = window.requestAnimationFrame(() => drawFrame());
        }
    }

    function stopAnimation() {
        if (frameId !== null) {
            window.cancelAnimationFrame(frameId);
            frameId = null;
        }
    }

    function startAnimation() {
        stopAnimation();
        if (reduceMotion.matches || document.hidden) {
            drawFrame(true);
            return;
        }
        frameId = window.requestAnimationFrame(() => drawFrame());
    }

    function handleMotionPreferenceChange() {
        if (reduceMotion.matches) {
            stopAnimation();
            drawFrame(true);
        } else {
            startAnimation();
        }
    }

    window.addEventListener('resize', () => {
        resizeCanvas();
        startAnimation();
    }, { passive: true });
    document.addEventListener('visibilitychange', startAnimation);

    if (typeof reduceMotion.addEventListener === 'function') {
        reduceMotion.addEventListener('change', handleMotionPreferenceChange);
    } else {
        reduceMotion.addListener(handleMotionPreferenceChange);
    }

    resizeCanvas();
    startAnimation();
})();
