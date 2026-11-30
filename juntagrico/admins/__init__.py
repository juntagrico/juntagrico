from django.contrib import admin, messages
from django.contrib.admin.options import BaseModelAdmin, InlineModelAdmin
from django.core.exceptions import ValidationError
from django.db.models import TextField
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from djrichtextfield.widgets import RichTextWidget
from import_export.admin import ExportMixin

from juntagrico.admins.forms.import_export_form import ExportAssignmentDateRangeForm
from juntagrico.config import Config
from juntagrico.util import addons
from juntagrico.util.redirect import safe_redirect


class BaseAdmin(admin.ModelAdmin):

    def __init__(self, model, admin_site):
        self.inlines = self.inlines or []
        self.inlines.extend(addons.config.get_model_inlines(model))
        super().__init__(model, admin_site)

    def changeform_view(self, request, *args, **kwargs):
        """
        Some checks only run while saving (e.g. in pre_save signals) and raise a ValidationError after the form was valid.
        The admin rolls back the changes: show the error as message instead of a server error.
        """
        try:
            return super().changeform_view(request, *args, **kwargs)
        except ValidationError as error:
            return self.validation_error_response(request, error)

    def delete_view(self, request, *args, **kwargs):
        try:
            return super().delete_view(request, *args, **kwargs)
        except ValidationError as error:
            return self.validation_error_response(request, error)

    def validation_error_response(self, request, error):
        for message in error.messages:
            self.message_user(request, message, messages.ERROR)
        return HttpResponseRedirect(request.get_full_path())

    def _response_post_save(self, request, obj):
        # redirect to previous page if defined
        return safe_redirect(request.GET.get('next')) or super()._response_post_save(request, obj)

    def render_change_form(self, request, context, add=False, change=False, form_url='', obj=None):
        # hide delete button in change view if we want to redirect to previous page as it would not carry the information.
        if 'next' in request.GET:
            context.update({
                'show_delete': False,
            })
        return super().render_change_form(request, context, add, change, form_url, obj)

    def response_delete(self, request: HttpRequest, obj_display: str, obj_id: int) -> HttpResponse:
        # redirect to previous page if defined
        response = super().response_delete(request, obj_display, obj_id)
        return safe_redirect(request.GET.get('next')) or response


def configure_richtext_overrides(admin_class):
    if Config.using_richtext():
        admin_class.formfield_overrides = admin_class.formfield_overrides or {}
        admin_class.formfield_overrides.update({
            TextField: {
                "widget": RichTextWidget(field_settings="juntagrico.admin")
            }
        })


class RichTextAdmin(BaseAdmin):
    def __init__(self, model, admin_site):
        configure_richtext_overrides(self)
        super().__init__(model, admin_site)


class RichTextInlineMixin:
    def __init__(self, parent_model, admin_site):
        configure_richtext_overrides(self)
        super().__init__(parent_model, admin_site)


class OverrideFieldQuerySetMixin:
    def get_form(self, request, obj=None, **kwds):
        form = super().get_form(request, obj, **kwds)
        for field in form.base_fields:
            if hasattr(self, f"get_{field}_queryset"):
                form.base_fields[field].queryset = getattr(self, f"get_{field}_queryset")(request, obj)
        return form


class DateRangeExportMixin(ExportMixin):
    """
    Adds selection of a date range when exporting.
    Use in combination with DateRangeResourceMixin.
    """
    export_form_class = ExportAssignmentDateRangeForm

    def get_export_resource_kwargs(self, request, *args, **kwargs):
        form = kwargs.get('export_form')
        if form:
            kwargs.update(
                start_date=form.cleaned_data['export_start_date'],
                end_date=form.cleaned_data['export_end_date'],
            )
        return kwargs

    @staticmethod
    def get_export_date(post, name):
        return '-'.join([post.get(f"export_{name}_date_{i}") for i in ['year', 'month', 'day']])

    def get_export_filename(self, request, queryset, file_format):
        # add date range to filename
        ext = file_format.get_extension()
        start_date = self.get_export_date(request.POST, 'start')
        end_date = self.get_export_date(request.POST, 'end')
        return f'{super().get_export_filename(request, queryset, file_format)[:-len(ext) - 1]}--{start_date}--{end_date}.{ext}'


class SortableExportMixin(ExportMixin):
    """ Fix to make import-export and sortable admin work together.
    """
    change_list_template = 'adminsortable2/change_list.html'


class CoordinatorBaseMixin(BaseModelAdmin):
    coordinator_permissions = ['view', 'add', 'change', 'delete']

    def check_permission(self, member, obj=None):
        raise NotImplementedError

    def _has_permission(self, request, obj=None, access=None):
        if not hasattr(request.user, 'member'):
            return False
        if access is None or access in self.coordinator_permissions:
            return self.check_permission(request.user.member, obj)
        return False

    def has_module_permission(self, request):
        return self._has_permission(request) or super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return self._has_permission(request, obj, 'view') or super().has_view_permission(request)

    def has_full_view_permission(self, request, obj=None):
        return super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return self._has_permission(request, None, 'add') or super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return self._has_permission(request, obj, 'change') or super().has_change_permission(request)

    def has_delete_permission(self, request, obj=None):
        return self._has_permission(request, obj, 'delete') or super().has_delete_permission(request)


class CoordinatorQuerysetMixin(CoordinatorBaseMixin):
    def get_coordinator_queryset(self, request, qs):
        raise NotImplementedError

    def get_queryset(self, request):
        if self.has_full_view_permission(request):
            return super().get_queryset(request)
        else:
            return self.get_coordinator_queryset(request, super().get_queryset(request))


class AreaCoordinatorBaseMixin(CoordinatorBaseMixin):
    coordinator_access = 'can_modify_jobs'

    def check_permission(self, member, obj=None):
        area = {'area': self.get_area(obj)} if obj else {}
        return member.area_access.filter(**area, **{self.coordinator_access: True}).exists()

    def get_area(self, obj):
        return obj


class AreaCoordinatorMixin(AreaCoordinatorBaseMixin, CoordinatorQuerysetMixin):
    path_to_area = 'pk'

    def get_coordinator_queryset(self, request, qs):
        allowed_areas = request.user.member.coordinated_areas.filter(
            **{f'coordinator_access__{self.coordinator_access}': True}
        )
        return qs.filter(**{f'{self.path_to_area}__in': allowed_areas})


class AreaCoordinatorInlineMixin(InlineModelAdmin, AreaCoordinatorBaseMixin):
    def get_area(self, obj):
        related_modeladmin = self.admin_site._registry.get(type(obj))
        if related_modeladmin is None:
            return None
        return related_modeladmin.get_area(obj)


def can_see_all(user, model):
    return user.has_perm(f'juntagrico.view_{model}') or user.has_perm(f'juntagrico.change_{model}')
