from django.contrib import admin
from . import models

admin.site.register(models.Message)
admin.site.register(models.Link)
# Register your models here.
