document.addEventListener('DOMContentLoaded', function () {

    // =====================================
    // Выпадающие списки
    // =====================================

    if (typeof TomSelect !== 'undefined') {

        const category = document.getElementById('id_category');
        const country = document.getElementById('id_country');
        const tags = document.getElementById('id_tags');
        const status = document.getElementById('id_status');

        const commonSettings = {
            create: false,
            maxOptions: null,

            render: {
                no_results: function () {
                    return '<div class="no-results">Ничего не найдено</div>';
                }
            }
        };

        // Категория товара

        if (category) {

            new TomSelect(category, {
                ...commonSettings,
                maxItems: 1,
                closeAfterSelect: true,
                placeholder: 'Выберите категорию'
            });

        }

        // Страна происхождения

        if (country && country.tagName === 'SELECT') {

            new TomSelect(country, {
                ...commonSettings,
                maxItems: 1,
                closeAfterSelect: true,
                placeholder: 'Выберите страну происхождения'
            });

        }

        // Теги товара

        if (tags) {

            new TomSelect(tags, {
                ...commonSettings,
                plugins: ['remove_button'],
                maxItems: null,
                closeAfterSelect: false,
                hideSelected: true,
                placeholder: 'Выберите теги товара'
            });

        }

        // Статус товара

        if (status) {

            new TomSelect(status, {
                ...commonSettings,
                maxItems: 1,
                closeAfterSelect: true
            });

        }

    }

    // =====================================
    // Автоматический расчёт скидки
    // =====================================

    const priceInput = document.getElementById('id_price');
    const salePriceInput = document.getElementById('id_sale_price');

    const oldPrice = document.getElementById('preview-old-price');
    const discount = document.getElementById('preview-discount');
    const finalPrice = document.getElementById('preview-final-price');
    const saving = document.getElementById('preview-saving');

    if (
        !priceInput ||
        !salePriceInput ||
        !oldPrice ||
        !discount ||
        !finalPrice ||
        !saving
    ) {
        return;
    }

    function formatPrice(value) {

        return new Intl.NumberFormat('ru-RU', {
            style: 'currency',
            currency: 'RUB',
            minimumFractionDigits: 2
        }).format(value);

    }

    function parsePrice(value) {

        return Number(
            value.replace(/\s/g, '').replace(',', '.')
        );

    }

    function updatePrice() {

        const price = parsePrice(priceInput.value);
        const salePrice = parsePrice(salePriceInput.value);

        const hasSalePrice = salePriceInput.value.trim() !== '';

        oldPrice.textContent = '';
        discount.hidden = true;

        saving.classList.remove('price-error');

        if (!Number.isFinite(price) || price < 0) {

            finalPrice.textContent = '—';

            saving.textContent = 'Укажите корректную цену товара.';
            saving.classList.add('price-error');

            return;

        }

        finalPrice.textContent = formatPrice(price);

        if (!hasSalePrice) {

            saving.textContent = 'Товар не участвует в акции.';

            return;

        }

        if (
            !Number.isFinite(salePrice) ||
            salePrice <= 0 ||
            salePrice >= price
        ) {

            saving.textContent =
                'Акционная цена должна быть больше нуля и ниже обычной цены.';

            saving.classList.add('price-error');

            return;

        }

        const priceCents = Math.round(price * 100);
        const saleCents = Math.round(salePrice * 100);

        const discountPercent = Math.floor(
            (priceCents - saleCents) * 100 / priceCents
        );

        const savingAmount = (priceCents - saleCents) / 100;

        oldPrice.textContent = formatPrice(price);

        discount.textContent = '−' + discountPercent + '%';
        discount.hidden = false;

        finalPrice.textContent = formatPrice(salePrice);

        saving.textContent =
            'Экономия покупателя: ' + formatPrice(savingAmount);

    }

    priceInput.addEventListener('input', updatePrice);
    salePriceInput.addEventListener('input', updatePrice);

    updatePrice();

});