import { productAction } from './utils.js'

class CartManager {
    constructor() {
        this.cartCounter = document.getElementById('cartCounter')
        this.init()
    }

    init() {
        document.addEventListener('click', (e) => {

            // Добавление товара в корзину
            const addBtn = e.target.closest('.add-to-cart-btn')

            if (addBtn) {
                e.preventDefault()
                this.handleAddToCart(addBtn)
                return
            }

            // Управление количеством и удаление товара
            const cartActionBtn = e.target.closest('.js-cart-action')

            if (cartActionBtn) {
                e.preventDefault()
                this.handleCartAction(cartActionBtn)
            }
        })
    }
    showNotification(message) {
        let modal = document.getElementById('cart-notification')

        if (!modal) {
            modal = document.createElement('dialog')
            modal.id = 'cart-notification'
            modal.className = 'cart-notification'

            modal.innerHTML = `
                <button type="button"
                        class="cart-notification-close"
                        aria-label="Закрыть">
                    &times;
                </button>

                <div class="cart-notification-icon">!</div>

                <h3 class="cart-notification-title">
                    Внимание
                </h3>

                <p class="cart-notification-message"></p>

                <button type="button"
                        class="cart-notification-btn">
                    Понятно
                </button>
            `

            modal.setAttribute(
                'aria-label',
                'Уведомление корзины'
            )

            document.body.appendChild(modal)

            modal.querySelector('.cart-notification-close')
                .addEventListener('click', () => modal.close())

            modal.querySelector('.cart-notification-btn')
                .addEventListener('click', () => modal.close())
        }

        modal.querySelector(
            '.cart-notification-message'
        ).textContent = message

        if (!modal.open) {
            modal.showModal()
        }
    }
    async handleAddToCart(button) {
        const url = button.dataset.url

        if (!url || button.disabled) return

        button.disabled = true

        try {
            const data = await productAction(url)

            if (data && data.success) {

                // Обновляем счётчик корзины
                if (this.cartCounter) {
                    this.cartCounter.textContent = data.cart_count
                }

                // Показываем успешное добавление
                const originalHTML = button.innerHTML

                button.classList.replace('btn-primary', 'btn-success')
                button.textContent = 'В корзине ✓'

                setTimeout(() => {
                    button.classList.replace('btn-success', 'btn-primary')
                    button.innerHTML = originalHTML
                    button.disabled = false
                }, 1000)

            } else {

                // Показываем сообщение сервера
                this.showNotification(
                    data?.message || 'Не удалось добавить товар.'
                )

                button.disabled = false
            }

        } catch (error) {
            console.error(
                'Ошибка при добавлении в корзину:',
                error
            )

            this.showNotification('Не удалось добавить товар в корзину.')

            button.disabled = false
        }
    }

    async handleCartAction(button) {
        const url = button.dataset.url

        if (!url || button.disabled) return

        const row = button.closest('tr')

        button.disabled = true

        try {
            const data = await productAction(url)

            if (data && data.success) {

                // Обновляем количество или удаляем товар
                if (row) {
                    if (data.item_quantity === 0) {
                        row.remove()
                    } else {
                        const quantityEl = row.querySelector(
                            '.js-item-quantity'
                        )

                        const itemTotalEl = row.querySelector(
                            '.js-item-total'
                        )

                        if (quantityEl) {
                            quantityEl.textContent =
                                `${data.item_quantity} шт.`
                        }

                        if (itemTotalEl) {
                            itemTotalEl.textContent =
                                data.item_total_price
                        }
                    }
                }

                // Обновляем итоговую стоимость
                const totalPriceEl = document.getElementById(
                    'cart-total-price'
                )

                if (totalPriceEl) {
                    totalPriceEl.textContent = data.cart_total_price
                }

                // Обновляем счётчик корзины
                if (this.cartCounter) {
                    this.cartCounter.textContent = data.cart_count
                }

                // Проверяем, не опустела ли корзина
                if (data.cart_count === 0) {
                    const cartContent = document.getElementById(
                        'cart-content'
                    )

                    const emptyMsg = document.getElementById(
                        'empty-cart-message'
                    )

                    if (cartContent) {
                        cartContent.remove()
                    }

                    if (emptyMsg) {
                        emptyMsg.classList.remove('d-none')
                    }
                }

            } else {

                // Показываем ограничение складского остатка
                this.showNotification(
                    data?.message ||
                    'Не удалось изменить количество товара.'
                )
            }

        } catch (error) {
            console.error(
                'Ошибка при обновлении корзины:',
                error
            )

            this.showNotification('Не удалось обновить корзину.')

        } finally {
            button.disabled = false
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    new CartManager()
})