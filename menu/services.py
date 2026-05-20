from decimal import Decimal

from django.db import transaction
from django.db.models import (
    Case,
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    IntegerField,
    Sum,
    When,
)

from .models import Ingredient, Order, OrderStatus



# INTERNAL HELPERS

def _recalculate_order_total(order: Order) -> Decimal:
    """
    Обчислює та зберігає суму замовлення одним SQL-запитом.

    Використовує DB-рівневу агрегацію (`SUM(price * quantity)`) замість
    Python-циклу по `order_dishes.all()`

    """
    result = (
        order.order_dishes
        .annotate(
            line_total=ExpressionWrapper(
                F('dish__price') * F('quantity'),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )
        )
        .aggregate(total=Sum('line_total'))['total']
    )
    total = result if result is not None else Decimal('0.00')
    order.total_price = total
    # update_fields запобігає повному UPDATE всіх стовпців
    order.save(update_fields=['total_price'])
    return total



# DASHBOARD SERVICE 

class DashboardService:
    
    #Сервіс для збору агрегованої статистики дашборду.

    

    @staticmethod
    def get_stats() -> dict:
        """
        Повертає словник зі статистикою для рендерингу дашборду.

        dict з ключами:
        total_ingredients, total_dishes, total_orders,
        status_new, status_in_progress, status_ready, status_paid,
        recent_orders
        """
        from .models import Dish

        order_stats = Order.objects.aggregate(
            total_orders=Count('id'),
            status_new=Count(
                Case(When(status=OrderStatus.NEW, then=1), output_field=IntegerField())
            ),
            status_in_progress=Count(
                Case(When(status=OrderStatus.IN_PROGRESS, then=1), output_field=IntegerField())
            ),
            status_ready=Count(
                Case(When(status=OrderStatus.READY, then=1), output_field=IntegerField())
            ),
            status_paid=Count(
                Case(When(status=OrderStatus.PAID, then=1), output_field=IntegerField())
            ),
        )

        return {
            'total_ingredients':  Ingredient.objects.count(),
            'total_dishes':       Dish.objects.count(),
            'total_orders':       order_stats['total_orders'],
            'status_new':         order_stats['status_new'],
            'status_in_progress': order_stats['status_in_progress'],
            'status_ready':       order_stats['status_ready'],
            'status_paid':        order_stats['status_paid'],
            'recent_orders':      Order.objects.prefetch_related('order_dishes__dish').order_by('-created_at')[:5],
        }



# ORDER SERVICE

class OrderService:
    #Сервіс для операцій зі створення та оновлення замовлень.

    @staticmethod
    def create(form, formset) -> Order:
        """
        Атомарно створює нове замовлення разом із рядками страв.

        Алгоритм
    
        1. Зберегти заголовок замовлення (Order) з total_price=0
        2. Прив'язати formset до збереженого order 
        3. Зберегти рядки страв (OrderDish).
        4. Перерахувати total_price через DB-агрегацію.

        """
        with transaction.atomic():
            order: Order = form.save(commit=False)
            order.total_price = Decimal('0.00')
            order.save()

            formset.instance = order
            formset.save()

            _recalculate_order_total(order)

        return order

    @staticmethod
    def update(order: Order, form, formset) -> Order:
        
        #Атомарно оновлює існуюче замовлення та перераховує суму.

       
        with transaction.atomic():
            form.save()
            formset.save()
            _recalculate_order_total(order)

        return order



# INGREDIENT SERVICE


class IngredientService:
    """
    Сервіс для операцій з інгредієнтами.

    Бізнес-правило: інгредієнт не можна видалити, якщо він входить
    до складу хоча б однієї страви. Ця логіка belonged to the View раніше,
    тепер вона ізольована тут і легко тестується.
    """

    @staticmethod
    def can_delete(ingredient: Ingredient) -> bool:
        """
        Перевіряє, чи можна безпечно видалити інгредієнт.

        bool — True якщо інгредієнт не використовується в жодній страві.
        """
        return not ingredient.dish_set.exists()

    @staticmethod
    def delete(ingredient: Ingredient) -> bool:
        """
        Видаляє інгредієнт, якщо він не блокується бізнес-правилом.
        
        bool — True якщо видалено, False якщо заблоковано.
        """
        if not IngredientService.can_delete(ingredient):
            return False
        ingredient.delete()
        return True
