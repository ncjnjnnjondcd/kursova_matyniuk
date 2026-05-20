#Класи
#SearchMixin     — додає пошук через ?q=keyword у будь-який CBV.
#FormsetMixin    — інкапсулює шаблонний код GET/POST для form + formset.


from django.db.models import Q, QuerySet


class SearchMixin:
   

    search_fields: list[str] = []

    def get_search_query(self) -> str:
        return self.request.GET.get('q', '').strip()

    def apply_search(self, queryset: QuerySet) -> QuerySet:
        """
        Фільтрує QuerySet за пошуковим запитом.

        Динамічно будує ``Q``-об'єкти з `search_fields` та об'єднує їх через OR.
        Якщо ``q`` порожній — повертає оригінальний QuerySet без змін.

        Parameters
       
        queryset : QuerySet
            Базовий QuerySet, до якого застосовується фільтр.

        Returns
        
        QuerySet — відфільтрований (або оригінальний, якщо ``q`` порожній).
        """
        q = self.get_search_query()
        if not q:
            return queryset

        # Composition: будуємо Q-вираз програмно з декларативних search_fields
        combined_query = Q()
        for field in self.search_fields:
            combined_query |= Q(**{field: q})

        return queryset.filter(combined_query).distinct()
