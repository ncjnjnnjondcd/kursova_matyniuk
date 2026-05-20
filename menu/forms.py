from django import forms
from django.forms import inlineformset_factory

from .models import Dish, DishIngredient, Ingredient, Order, OrderDish


def _attrs(**extra) -> dict:
    
    return {'class': 'form-control', **extra}



class IngredientForm(forms.ModelForm):
    """
    ModelForm для створення та редагування Ingredient.

    Django автоматично застосовує валідацію ``unique=True`` на полі ``name``.
    """

    class Meta:
        model  = Ingredient
        fields = ['name', 'unit']
        labels = {
            'name': 'Назва інгредієнта',
            'unit': 'Одиниця виміру',
        }
        widgets = {
            'name': forms.TextInput(attrs=_attrs(placeholder='Наприклад: Борошно')),
            'unit': forms.Select(attrs=_attrs()),
        }



class DishForm(forms.ModelForm):
    """
    ModelForm для заголовкових полів Dish (name, price, prep_time).

    Склад інгредієнтів обробляється окремо через DishIngredientFormSet.
    """

    class Meta:
        model  = Dish
        fields = ['name', 'price', 'prep_time']
        labels = {
            'name':      'Назва страви',
            'price':     'Ціна (грн)',
            'prep_time': 'Час приготування (хв)',
        }
        widgets = {
            'name':      forms.TextInput(attrs=_attrs(placeholder='Наприклад: Борщ')),
            'price':     forms.NumberInput(attrs=_attrs(step='0.01', min='0')),
            'prep_time': forms.NumberInput(attrs=_attrs(min='1')),
        }


class DishIngredientForm(forms.ModelForm):
    """
    ModelForm для одного рядка inline formset (DishIngredient).

    Використовується всередині DishIngredientFormSet.
    """

    class Meta:
        model  = DishIngredient
        fields = ['ingredient', 'amount']
        labels = {
            'ingredient': 'Інгредієнт',
            'amount':     'Кількість',
        }
        widgets = {
            'ingredient': forms.Select(attrs=_attrs()),
            'amount':     forms.NumberInput(attrs=_attrs(step='0.01', min='0.01')),
        }


#: Inline formset: Dish → DishIngredient (один рядок = один інгредієнт страви).

DishIngredientFormSet = inlineformset_factory(
    Dish,
    DishIngredient,
    form=DishIngredientForm,
    extra=1,
    can_delete=True,
)


# ORDER FORMS


class OrderForm(forms.ModelForm):
    """
    ModelForm для заголовкових полів Order (table_number, status).

    `total_price` виключено — воно завжди обчислюється через
    `services.OrderService`, а не вводиться вручну.
    """

    class Meta:
        model  = Order
        fields = ['table_number', 'status']
        labels = {
            'table_number': 'Номер столу',
            'status':       'Статус замовлення',
        }
        widgets = {
            'table_number': forms.NumberInput(attrs=_attrs(min='1')),
            'status':       forms.Select(attrs=_attrs()),
        }


class OrderDishForm(forms.ModelForm):
    """
    ModelForm для одного рядка inline formset (OrderDish).

    Кожен рядок дозволяє вибрати страву та вказати кількість порцій.
    """

    class Meta:
        model  = OrderDish
        fields = ['dish', 'quantity']
        labels = {
            'dish':     'Страва',
            'quantity': 'Кількість',
        }
        widgets = {
            'dish':     forms.Select(attrs=_attrs()),
            'quantity': forms.NumberInput(attrs=_attrs(min='1')),
        }


#: Inline formset: Order → OrderDish (один рядок = одна страва в замовленні).

OrderDishFormSet = inlineformset_factory(
    Order,
    OrderDish,
    form=OrderDishForm,
    extra=1,
    can_delete=True,
)


# SEARCH FORM


class SearchForm(forms.Form):
    """
    Generic пошукова форма (не ModelForm).

    Використовується у всіх List-в'ю через GET-параметр ``?q=``.
    ``required=False`` — порожній рядок показує повний список без помилки.
    """

    q = forms.CharField(
        required=False,
        label='Пошук',
        widget=forms.TextInput(attrs={
            'class':       'form-control search-input',
            'placeholder': '🔍 Пошук...',
        }),
    )
