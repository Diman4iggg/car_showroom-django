(() => {
    const canTilt = window.matchMedia(
        "(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)",
    );
    const limit = (value) => Math.max(-1, Math.min(1, value));

    document.querySelectorAll("[data-car-tilt]").forEach((slot) => {
        const reset = () => slot.removeAttribute("data-tilting");

        slot.addEventListener("pointermove", (event) => {
            if (!canTilt.matches || event.pointerType !== "mouse") return;

            // Measure the fixed grid cell, not the rotating card.
            const { left, top, width, height } = slot.getBoundingClientRect();
            const x = limit(2 * (event.clientX - left) / width - 1);
            const y = limit(2 * (event.clientY - top) / height - 1);
            slot.style.setProperty("--tilt-x", `${-y * 7}deg`);
            slot.style.setProperty("--tilt-y", `${x * 7}deg`);
            slot.style.setProperty("--photo-x", `${-x * 2}%`);
            slot.style.setProperty("--photo-y", `${-y * 2}%`);
            slot.setAttribute("data-tilting", "");
        });

        slot.addEventListener("pointerleave", reset);
        slot.addEventListener("pointercancel", reset);
        canTilt.addEventListener("change", reset);
    });
})();
