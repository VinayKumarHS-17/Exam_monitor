from django.contrib import admin
from .models import Question, Result, CheatLog, EmailOTP

admin.site.register(Question)
admin.site.register(Result)
admin.site.register(CheatLog)
admin.site.register(EmailOTP)
