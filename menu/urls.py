from django.urls import path
from . import views

urlpatterns = [
    #  Dashboard 
    path('', views.DashboardView.as_view(), name='dashboard'),

    #  Ingredients
    path('ingredients/', views.IngredientListView.as_view(), name='ingredient_list'),
    path('ingredients/add/', views.IngredientCreateView.as_view(), name='ingredient_add'),
    path('ingredients/<int:pk>/edit/', views.IngredientUpdateView.as_view(), name='ingredient_edit'),
    path('ingredients/<int:pk>/delete/', views.IngredientDeleteView.as_view(), name='ingredient_delete'),

    #  Dishes
    path('dishes/', views.DishListView.as_view(), name='dish_list'),
    path('dishes/add/', views.DishCreateView.as_view(), name='dish_add'),
    path('dishes/<int:pk>/', views.DishDetailView.as_view(), name='dish_detail'),
    path('dishes/<int:pk>/edit/', views.DishUpdateView.as_view(), name='dish_edit'),
    path('dishes/<int:pk>/delete/', views.DishDeleteView.as_view(), name='dish_delete'),

    #  Orders 
    path('orders/', views.OrderListView.as_view(), name='order_list'),
    path('orders/add/', views.OrderCreateView.as_view(), name='order_add'),
    path('orders/<int:pk>/', views.OrderDetailView.as_view(), name='order_detail'),
    path('orders/<int:pk>/edit/', views.OrderUpdateView.as_view(), name='order_edit'),
    path('orders/<int:pk>/delete/', views.OrderDeleteView.as_view(), name='order_delete'),
]
