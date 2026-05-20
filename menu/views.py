"""
Безпека

`DELETE_PASSWORD` зчитується із `django.conf.settings` —
більше не захардкоджено у вихідному коді.

Групи View

DashboardView               — агрегована статистика
IngredientListView          — список + пошук
IngredientCreateView        — створення
IngredientUpdateView        — редагування
IngredientDeleteView        — видалення із захистом
DishListView                — список + пошук
DishDetailView              — деталі страви
DishCreateView              — створення + formset
DishUpdateView              — редагування + formset
DishDeleteView              — видалення із паролем
OrderListView               — список + пошук
OrderDetailView             — деталі замовлення
OrderCreateView             — створення + formset + recalculate
OrderUpdateView             — редагування + formset + recalculate
OrderDeleteView             — видалення
"""

from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views import View

from .forms import (
    DishForm,
    DishIngredientFormSet,
    IngredientForm,
    OrderDishFormSet,
    OrderForm,
    SearchForm,
)
from .mixins import SearchMixin
from .selectors import (
    get_dish_list,
    get_dish_or_404,
    get_dish_with_ingredients,
    get_dishes_for_ingredient,
    get_ingredient_list,
    get_ingredient_or_404,
    get_order_list,
    get_order_or_404,
    get_order_with_dishes,
)
from .services import DashboardService, IngredientService, OrderService



# DASHBOARD


class DashboardView(View):
    """
    Головний дашборд — агрегована статистика системи.

    URL: ``/``  (name: ``dashboard``)

    Делегує збір статистики до ``DashboardService.get_stats()``,
    який виконує мінімальну кількість SQL-запитів (2: один aggregate + один select).
    """

    template_name = 'menu/dashboard.html'

    def get(self, request):
        #Рендерить дашборд з агрегованою статистикою.
        context = DashboardService.get_stats()
        return render(request, self.template_name, context)



# INGREDIENTS


class IngredientListView(SearchMixin, View):
    """
    Список інгредієнтів із пошуком.

    URL: ``/ingredients/``  (name: ``ingredient_list``)

    `SearchMixin` надає метод `apply_search()` та `get_search_query()`.
    `search_fields` декларує, по яких полях шукати — без зміни цього класу
    можна додати нові поля пошуку.
    """

    template_name  = 'menu/ingredient_list.html'
    search_fields  = ['name__icontains', 'unit__icontains']

    def get(self, request):
        #Повертає відфільтрований список інгредієнтів.
        qs = self.apply_search(get_ingredient_list())
        return render(request, self.template_name, {
            'ingredients': qs,
            'search_form': SearchForm(request.GET),
            'q':           self.get_search_query(),
        })


class IngredientCreateView(View):
    
    #Створення нового інгредієнта.

    

    template_name = 'menu/ingredient_form.html'

    def get(self, request):
        return render(request, self.template_name, {
            'form':   IngredientForm(),
            'action': 'Додати',
        })

    def post(self, request):
        form = IngredientForm(request.POST)
        if form.is_valid():
            ingredient = form.save()
            messages.success(request, f'Інгредієнт «{ingredient.name}» успішно додано.')
            return redirect('ingredient_list')
        return render(request, self.template_name, {'form': form, 'action': 'Додати'})


class IngredientUpdateView(View):
    

    template_name = 'menu/ingredient_form.html'

    def get(self, request, pk):
        ingredient = get_ingredient_or_404(pk)
        return render(request, self.template_name, {
            'form':       IngredientForm(instance=ingredient),
            'ingredient': ingredient,
            'action':     'Редагувати',
        })

    def post(self, request, pk):
        ingredient = get_ingredient_or_404(pk)
        form = IngredientForm(request.POST, instance=ingredient)
        if form.is_valid():
            form.save()
            messages.success(request, f'Інгредієнт «{ingredient.name}» успішно оновлено.')
            return redirect('ingredient_list')
        return render(request, self.template_name, {
            'form':       form,
            'ingredient': ingredient,
            'action':     'Редагувати',
        })


class IngredientDeleteView(View):
    
   #Видалення інгредієнта із захистом бізнес-правила.

    #Бізнес-правило делеговано до ``IngredientService.delete()``:
    #якщо інгредієнт входить до страв — видалення блокується.
    

    template_name = 'menu/ingredient_confirm_delete.html'

    def get(self, request, pk):
        ingredient   = get_ingredient_or_404(pk)
        dishes_using = get_dishes_for_ingredient(ingredient)
        return render(request, self.template_name, {
            'ingredient':   ingredient,
            'dishes_using': dishes_using,
        })

    def post(self, request, pk):
        ingredient = get_ingredient_or_404(pk)
        name       = ingredient.name
        deleted    = IngredientService.delete(ingredient)
        if deleted:
            messages.success(request, f'Інгредієнт «{name}» видалено.')
        else:
            messages.error(
                request,
                f'Неможливо видалити «{name}» — він використовується у стравах.',
            )
        return redirect('ingredient_list')



# DISHES


class DishListView(SearchMixin, View):
    
    #Список страв із пошуком.

   

    template_name = 'menu/dish_list.html'
    search_fields = ['name__icontains']

    def get(self, request):
        qs = self.apply_search(get_dish_list())
        return render(request, self.template_name, {
            'dishes':      qs,
            'search_form': SearchForm(request.GET),
            'q':           self.get_search_query(),
        })


class DishDetailView(View):
    
    #Сторінка деталей страви (read-only).


    template_name = 'menu/dish_detail.html'

    def get(self, request, pk):
        dish = get_dish_with_ingredients(pk)
        return render(request, self.template_name, {'dish': dish})


