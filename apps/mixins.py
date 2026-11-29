from typing import Any

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound
from rest_framework.serializers import BaseSerializer


class ViewSetHelperMixin:
    def get_object_or_404(self, queryset: QuerySet[Any], pk: Any) -> Any:
        try:
            return queryset.get(pk=pk)
        except (queryset.model.DoesNotExist, ValueError, TypeError) as exc:
            raise NotFound() from exc

    def get_validated_serializer(
        self,
        serializer_class: type[BaseSerializer[Any]],
        data: Any,
        instance: Any = None,
        partial: bool = False,
    ) -> BaseSerializer[Any]:
        serializer = serializer_class(
            instance=instance,
            data=data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        return serializer