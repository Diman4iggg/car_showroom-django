class RadioLab {
    constructor(root) {
        this.storageKey = "carshowroom-radio-lab-v11";
        this.editors = root.querySelector("[data-editors]");
        this.options = root.querySelector("[data-options]");
        this.preview = root.querySelector("[data-preview]");
        this.submit = this.preview.querySelector('button[type="submit"]');
        this.empty = root.querySelector("[data-empty]");
        this.result = root.querySelector("[data-result]");
        this.add = root.querySelector("[data-add-radio]");
        this.storageError = root.querySelector("[data-storage-error]");
        this.entries = [];
        this.nextId = 1;

        this.add.checked = false;
        this.add.addEventListener("change", () => {
            if (!this.add.checked) return;
            const entry = this.addOption({ name: "appointment", value: `option-${this.nextId}` });
            this.add.checked = false;
            this.update();
            entry.fields.name.focus();
        });
        this.preview.addEventListener("change", () => this.update());
        this.preview.addEventListener("invalid", (event) => {
            const group = event.target.name;
            this.result.textContent = group
                ? `Выберите вариант в обязательной группе «${group}».`
                : "Выберите обязательный вариант.";
        }, true);
        this.preview.addEventListener("submit", (event) => {
            event.preventDefault();
            const values = [...new FormData(this.preview)]
                .map(([name, value]) => `${name} = ${value}`);
            this.result.textContent = values.length
                ? `Форма валидна. Значения: ${values.join("; ")}.`
                : "Форма валидна. Нет выбранных значений для отправки.";
        });

        for (const config of this.restore()) this.addOption(config);
        this.update(false);
        root.hidden = false;
    }

    addOption(config) {
        const id = this.nextId++;
        const radio = document.createElement("input");
        radio.type = "radio";
        const choice = document.createElement("label");
        choice.className = "radio-lab__check radio-lab__option";
        const caption = document.createElement("span");
        const value = document.createElement("span");
        const group = document.createElement("small");
        caption.append(value, group);
        choice.append(radio, caption);

        const editor = document.createElement("fieldset");
        const legend = document.createElement("legend");
        legend.textContent = `Радиокнопка ${id}`;
        const textFields = document.createElement("div");
        textFields.className = "radio-lab__text-fields";
        const flags = document.createElement("div");
        flags.className = "radio-lab__flags";
        const fields = {};
        for (const attr of ["name", "value", "checked", "required", "disabled"]) {
            const label = document.createElement("label");
            const input = document.createElement("input");
            const isFlag = !["name", "value"].includes(attr);
            input.type = isFlag ? "checkbox" : "text";
            if (isFlag) {
                input.checked = config[attr] === true;
                label.className = "radio-lab__check";
                label.append(input, attr);
                flags.appendChild(label);
            } else {
                input.maxLength = 100;
                input.value = typeof config[attr] === "string" ? config[attr].slice(0, 100) : "";
                label.append(attr, input);
                textFields.appendChild(label);
            }
            fields[attr] = input;
            const property = isFlag ? "checked" : "value";
            radio[attr] = input[property];
            input.addEventListener(isFlag ? "change" : "input", () => {
                radio[attr] = input[property];
                this.update();
            });
        }

        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "radio-lab__remove";
        remove.textContent = "Удалить";
        remove.setAttribute("aria-label", `Удалить радиокнопку ${id}`);
        const entry = { radio, fields, value, group };
        remove.addEventListener("click", () => {
            this.entries = this.entries.filter((item) => item !== entry);
            editor.remove();
            choice.remove();
            this.update();
            this.add.focus();
        });
        editor.append(legend, textFields, flags, remove);
        this.editors.appendChild(editor);
        this.options.appendChild(choice);
        this.entries.push(entry);
        return entry;
    }

    update(save = true) {
        const configs = this.entries.map(({ radio, fields, value, group }) => {
            fields.checked.checked = radio.checked;
            radio.defaultChecked = radio.checked;
            value.textContent = radio.value || "(пустое значение)";
            group.textContent = radio.name ? `Группа: ${radio.name}` : "Без группы";
            const { name, value: optionValue, checked, required, disabled } = radio;
            return { name, value: optionValue, checked, required, disabled };
        });
        this.submit.disabled = configs.length === 0;
        this.empty.hidden = configs.length > 0;
        this.result.textContent = "";
        if (!save) return;
        try {
            localStorage.setItem(this.storageKey, JSON.stringify(configs));
            this.storageError.hidden = true;
        } catch {
            this.storageError.hidden = false;
        }
    }

    restore() {
        try {
            const data = JSON.parse(localStorage.getItem(this.storageKey));
            return Array.isArray(data) ? data.filter((item) => item && typeof item === "object") : [];
        } catch {
            return [];
        }
    }
}

const radioLab = document.querySelector("[data-radio-lab]");
if (radioLab) new RadioLab(radioLab);
