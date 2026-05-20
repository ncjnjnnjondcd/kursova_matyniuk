"""
menu/tests/test_main.py
=======================
10 ключових тестів, що покривають усі шари системи:
    - Models  (2 тести)
    - Services(2 тести)
    - Selectors(2 тести)
    - Views   (4 тести)
"""

from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from menu.models import Dish, DishIngredient, Ingredient, Order, OrderDish, OrderStatus
from menu.selectors import get_dish_or_404, get_ingredient_list
from menu.services import IngredientService, OrderService, _recalculate_order_total


def make_ingredient(name="Борошно", unit="г"):
    return Ingredient.objects.create(name=name, unit=unit)

def make_dish(name="Борщ", price="120.00", prep_time=30):
    return Dish.objects.create(name=name, price=Decimal(price), prep_time=prep_time)

def make_order(table_number=1, status=OrderStatus.NEW):
    return Order.objects.create(table_number=table_number, status=status)


class IngredientModelTest(TestCase):
    def test_str_and_unique(self):
        """
        __str__ повертає «Назва (одиниця)»;
        спроба створити дублікат name → IntegrityError.
        """
        ing = make_ingredient(name="Сіль", unit="г")
        self.assertIn("Сіль", str(ing))

        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            make_ingredient(name="Сіль", unit="г")


class OrderDishSubtotalTest(TestCase):
    def test_subtotal_calculation(self):
        """subtotal() = dish.price × quantity без запитів до БД."""
        dish = make_dish(price="50.00")
        order = make_order()
        od = OrderDish(order=order, dish=dish, quantity=3)
        self.assertEqual(od.subtotal(), Decimal("150.00"))


class RecalculateTotalTest(TestCase):
    def test_total_price_recalculated_correctly(self):
        """
        _recalculate_order_total() рахує SUM(price × quantity)
        та зберігає результат у order.total_price.
        """
        dish1 = make_dish(name="Борщ",     price="100.00")
        dish2 = make_dish(name="Вареники", price="80.00")
        order = make_order()
        OrderDish.objects.create(order=order, dish=dish1, quantity=2)  # 200
        OrderDish.objects.create(order=order, dish=dish2, quantity=1)  # 80
        _recalculate_order_total(order)
        order.refresh_from_db()
        self.assertEqual(order.total_price, Decimal("280.00"))


class IngredientServiceDeleteTest(TestCase):
    def test_cannot_delete_used_ingredient(self):
        """Інгредієнт, що входить до страви, не видаляється — повертає False."""
        ing  = make_ingredient(name="Масло")
        dish = make_dish(name="Пиріг")
        DishIngredient.objects.create(dish=dish, ingredient=ing, amount=100)

        result = IngredientService.delete(ing)
        self.assertFalse(result)
        self.assertTrue(Ingredient.objects.filter(pk=ing.pk).exists())

    def test_can_delete_free_ingredient(self):
        """Вільний інгредієнт видаляється — повертає True."""
        ing = make_ingredient(name="Кріп")
        result = IngredientService.delete(ing)
        self.assertTrue(result)
        self.assertFalse(Ingredient.objects.filter(pk=ing.pk).exists())


class GetIngredientListTest(TestCase):
    def test_search_filters_by_name(self):
        """get_ingredient_list(q=...) повертає тільки збіги."""
        make_ingredient(name="Борошно", unit="г")
        make_ingredient(name="Молоко",  unit="л")

        result = get_ingredient_list(q="Борошно")
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().name, "Борошно")


class GetDishOr404Test(TestCase):
    def test_raises_404_for_nonexistent_pk(self):
        """get_dish_or_404 генерує Http404 для неіснуючого pk."""
        from django.http import Http404
        with self.assertRaises(Http404):
            get_dish_or_404(99999)


class DashboardViewTest(TestCase):
    def test_dashboard_returns_200(self):
        """GET / → HTTP 200 з коректним шаблоном."""
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "menu/dashboard.html")


class IngredientListViewTest(TestCase):
    def test_search_filters_in_view(self):
        """GET /ingredients/?q=Сіль повертає лише Сіль."""
        make_ingredient(name="Сіль",    unit="г")
        make_ingredient(name="Перець",  unit="г")
        response = self.client.get(reverse("ingredient_list"), {"q": "Сіль"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["ingredients"].count(), 1)


class IngredientCreateViewTest(TestCase):
    def test_post_valid_creates_ingredient(self):
        """POST /ingredients/add/ зі валідними даними створює інгредієнт."""
        response = self.client.post(
            reverse("ingredient_add"),
            {"name": "Цукор", "unit": "г"},
        )
        self.assertTrue(Ingredient.objects.filter(name="Цукор").exists())
        self.assertRedirects(response, reverse("ingredient_list"))


class DishDeleteViewTest(TestCase):
    def test_correct_password_deletes_dish(self):
        """POST /dishes/<pk>/delete/ з правильним паролем видаляє страву."""
        from django.conf import settings
        dish = make_dish(name="Деруни")
        response = self.client.post(
            reverse("dish_delete", args=[dish.pk]),
            {"delete_password": settings.DELETE_PASSWORD},
        )
        self.assertFalse(Dish.objects.filter(pk=dish.pk).exists())
        self.assertRedirects(response, reverse("dish_list"))
