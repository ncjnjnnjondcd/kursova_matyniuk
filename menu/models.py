"""
Сутності

Ingredient      — сировина (назва + одиниця виміру)
Dish            — позиція меню (назва, ціна, час приготування)
DishIngredient  — through-таблиця Dish↔Ingredient (кількість)
OrderStatus     — перерахування статусів замовлення (TextChoices)
Order           — замовлення (стіл, статус, total_price)
OrderDish       — through-таблиця Order↔Dish (кількість порцій)
"""

from django.db import models
from django.utils.translation import gettext_lazy as _



# CHOICES — винесено на рівень модуля для type-safety та reuse


class OrderStatus(models.TextChoices):
    
    #Перерахування допустимих статусів замовлення.


    NEW         = 'new',         _('Нове')
    IN_PROGRESS = 'in_progress', _('Готується')
    READY       = 'ready',       _('Готово')
    PAID        = 'paid',        _('Оплачено')



# INGREDIENT


class Ingredient(models.Model):
    #Представляє один сировинний інгредієнт, доступний у ресторані.


    UNIT_CHOICES = [
        ('г',    'грам'),
        ('кг',   'кілограм'),
        ('мл',   'мілілітр'),
        ('л',    'літр'),
        ('шт',   'штука'),
        ('ч.л.', 'чайна ложка'),
        ('ст.л.','столова ложка'),
    ]

    name = models.CharField(
        max_length=200,
        unique=True,
        verbose_name='Назва',
    )
    unit = models.CharField(
        max_length=20,
        choices=UNIT_CHOICES,
        default='г',
        verbose_name='Одиниця виміру',
    )

    class Meta:
        verbose_name        = 'Інгредієнт'
        verbose_name_plural = 'Інгредієнти'
        ordering            = ['name']

    def __str__(self) -> str:
        """Повертає «Борошно (грам)»."""
        return f"{self.name} ({self.get_unit_display()})"



# DISH


class Dish(models.Model):
    
    #Представляє позицію в меню ресторану.

   

    name = models.CharField(
        max_length=200,
        unique=True,
        verbose_name='Назва страви',
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Ціна (грн)',
    )
    prep_time = models.PositiveIntegerField(
        verbose_name='Час приготування (хв)',
    )
    ingredients = models.ManyToManyField(
        Ingredient,
        through='DishIngredient',
        verbose_name='Інгредієнти',
        blank=True,
    )

    class Meta:
        verbose_name        = 'Страва'
        verbose_name_plural = 'Страви'
        ordering            = ['name']

    def __str__(self) -> str:
        return self.name



# DISH INGREDIENT


class DishIngredient(models.Model):
    #Явна through-таблиця дозволяє зберігати `amount` — кількість
    #інгредієнта у конкретній страві.

    dish = models.ForeignKey(
        Dish,
        on_delete=models.CASCADE,
        related_name='dish_ingredients',
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.CASCADE,
        related_name='dish_ingredients',
    )
    amount = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=1,
        verbose_name='Кількість',
    )

    class Meta:
        verbose_name        = 'Інгредієнт страви'
        verbose_name_plural = 'Інгредієнти страви'
        unique_together     = ('dish', 'ingredient')

    def __str__(self) -> str:
        """Повертає «Борошно — 250 г»."""
        return f"{self.ingredient.name} — {self.amount} {self.ingredient.unit}"



# ORDER


class Order(models.Model):
    """
    Представляє замовлення конкретного столика.

    Lifecycle: NEW → IN_PROGRESS → READY → PAID.

    `total_price` зберігається денормалізовано (не обчислюється при кожному
    читанні) і перераховується через `services.py` після будь-якої зміни страв.
    """

    table_number = models.PositiveIntegerField(
        verbose_name='Номер столу',
    )
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.NEW,
        verbose_name='Статус',
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Час замовлення',
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Останнє оновлення',
    )
    dishes = models.ManyToManyField(
        Dish,
        through='OrderDish',
        verbose_name='Страви',
        blank=True,
    )
    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='Загальна сума (грн)',
    )

    class Meta:
        verbose_name        = 'Замовлення'
        verbose_name_plural = 'Замовлення'
        ordering            = ['-created_at']

    def __str__(self) -> str:
        
        return f"Замовлення #{self.pk} — Стіл {self.table_number}"



# ORDER DISH


class OrderDish(models.Model):
    """
    Through-модель для зв'язку Order ↔ Dish 

    `on_delete=PROTECT` для `dish` — страву не можна видалити з БД,
    поки існують активні замовлення з нею.

    """

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='order_dishes',
    )
    dish = models.ForeignKey(
        Dish,
        on_delete=models.PROTECT,
        related_name='order_dishes',
    )
    quantity = models.PositiveIntegerField(
        default=1,
        verbose_name='Кількість',
    )

    class Meta:
        verbose_name        = 'Страва у замовленні'
        verbose_name_plural = 'Страви у замовленні'
        unique_together     = ('order', 'dish')

    def subtotal(self):
       
        return self.dish.price * self.quantity

    def __str__(self) -> str:
        """Повертає «Борщ × 2»."""
        return f"{self.dish.name} × {self.quantity}"
