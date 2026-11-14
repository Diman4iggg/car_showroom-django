(() => {
    const key = "carshowroom-theme";
    const root = document.documentElement;
    let savedTheme;
    try {
        savedTheme = localStorage.getItem(key);
    } catch {
        // The switch still works for the current page without storage.
    }
    root.dataset.theme = savedTheme === "dark" ? "dark" : "light";

    document.addEventListener("DOMContentLoaded", () => {
        const toggle = document.querySelector("[data-theme-toggle]");
        const applyTheme = (theme) => {
            root.dataset.theme = theme;
            toggle.setAttribute("aria-pressed", String(theme === "dark"));
            toggle.title = theme === "dark" ? "Включить светлую тему" : "Включить тёмную тему";
        };

        applyTheme(root.dataset.theme);
        toggle.hidden = false;
        toggle.addEventListener("click", () => {
            const theme = root.dataset.theme === "dark" ? "light" : "dark";
            applyTheme(theme);
            try {
                localStorage.setItem(key, theme);
            } catch {
                // Private browsing policies may prevent saving the preference.
            }
        });
        window.addEventListener("storage", (event) => {
            if (event.key === key) applyTheme(event.newValue === "dark" ? "dark" : "light");
        });
    });
})();
