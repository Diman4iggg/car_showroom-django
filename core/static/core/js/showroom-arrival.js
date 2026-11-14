(() => {
    const scene = document.querySelector('[data-showroom-arrival]');
    if (!scene) return;

    const sticky = scene.querySelector('.arrival__sticky');
    const navigation = document.querySelector('.site-navigation');
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let frame = 0;
    let previousProgress = null;

    function render() {
        frame = 0;
        if (reducedMotion.matches) return;

        const bounds = scene.getBoundingClientRect();
        const stickyTop = parseFloat(getComputedStyle(sticky).top);
        const travel = Math.max(1, bounds.height - sticky.offsetHeight);
        const progress = Math.min(1, Math.max(0, (stickyTop - bounds.top) / travel));
        if (progress === previousProgress) return;

        scene.style.setProperty('--arrival-progress', progress);
        scene.toggleAttribute('data-arrived', progress >= 0.98 && previousProgress !== null);
        previousProgress = progress;
    }

    function queueRender() {
        if (!frame) frame = requestAnimationFrame(render);
    }

    function updateMotion() {
        scene.toggleAttribute('data-animated', !reducedMotion.matches);
        scene.removeAttribute('data-arrived');
        previousProgress = null;
        queueRender();
    }

    function updateNavigationOffset() {
        scene.style.setProperty('--arrival-nav-height', `${navigation.offsetHeight}px`);
        queueRender();
    }

    if (navigation) {
        updateNavigationOffset();
        new ResizeObserver(updateNavigationOffset).observe(navigation);
    }

    window.addEventListener('scroll', queueRender, { passive: true });
    window.addEventListener('resize', queueRender);
    reducedMotion.addEventListener('change', updateMotion);
    updateMotion();
})();
