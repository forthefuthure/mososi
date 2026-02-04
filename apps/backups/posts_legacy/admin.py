from django.contrib import admin
from . import models


class PostAdmin (admin.ModelAdmin):
    list_display = ("user","title","id")


admin.site.register(models.Post,PostAdmin)
# Register your models here.