class DishCreateView(View):
    
    #Створення страви разом із рядками інгредієнтів (inline formset).


    template_name = 'menu/dish_form.html'

    def get(self, request):
        return render(request, self.template_name, {
            'form':    DishForm(),
            'formset': DishIngredientFormSet(),
            'action':  'Додати страву',
        })

    def post(self, request):
        form    = DishForm(request.POST)
        formset = DishIngredientFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            dish             = form.save()
            formset.instance = dish
            formset.save()
            messages.success(request, f'Страву «{dish.name}» успішно додано.')
            return redirect('dish_detail', pk=dish.pk)
        return render(request, self.template_name, {
            'form':    form,
            'formset': formset,
            'action':  'Додати страву',
        })


class DishUpdateView(View):

    #Редагування страви та складу інгредієнтів.

    template_name = 'menu/dish_form.html'

    def get(self, request, pk):
        dish = get_dish_or_404(pk)
        return render(request, self.template_name, {
            'form':    DishForm(instance=dish),
            'formset': DishIngredientFormSet(instance=dish),
            'dish':    dish,
            'action':  'Редагувати страву',
        })

    def post(self, request, pk):
        dish    = get_dish_or_404(pk)
        form    = DishForm(request.POST, instance=dish)
        formset = DishIngredientFormSet(request.POST, instance=dish)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, f'Страву «{dish.name}» оновлено.')
            return redirect('dish_detail', pk=dish.pk)
        return render(request, self.template_name, {
            'form':    form,
            'formset': formset,
            'dish':    dish,
            'action':  'Редагувати страву',
        })


class DishDeleteView(View):
   
    #Видалення страви після введення пароля підтвердження.
    #Пароль зчитується із `settings.DELETE_PASSWORD` (не хардкод у коді!).
    #Неправильний пароль → re-render з `password_error=True`.


    template_name = 'menu/dish_confirm_delete.html'

    def get(self, request, pk):
        dish = get_dish_or_404(pk)
        return render(request, self.template_name, {'dish': dish})

    def post(self, request, pk):
        dish    = get_dish_or_404(pk)
        entered = request.POST.get('delete_password', '').strip()

        # Пароль береться з settings — змінюється без зміни коду (IoC)
        if entered != settings.DELETE_PASSWORD:
            return render(request, self.template_name, {
                'dish':           dish,
                'password_error': True,
            })

        name = dish.name
        dish.delete()
        messages.success(request, f'Страву «{name}» видалено.')
        return redirect('dish_list')



# ORDERS


class OrderListView(SearchMixin, View):
    
    #Список замовлень із пошуком по номеру столу, статусу та назві страви.


    template_name = 'menu/order_list.html'
    search_fields = [
        'table_number__icontains',
        'status__icontains',
        'order_dishes__dish__name__icontains',
    ]

    def get(self, request):
        qs = self.apply_search(get_order_list())
        return render(request, self.template_name, {
            'orders':      qs,
            'search_form': SearchForm(request.GET),
            'q':           self.get_search_query(),
        })


class OrderDetailView(View):
    
    #Сторінка деталей замовлення (read-only).


    template_name = 'menu/order_detail.html'

    def get(self, request, pk):
        order = get_order_with_dishes(pk)
        return render(request, self.template_name, {'order': order})


class OrderCreateView(View):
    #Створення замовлення разом із рядками страв.
    #POST делегується до ``OrderService.create()``, який атомарно:
    #1. Зберігає Order.
    #2. Зберігає OrderDish рядки.
    #3. Перераховує total_price через DB-агрегацію.
    

    template_name = 'menu/order_form.html'

    def get(self, request):
        return render(request, self.template_name, {
            'form':    OrderForm(),
            'formset': OrderDishFormSet(),
            'action':  'Нове замовлення',
        })

    def post(self, request):
        form    = OrderForm(request.POST)
        formset = OrderDishFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            # Вся бізнес-логіка ізольована в сервісі (DI/IoC)
            order = OrderService.create(form, formset)
            messages.success(request, f'Замовлення #{order.pk} створено.')
            return redirect('order_detail', pk=order.pk)
        return render(request, self.template_name, {
            'form':    form,
            'formset': formset,
            'action':  'Нове замовлення',
        })


class OrderUpdateView(View):
    
    #Редагування замовлення: стіл, статус, список страв.
    #POST делегується до ``OrderService.update()``.

    template_name = 'menu/order_form.html'

    def get(self, request, pk):
        order = get_order_or_404(pk)
        return render(request, self.template_name, {
            'form':    OrderForm(instance=order),
            'formset': OrderDishFormSet(instance=order),
            'order':   order,
            'action':  'Редагувати замовлення',
        })

    def post(self, request, pk):
        order   = get_order_or_404(pk)
        form    = OrderForm(request.POST, instance=order)
        formset = OrderDishFormSet(request.POST, instance=order)
        if form.is_valid() and formset.is_valid():
            OrderService.update(order, form, formset)
            messages.success(request, f'Замовлення #{order.pk} оновлено.')
            return redirect('order_detail', pk=order.pk)
        return render(request, self.template_name, {
            'form':    form,
            'formset': formset,
            'order':   order,
            'action':  'Редагувати замовлення',
        })


class OrderDeleteView(View):

    #Видалення замовлення після підтвердження.
    #Каскадне видалення OrderDish рядків виконується автоматично
    #через `on_delete=CASCADE` на FK.


    template_name = 'menu/order_confirm_delete.html'

    def get(self, request, pk):
        order = get_order_or_404(pk)
        return render(request, self.template_name, {'order': order})

    def post(self, request, pk):
        order  = get_order_or_404(pk)
        pk_num = order.pk
        order.delete()
        messages.success(request, f'Замовлення #{pk_num} видалено.')
        return redirect('order_list')
