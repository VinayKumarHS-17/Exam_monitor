from django.db import models
from django.contrib.auth.models import User


class Question(models.Model):

    question = models.CharField(max_length=500)

    option_a = models.CharField(max_length=200)
    option_b = models.CharField(max_length=200)
    option_c = models.CharField(max_length=200)
    option_d = models.CharField(max_length=200)

    correct = models.CharField(max_length=1)

    def __str__(self):
        return self.question


class Result(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    score = models.IntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.score}"


class CheatLog(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    event = models.CharField(max_length=200)
    count = models.IntegerField(default=1)
    time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.event}  ({self.count} times)"


class EmailOTP(models.Model):

    user = models.OneToOneField(User, on_delete=models.CASCADE)

    otp = models.CharField(max_length=6)

    verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} OTP"
