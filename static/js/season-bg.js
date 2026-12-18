(() => {
    'use strict';

    const root = document.documentElement;
    const selector = document.getElementById('seasonSelector');
    const canvas = document.getElementById('season-bg-canvas');
    if (!canvas) return;

    const context = canvas.getContext('2d', { alpha: true });
    if (!context) return;

    const themes = ['winter', 'spring', 'summer', 'autumn'];
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const mobileView = window.matchMedia('(max-width: 640px)');
    let particles = [];
    let width = 0;
    let height = 0;
    let frameId = null;
    let lastFrame = 0;

    function seasonForDate(date = new Date()) {
        const month = Number(new Intl.DateTimeFormat('en-US', {
            timeZone: 'Asia/Tashkent', month: 'numeric'
        }).format(date));
        if (month === 12 || month <= 2) return 'winter';
        if (month <= 5) return 'spring';
        if (month <= 8) return 'summer';
        return 'autumn';
    }

    function storedChoice() {
        try {
            const choice = localStorage.getItem('cyberlab-season-theme');
            if (choice === 'auto' || themes.includes(choice)) return choice;
            localStorage.setItem('cyberlab-season-theme', 'auto');
            return 'auto';
        } catch (_error) {
            return 'auto';
        }
    }

    function applyChoice(choice, save = true) {
        const safeChoice = choice === 'auto' || themes.includes(choice) ? choice : 'auto';
        const activeTheme = safeChoice === 'auto' ? seasonForDate() : safeChoice;
        root.dataset.themeChoice = safeChoice;
        root.dataset.season = activeTheme;
        if (selector) selector.value = safeChoice;
        if (save) {
            try { localStorage.setItem('cyberlab-season-theme', safeChoice); } catch (_error) { /* Storage can be disabled. */ }
        }
        resizeCanvas();
        startAnimation();
    }

    function makeParticle() {
        const type = root.dataset.season;
        const radius = (mobileView.matches ? 1.2 : 1.5) + Math.random() * (mobileView.matches ? 2 : 3.5);
        return {
            x: Math.random() * width,
            y: Math.random() * height,
            radius,
            speed: 0.18 + Math.random() * (type === 'summer' ? 0.5 : 0.8),
            drift: (Math.random() - 0.5) * (type === 'winter' ? 0.55 : 0.3),
            angle: Math.random() * Math.PI * 2,
            spin: (Math.random() - 0.5) * 0.035,
            phase: Math.random() * Math.PI * 2,
            color: type === 'winter' ? `rgba(218,244,255,${0.22 + Math.random() * 0.5})`
                : type === 'spring' ? (Math.random() > 0.5 ? 'rgba(244,114,182,0.66)' : 'rgba(134,239,172,0.72)')
                    : type === 'autumn' ? ['#fb923c', '#ef4444', '#991b1b', '#fecaca'][Math.floor(Math.random() * 4)]
                        : 'rgba(251,191,36,0.65)',
        };
    }

    function resizeCanvas() {
        const pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = Math.round(width * pixelRatio);
        canvas.height = Math.round(height * pixelRatio);
        canvas.style.width = `${width}px`;
        canvas.style.height = `${height}px`;
        context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
        const amount = Math.ceil(width / (mobileView.matches ? 24 : 15));
        particles = Array.from({ length: amount }, makeParticle);
        drawFrame(0, true);
    }

    function drawParticle(particle, now, stationary) {
        const season = root.dataset.season;
        const time = now * 0.001;
        context.save();
        if (season === 'summer') {
            const glow = 0.35 + (Math.sin(time * 1.7 + particle.phase) + 1) * 0.3;
            context.shadowBlur = 12 * glow;
            context.shadowColor = '#ffdb70';
            context.fillStyle = `rgba(255,224,132,${glow})`;
            context.beginPath();
            context.arc(particle.x, particle.y, particle.radius * (0.55 + glow * 0.35), 0, Math.PI * 2);
            context.fill();
            if (particle.phase % 2 < 0.16) {
                context.strokeStyle = `rgba(255,245,190,${glow})`;
                context.lineWidth = 1;
                context.beginPath();
                context.moveTo(particle.x - 4, particle.y);
                context.lineTo(particle.x + 4, particle.y);
                context.moveTo(particle.x, particle.y - 4);
                context.lineTo(particle.x, particle.y + 4);
                context.stroke();
            }
        } else if (season === 'winter') {
            context.fillStyle = particle.color;
            context.shadowBlur = 8;
            context.shadowColor = 'rgba(204,239,255,.85)';
            context.beginPath();
            context.arc(particle.x, particle.y, particle.radius, 0, Math.PI * 2);
            context.fill();
        } else {
            context.translate(particle.x, particle.y);
            context.rotate(particle.angle);
            context.fillStyle = particle.color;
            context.globalAlpha = season === 'spring' ? 0.75 : 0.72;
            context.beginPath();
            if (season === 'spring') {
                context.ellipse(0, 0, particle.radius * 0.7, particle.radius * 1.35, 0, 0, Math.PI * 2);
            } else {
                context.moveTo(0, -particle.radius * 1.5);
                context.quadraticCurveTo(particle.radius * 1.5, -particle.radius * 0.6, particle.radius * 0.9, particle.radius * 0.7);
                context.quadraticCurveTo(0, particle.radius * 1.6, -particle.radius * 0.9, particle.radius * 0.7);
                context.quadraticCurveTo(-particle.radius * 1.5, -particle.radius * 0.6, 0, -particle.radius * 1.5);
            }
            context.fill();
            context.strokeStyle = 'rgba(255,255,255,.2)';
            context.lineWidth = 0.6;
            context.beginPath();
            context.moveTo(0, -particle.radius);
            context.lineTo(0, particle.radius);
            context.stroke();
        }
        context.restore();

        if (!stationary) {
            if (season === 'summer') {
                particle.y += Math.sin(time * 0.8 + particle.phase) * 0.3;
                particle.x += particle.drift * 1.8 + Math.cos(time + particle.phase) * 0.24;
            } else {
                particle.y += particle.speed;
                particle.x += particle.drift + Math.sin(time + particle.phase) * (season === 'winter' ? 0.24 : 0.11);
            }
            particle.angle += particle.spin;
            particle.phase += 0.006;
            if (particle.y > height + particle.radius * 3) {
                particle.y = -particle.radius * 3;
                particle.x = Math.random() * width;
            }
            if (particle.x < -12) particle.x = width + 10;
            if (particle.x > width + 12) particle.x = -10;
        }
    }

    function drawFrame(timestamp = 0, stationary = false) {
        context.clearRect(0, 0, width, height);
        particles.forEach((particle) => drawParticle(particle, timestamp, stationary));
        lastFrame = timestamp;
        if (!stationary) frameId = window.requestAnimationFrame(drawFrame);
    }

    function stopAnimation() {
        if (frameId !== null) window.cancelAnimationFrame(frameId);
        frameId = null;
    }

    function startAnimation() {
        stopAnimation();
        if (document.hidden) return;
        if (reducedMotion.matches) {
            drawFrame(lastFrame, true);
            return;
        }
        frameId = window.requestAnimationFrame(drawFrame);
    }

    if (selector) selector.addEventListener('change', () => applyChoice(selector.value));
    window.addEventListener('resize', () => { resizeCanvas(); startAnimation(); }, { passive: true });
    document.addEventListener('visibilitychange', startAnimation);
    const onReducedMotion = () => startAnimation();
    if (typeof reducedMotion.addEventListener === 'function') reducedMotion.addEventListener('change', onReducedMotion);
    else reducedMotion.addListener(onReducedMotion);
    if (typeof mobileView.addEventListener === 'function') mobileView.addEventListener('change', () => { resizeCanvas(); startAnimation(); });

    applyChoice(storedChoice(), false);
})();
