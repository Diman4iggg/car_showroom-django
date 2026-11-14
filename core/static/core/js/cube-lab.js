(() => {
    const lab = document.querySelector('[data-cube-lab]');
    if (!lab) return;

    const colors = new Map([
        ['red', 'Красный'],
        ['yellow', 'Жёлтый'],
        ['blue', 'Синий'],
        ['green', 'Зелёный'],
    ]);
    const number = new Intl.NumberFormat('ru', { maximumFractionDigits: 6 });

    function validateEdge(edge) {
        if (!Number.isFinite(edge) || edge < 0.01 || edge > 1000) {
            throw new RangeError('Введите длину ребра от 0,01 до 1000 см.');
        }
        return edge;
    }

    function validateColor(color) {
        if (!colors.has(color)) throw new RangeError('Выберите один из четырёх цветов.');
        return color;
    }

    function renderRows(body, rows, emptyMessage) {
        body.replaceChildren();
        for (const values of rows) {
            const row = document.createElement('tr');
            for (const value of values) {
                const cell = document.createElement('td');
                cell.textContent = value;
                row.appendChild(cell);
            }
            body.appendChild(row);
        }
        if (!rows.length) {
            const cell = body.insertRow().insertCell();
            cell.colSpan = body.closest('table').tHead.rows[0].cells.length;
            cell.textContent = emptyMessage;
        }
    }

    function renderColoredItems(items, body) {
        const rows = items.map(({ edge, color }) => [
            colors.get(color), number.format(edge), number.format(edge ** 3),
        ]);
        renderRows(body, rows, 'В массиве пока нет кубиков.');
    }

    function renderColorTotals(items, body) {
        const totals = new Map([...colors.keys()].map(color => [color, { count: 0, volume: 0 }]));
        for (const { edge, color } of items) {
            const total = totals.get(color);
            total.count += 1;
            total.volume += edge ** 3;
        }
        const rows = [...totals].map(([color, { count, volume }]) => [
            colors.get(color), number.format(count), number.format(volume),
        ]);
        renderRows(body, rows);
    }

    // Function constructors and an explicit prototype chain.
    function PrototypeCube(edge) {
        this.edge = edge;
    }

    Object.defineProperty(PrototypeCube.prototype, 'edge', {
        get() { return this._edge; },
        set(edge) { this._edge = validateEdge(edge); },
    });

    PrototypeCube.prototype.addFromForm = function (form, items, ...extra) {
        const cube = new this.constructor(form.elements.edge.valueAsNumber, ...extra);
        items.push(cube);
    };

    PrototypeCube.prototype.renderItems = function (items, body) {
        renderRows(body, items.map(({ edge }) => [number.format(edge), number.format(edge ** 3)]),
            'В массиве пока нет кубиков.');
    };

    PrototypeCube.prototype.renderResult = function (items, body) {
        const volume = items.reduce((sum, { edge }) => sum + edge ** 3, 0);
        renderRows(body, [[number.format(items.length), number.format(volume)]]);
    };

    function PrototypeColoredCube(edge, color) {
        PrototypeCube.call(this, edge);
        this.color = color;
    }

    PrototypeColoredCube.prototype = Object.create(PrototypeCube.prototype);
    Object.defineProperties(PrototypeColoredCube.prototype, {
        constructor: { value: PrototypeColoredCube, writable: true, configurable: true },
        color: {
            get() { return this._color; },
            set(color) { this._color = validateColor(color); },
        },
    });

    PrototypeColoredCube.prototype.addFromForm = function (form, items) {
        PrototypeCube.prototype.addFromForm.call(this, form, items, form.elements.color.value);
    };

    PrototypeColoredCube.prototype.renderItems = function (items, body) {
        renderColoredItems(items, body);
    };

    PrototypeColoredCube.prototype.renderResult = function (items, body) {
        renderColorTotals(items, body);
    };

    // The same model using class, extends and super.
    class Cube {
        constructor(edge) {
            this.edge = edge;
        }

        get edge() { return this._edge; }
        set edge(edge) { this._edge = validateEdge(edge); }

        addFromForm(form, items, ...extra) {
            const cube = new this.constructor(form.elements.edge.valueAsNumber, ...extra);
            items.push(cube);
        }

        renderItems(items, body) {
            renderRows(body, items.map(({ edge }) => [number.format(edge), number.format(edge ** 3)]),
                'В массиве пока нет кубиков.');
        }

        renderResult(items, body) {
            const volume = items.reduce((sum, { edge }) => sum + edge ** 3, 0);
            renderRows(body, [[number.format(items.length), number.format(volume)]]);
        }
    }

    class ColoredCube extends Cube {
        constructor(edge, color) {
            super(edge);
            this.color = color;
        }

        get color() { return this._color; }
        set color(color) { this._color = validateColor(color); }

        addFromForm(form, items) {
            super.addFromForm(form, items, form.elements.color.value);
        }

        renderItems(items, body) {
            renderColoredItems(items, body);
        }

        renderResult(items, body) {
            renderColorTotals(items, body);
        }
    }

    const items = [
        { edge: 2, color: 'red' },
        { edge: 3, color: 'yellow' },
        { edge: 4, color: 'blue' },
        { edge: 1.5, color: 'green' },
        { edge: 1, color: 'red' },
    ];
    const modes = {
        prototype: PrototypeColoredCube.prototype,
        class: ColoredCube.prototype,
    };
    const form = lab.querySelector('form');
    const itemsBody = lab.querySelector('[data-cube-items]');
    const resultBody = lab.querySelector('[data-cube-result]');
    const status = lab.querySelector('[role="status"]');

    function activeMode() {
        return modes[lab.querySelector('[name="cube-mode"]:checked').value];
    }

    function render() {
        activeMode().renderItems(items, itemsBody);
        activeMode().renderResult(items, resultBody);
    }

    lab.querySelector('fieldset').addEventListener('change', render);
    form.addEventListener('submit', event => {
        event.preventDefault();
        try {
            activeMode().addFromForm(form, items);
        } catch (error) {
            if (!(error instanceof RangeError)) throw error;
            status.textContent = error.message;
            return;
        }
        render();
        status.textContent = 'Кубик добавлен.';
        form.elements.edge.value = '';
        form.elements.edge.focus();
    });
    lab.querySelector('[data-clear-cubes]').addEventListener('click', () => {
        items.length = 0;
        render();
        status.textContent = 'Массив очищен.';
    });

    render();
    lab.hidden = false;
})();
