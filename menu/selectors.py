from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404

from .models import Dish, DishIngredient, Ingredient, Order

# INGREDIENT SELECTORS

def get_ingredient_list(q: str = '') -> QuerySet:
   
    qs = Ingredient.objects.all()
    if q:
        qs = qs.filter(
            Q(name__icontains=q) | Q(unit__icontains=q)
        )
    return qs


def get_ingredient_or_404(pk: int) -> Ingredient:
    """Повертає інгредієнт або викидає HTTP 404."""
    return get_object_or_404(Ingredient, pk=pk)


def get_dishes_for_ingredient(ingredient: Ingredient) -> QuerySet:
    return ingredient.dish_set.all()


# DISH SELECTORS


def get_dish_list(q: str = '') -> QuerySet:
    
    #Повертає QuerySet страв із prefetch інгредієнтів.

    
    qs = Dish.objects.prefetch_related('ingredients')
    if q:
        qs = qs.filter(Q(name__icontains=q))
    return qs


def get_dish_or_404(pk: int) -> Dish:
    """Повертає страву або викидає HTTP 404."""
    return get_object_or_404(Dish, pk=pk)


def get_dish_with_ingredients(pk: int) -> Dish:
    
    #Повертає страву з prefetch усіх пов'язаних DishIngredient → Ingredient.

    
    return get_object_or_404(
        Dish.objects.prefetch_related('dish_ingredients__ingredient'),
        pk=pk,
    )



# ORDER SELECTORS


def get_order_list(q: str = '') -> QuerySet:
    """
    Повертає QuerySet замовлень із prefetch рядків страв

    Пошук охоплює: номер столу, статус, назву страви
    `.distinct()` запобігає дублюванню рядків при JOIN по order_dishes
    """
    qs = Order.objects.prefetch_related('order_dishes__dish')
    if q:
        qs = qs.filter(
            Q(table_number__icontains=q)
            | Q(status__icontains=q)
            | Q(order_dishes__dish__name__icontains=q)
        ).distinct()
    return qs


def get_order_or_404(pk: int) -> Order:
    #Повертає замовлення або викидає HTTP 404
    return get_object_or_404(Order, pk=pk)


def get_order_with_dishes(pk: int) -> Order:
    """
    Повертає замовлення з prefetch OrderDish → Dish

    Використовується на сторінці деталей замовлення
    """
    return get_object_or_404(
        Order.objects.prefetch_related('order_dishes__dish'),
        pk=pk,
    )
