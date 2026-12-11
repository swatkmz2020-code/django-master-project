document.addEventListener('DOMContentLoaded', function () {

    const checkoutForm = document.getElementById('checkoutForm');

    if (!checkoutForm) {
        return;
    }

    const deliveryFields = document.getElementById('deliveryFields');

    const deliveryCostElement = document.getElementById(
        'checkoutDeliveryCost'
    );

    const finalPriceElement = document.getElementById(
        'checkoutFinalPrice'
    );

    const totalData = document.getElementById(
        'checkout-total-data'
    );

    const deliveryData = document.getElementById(
        'checkout-delivery-data'
    );

    if (
        !deliveryFields ||
        !deliveryCostElement ||
        !finalPriceElement ||
        !totalData ||
        !deliveryData
    ) {
        return;
    }

    const totalPrice = Number(
        JSON.parse(totalData.textContent)
    );

    const courierCost = Number(
        JSON.parse(deliveryData.textContent)
    );

    const deliveryMethods = checkoutForm.querySelectorAll(
        'input[name="delivery_method"]'
    );

    const addressInputs = deliveryFields.querySelectorAll(
        'input, select, textarea'
    );

    // Форматирование стоимости

    function formatPrice(value) {

        return new Intl.NumberFormat('ru-RU', {
            style: 'currency',
            currency: 'RUB',
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }).format(value);

    }

    // Обновление способа получения заказа

    function updateDelivery() {

        const selectedMethod = checkoutForm.querySelector(
            'input[name="delivery_method"]:checked'
        );

        const isCourier = (
            selectedMethod &&
            selectedMethod.value === 'courier'
        );

        // Показываем или скрываем адрес доставки

        deliveryFields.hidden = !isCourier;

        // Отключаем адресные поля при самовывозе

        addressInputs.forEach(function (input) {

            input.disabled = !isCourier;

        });

        // Рассчитываем стоимость доставки

        const deliveryCost = isCourier ? courierCost : 0;

        const finalPrice = totalPrice + deliveryCost;

        // Обновляем стоимость на странице

        deliveryCostElement.textContent = isCourier
            ? formatPrice(deliveryCost)
            : 'Бесплатно';

        finalPriceElement.textContent = formatPrice(finalPrice);

    }

    // Отслеживаем изменение способа получения

    deliveryMethods.forEach(function (method) {

        method.addEventListener('change', updateDelivery);

    });

    // Первоначальный расчёт при загрузке страницы

    updateDelivery();

});