(() => {
    const dialog = document.querySelector("[data-age-check]");
    const openButton = document.querySelector("[data-open-age-check]");
    const form = dialog.querySelector("[data-age-form]");
    const input = form.elements.birth_date;
    const result = dialog.querySelector("[data-age-result]");
    const continueButton = dialog.querySelector("[data-age-continue]");
    const sessionKey = "carshowroom-age-check-completed";

    function localDateString(date) {
        return [
            date.getFullYear(),
            String(date.getMonth() + 1).padStart(2, "0"),
            String(date.getDate()).padStart(2, "0"),
        ].join("-");
    }

    function openCheck() {
        form.reset();
        form.hidden = false;
        input.max = localDateString(new Date());
        input.removeAttribute("aria-invalid");
        result.textContent = "";
        continueButton.hidden = true;
        dialog.showModal();
    }

    input.addEventListener("input", () => {
        input.removeAttribute("aria-invalid");
        result.textContent = "";
    });

    input.addEventListener("invalid", () => {
        input.setAttribute("aria-invalid", "true");
        result.textContent = input.validity.rangeOverflow
            ? "Дата рождения не может быть в будущем."
            : "Укажите корректную дату рождения.";
    });

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        const today = new Date();
        input.max = localDateString(today);
        if (!form.reportValidity()) return;

        const [year, month, day] = input.value.split("-").map(Number);
        const currentMonth = today.getMonth() + 1;
        const birthdayAhead = month > currentMonth
            || (month === currentMonth && day > today.getDate());
        const age = today.getFullYear() - year - Number(birthdayAhead);

        if (age < 18) {
            const warning = "Для использования сайта необходимо разрешение родителей.";
            window.alert(warning);
            result.textContent = `Возраст: ${age}. ${warning}`;
        } else {
            // A date-only value is UTC; format it in UTC as well to keep the same calendar day.
            const weekday = new Intl.DateTimeFormat("ru", {
                weekday: "long",
                timeZone: "UTC",
            }).format(new Date(input.value));
            result.textContent = `Возраст: ${age}. День недели рождения: ${weekday}.`;
        }

        input.value = "";
        form.hidden = true;
        continueButton.hidden = false;
        continueButton.focus();
        try {
            sessionStorage.setItem(sessionKey, "1");
        } catch {
            // Storage is optional; validation still works.
        }
    });

    continueButton.addEventListener("click", () => dialog.close());
    openButton.addEventListener("click", openCheck);
    openButton.hidden = false;
    let completed = false;
    try {
        completed = sessionStorage.getItem(sessionKey) === "1";
    } catch {
        // Show the check when storage is unavailable.
    }
    if (!completed) openCheck();
})();
