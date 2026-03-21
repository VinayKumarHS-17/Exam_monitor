from django.urls import path
from . views import home, signup, user_login, verify, exam, log_cheat, submit, rules
urlpatterns=[
path('', home, name='home'),
path("signup/",signup,name='signup'),
path("login/",user_login,name='login'),
path("verify/<int:id>/",verify,name='verify'),
path("exam/",exam,name='exam'),
path("cheat/",log_cheat,name='log_cheat'),
path('submit/', submit, name='submit'),
path("rules/", rules, name="rules"),

]
