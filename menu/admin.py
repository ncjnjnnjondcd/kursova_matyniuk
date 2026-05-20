from django.contrib import admin

from .models import Dish, DishIngredient, Ingredient, Order, OrderDish


class DishIngredientInline(admin.TabularInline):
    

    model = DishIngredient
    extra = 1


class OrderDishInline(admin.TabularInline):
    

    model = OrderDish
    extra = 1


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display  = ('name', 'unit')
    search_fields = ('name',)
    ordering      = ('name',)


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display  = ('name', 'price', 'prep_time')
    search_fields = ('name',)
    ordering      = ('name',)
    inlines       = [DishIngredientInline]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display  = ('pk', 'table_number', 'status', 'total_price', 'created_at')
    list_filter   = ('status',)
    search_fields = ('table_number',)
    ordering      = ('-created_at',)
    inlines       = [OrderDishInline]
