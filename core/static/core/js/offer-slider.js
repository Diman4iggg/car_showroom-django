class OfferSlider {
    constructor(root) {
        const { loop, navs, pags, auto, stopMouseHover, delay } = root.dataset;
        this.options = {
            loop: loop === "true",
            navs: navs === "true",
            pags: pags === "true",
            auto: auto === "true",
            stopMouseHover: stopMouseHover === "true",
            delay: Number(delay) > 0 ? Number(delay) : 5,
        };
        this.slides = [...root.querySelectorAll("[data-slide]")];
        if (this.slides.length < 2) return;

        this.index = 0;
        this.timer = null;
        this.hovered = false;
        this.focused = false;
        this.paused = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        this.previous = root.querySelector("[data-prev]");
        this.next = root.querySelector("[data-next]");
        this.count = root.querySelector("[data-count]");
        this.pause = root.querySelector("[data-pause]");
        const dots = root.querySelector("[data-dots]");
        this.dots = this.options.pags ? this.slides.map((slide, index) => {
            const button = document.createElement("button");
            button.type = "button";
            button.setAttribute("aria-label", `${index + 1}: ${slide.dataset.title}`);
            button.setAttribute("aria-controls", "offer-slides");
            button.addEventListener("click", () => this.show(index));
            dots.appendChild(button);
            return button;
        }) : [];

        root.querySelector("[data-arrows]").hidden = !this.options.navs;
        dots.hidden = !this.options.pags;
        this.pause.hidden = !this.options.auto;
        this.previous.addEventListener("click", () => this.show(this.index - 1));
        this.next.addEventListener("click", () => this.show(this.index + 1));
        this.pause.addEventListener("click", () => {
            this.paused = !this.paused;
            this.updatePauseButton();
            this.resetTimer();
        });
        if (this.options.auto && this.options.stopMouseHover) {
            root.addEventListener("mouseenter", () => {
                this.hovered = true;
                this.resetTimer();
            });
            root.addEventListener("mouseleave", () => {
                this.hovered = false;
                this.resetTimer();
            });
        }
        root.addEventListener("focusin", (event) => {
            this.focused = event.target !== this.pause;
            this.resetTimer();
        });
        root.addEventListener("focusout", (event) => {
            if (!root.contains(event.relatedTarget)) {
                this.focused = false;
                this.resetTimer();
            }
        });
        this.updatePauseButton();
        this.show(0);
        root.classList.add("offers--ready");
        root.querySelector("[data-controls]").hidden = false;
    }

    bindDelayForm(form) {
        const input = form.elements.delay;
        const submit = form.querySelector('[type="submit"]');
        const status = form.querySelector("[data-delay-status]");
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const body = new FormData(form);
            input.disabled = submit.disabled = true;
            status.textContent = "";
            try {
                const response = await fetch(form.action, { method: "POST", body });
                const result = await response.json();
                if (!response.ok) {
                    status.textContent = result.error || "Не удалось сохранить задержку.";
                    return;
                }
                this.options.delay = result.delay;
                this.resetTimer();
                status.textContent = `Задержка сохранена: ${result.delay} с.`;
            } catch {
                status.textContent = "Не удалось сохранить задержку. Обновите страницу и попробуйте снова.";
            } finally {
                input.disabled = submit.disabled = false;
            }
        });
        form.hidden = false;
    }

    show(index) {
        const count = this.slides.length;
        this.index = this.options.loop
            ? (index + count) % count
            : Math.max(0, Math.min(index, count - 1));
        this.slides.forEach((slide, i) => {
            const active = i === this.index;
            slide.classList.toggle("is-active", active);
            slide.inert = !active;
        });
        this.dots.forEach((button, i) => {
            button.setAttribute("aria-current", String(i === this.index));
        });
        this.count.textContent = `${this.index + 1}/${count}`;
        this.previous.setAttribute("aria-disabled", String(!this.options.loop && this.index === 0));
        this.next.setAttribute("aria-disabled", String(!this.options.loop && this.index === count - 1));
        this.resetTimer();
    }

    updatePauseButton() {
        this.pause.textContent = this.paused ? "\u25B6" : "\u23F8";
        this.pause.setAttribute(
            "aria-label",
            this.paused ? "Запустить автопрокрутку" : "Остановить автопрокрутку",
        );
        this.pause.title = this.pause.getAttribute("aria-label");
    }

    resetTimer() {
        window.clearInterval(this.timer);
        this.timer = null;
        const atEnd = !this.options.loop && this.index === this.slides.length - 1;
        if (this.options.auto && !this.paused && !this.hovered && !this.focused && !atEnd) {
            this.timer = window.setInterval(() => this.show(this.index + 1), this.options.delay * 1000);
        }
    }
}

const delayForm = document.getElementById("slider-delay-form");
document.querySelectorAll("[data-slider]").forEach((root) => {
    const slider = new OfferSlider(root);
    if (delayForm) slider.bindDelayForm(delayForm);
});
