const employeePhone = /^(?:\+375\s*(?:\([0-9]{2}\)|[0-9]{2})|8\s*(?:\(0?[0-9]{2}\)|0?[0-9]{2}))[\s-]*[0-9](?:[\s-]*[0-9]){6}$/u;

function isEmployeePhotoUrl(value) {
    if (!/^https?:\/\/[^/?#\s]+\/[^?#\s]*\.(?:php|html|png)$/u.test(value)) return false;
    try {
        const url = new URL(value);
        return /\.(?:php|html|png)$/u.test(url.pathname) && !url.search && !url.hash;
    } catch {
        return false;
    }
}

class EmployeeTable {
    constructor(root) {
        this.root = root;
        this.url = root.dataset.url;
        this.get = (name) => root.querySelector(`[data-${name}]`);
        this.employees = [];
        this.selected = new Set();
        this.collator = new Intl.Collator("ru", { numeric: true, sensitivity: "base" });
        this.pageSize = 3;
        this.page = 1;
        this.query = "";
        this.sortKey = null;
        this.direction = 1;
        this.busy = false;
        this.form = this.get("create");
        this.sortButtons = [...root.querySelectorAll("[data-sort]")];

        this.get("search").addEventListener("submit", (event) => {
            event.preventDefault();
            this.query = event.currentTarget.elements.query.value.trim().toLocaleLowerCase("ru");
            this.page = 1;
            this.render();
        });
        this.sortButtons.forEach((button) => button.addEventListener("click", () => {
            const key = button.dataset.sort;
            this.direction = this.sortKey === key ? -this.direction : 1;
            this.sortKey = key;
            this.page = 1;
            this.render();
        }));
        this.get("prev").addEventListener("click", () => this.changePage(-1));
        this.get("next").addEventListener("click", () => this.changePage(1));
        this.get("retry").addEventListener("click", () => this.load());
        this.get("award").addEventListener("click", () => this.award());
        if (this.form) this.bindForm();
        this.render();
        this.load();
    }

    async load() {
        this.setBusy(true);
        this.get("retry").hidden = true;
        this.get("status").textContent = "Загрузка сотрудников…";
        try {
            const response = await fetch(this.url, { headers: { Accept: "application/json" } });
            if (!response.ok) throw new Error();
            this.employees = (await response.json()).employees;
            this.render();
        } catch {
            this.get("status").textContent = "Не удалось загрузить сотрудников.";
            this.get("retry").hidden = false;
        } finally {
            this.setBusy(false);
        }
    }

    setBusy(busy) {
        this.busy = busy;
        this.get("loader").hidden = !busy;
        this.get("grid").setAttribute("aria-busy", String(busy));
        if (this.form) this.syncForm();
    }

    changePage(delta) {
        this.page += delta;
        this.render();
    }

    render() {
        const fields = ["name", "position", "description", "phone", "email"];
        const matches = this.employees.filter((employee) =>
            fields.some((field) => employee[field].toLocaleLowerCase("ru").includes(this.query)),
        );
        if (this.sortKey) {
            matches.sort((a, b) => this.direction * this.collator.compare(a[this.sortKey], b[this.sortKey]));
        }

        const pages = Math.max(1, Math.ceil(matches.length / this.pageSize));
        this.page = Math.max(1, Math.min(this.page, pages));
        const start = (this.page - 1) * this.pageSize;
        const rows = matches.slice(start, start + this.pageSize).map((employee) => this.makeRow(employee));
        this.get("rows").replaceChildren(...rows);
        this.get("page-label").textContent = `Страница ${this.page} из ${pages}`;
        this.get("pages").hidden = matches.length === 0;
        this.get("prev").disabled = this.page === 1;
        this.get("next").disabled = this.page === pages;
        this.get("status").textContent = matches.length ? `Найдено: ${matches.length}` : "Сотрудники не найдены.";
        this.sortButtons.forEach((button) => {
            const active = button.dataset.sort === this.sortKey;
            const cell = button.closest("th");
            if (active) cell.setAttribute("aria-sort", this.direction === 1 ? "ascending" : "descending");
            else cell.removeAttribute("aria-sort");
            button.querySelector("span").textContent = active ? (this.direction === 1 ? "\u2191" : "\u2193") : "";
        });
        this.updateSelection();
    }

    makeRow(employee) {
        const row = document.createElement("tr");
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.checked = this.selected.has(employee.id);
        checkbox.setAttribute("aria-label", `Выбрать: ${employee.name}`);
        row.classList.toggle("is-selected", checkbox.checked);
        checkbox.addEventListener("change", () => {
            if (checkbox.checked) this.selected.add(employee.id);
            else this.selected.delete(employee.id);
            row.classList.toggle("is-selected", checkbox.checked);
            this.updateSelection();
        });
        row.insertCell().appendChild(checkbox);

        const person = document.createElement("span");
        person.className = "employee-table__person";
        if (employee.photo) person.appendChild(this.makePhoto(employee.photo, ""));
        const name = document.createElement("button");
        name.type = "button";
        name.textContent = employee.name;
        name.addEventListener("click", () => this.showDetails(employee));
        person.appendChild(name);
        row.insertCell().appendChild(person);
        for (const value of [employee.position, employee.description, employee.phone, employee.email]) {
            row.insertCell().textContent = value;
        }
        row.addEventListener("click", (event) => {
            if (!event.target.closest("input, button")) this.showDetails(employee);
        });
        return row;
    }

    makePhoto(url, alt) {
        const photo = document.createElement("img");
        photo.alt = alt;
        photo.referrerPolicy = "no-referrer";
        photo.addEventListener("error", () => photo.remove(), { once: true });
        photo.src = url;
        return photo;
    }

    showDetails(employee) {
        const block = this.get("details");
        const title = document.createElement("h2");
        title.textContent = employee.name;
        const list = document.createElement("dl");
        for (const [label, value] of [
            ["Должность", employee.position], ["Описание работы", employee.description],
            ["Телефон", employee.phone], ["Почта", employee.email],
        ]) {
            const term = document.createElement("dt");
            const definition = document.createElement("dd");
            term.textContent = label;
            definition.textContent = value;
            list.append(term, definition);
        }
        block.replaceChildren(title, list);
        if (employee.photo) title.after(this.makePhoto(employee.photo, employee.name));
        block.hidden = false;
    }

    updateSelection() {
        this.get("award").disabled = this.selected.size === 0;
        this.get("selected").textContent = `Выбрано: ${this.selected.size}`;
    }

    award() {
        const names = this.employees.filter((employee) => this.selected.has(employee.id))
            .map((employee) => employee.name);
        if (names.length) this.get("award-result").textContent = `Премировать за отличную работу: ${names.join(", ")}.`;
    }

    bindForm() {
        const add = this.get("add");
        add.addEventListener("click", () => {
            this.form.hidden = !this.form.hidden;
            add.setAttribute("aria-expanded", String(!this.form.hidden));
            if (!this.form.hidden) this.form.elements.full_name.focus();
        });
        this.form.addEventListener("input", () => this.syncForm(true));
        this.form.addEventListener("submit", (event) => {
            event.preventDefault();
            if (this.syncForm(true) && !this.busy) this.save();
        });
        this.syncForm();
    }

    syncForm(showFeedback = false) {
        const { phone, photo_url: photoUrl } = this.form.elements;
        const checks = [
            [phone, employeePhone.test(phone.value.trim()), "Телефон: допустим формат +375 (29) 111-22-33."],
            [photoUrl, isEmployeePhotoUrl(photoUrl.value.trim()), "URL: нужен http(s):// и окончание .php, .html или .png."],
        ];
        const messages = [];
        for (const [field, valid, message] of checks) {
            const invalid = Boolean(field.value) && !valid;
            field.setCustomValidity(invalid ? message : "");
            field.setAttribute("aria-invalid", String(invalid));
            if (invalid) messages.push(message);
        }
        const filled = ["full_name", "position", "work_description", "phone", "email", "photo_url"]
            .every((name) => this.form.elements[name].value.trim());
        const valid = Boolean(filled) && this.form.checkValidity();
        this.form.querySelector('[type="submit"]').disabled = this.busy || !valid;
        if (showFeedback) {
            this.get("validation").textContent = messages.join(" ")
                || (checks.every(([, validField]) => validField) ? "Телефон и URL корректны." : "");
        }
        return valid;
    }

    async save() {
        this.setBusy(true);
        this.get("validation").textContent = "Сохранение…";
        try {
            const response = await fetch(this.url, { method: "POST", body: new FormData(this.form) });
            const result = await response.json();
            if (!response.ok) {
                this.get("validation").textContent = result.error || Object.values(result.errors).flat().join(" ");
                return;
            }
            this.employees.unshift(result.employee);
            this.form.reset();
            this.query = "";
            this.get("search").reset();
            this.sortKey = null;
            this.page = 1;
            this.render();
            this.get("validation").textContent = "Сотрудник добавлен.";
        } catch {
            this.get("validation").textContent = "Не удалось сохранить сотрудника. Проверьте список перед повторной попыткой.";
        } finally {
            this.setBusy(false);
        }
    }
}

document.querySelectorAll("[data-employee-table]").forEach((root) => new EmployeeTable(root));
