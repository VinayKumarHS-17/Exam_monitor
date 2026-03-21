import random
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.conf import settings
from django.shortcuts import render,redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate,login,logout
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.http import JsonResponse
from .models import Question,CheatLog,EmailOTP, Result
from datetime import timedelta
from django.utils.timezone import now
from django.core.mail import EmailMultiAlternatives
from django.conf import settings







def home(request):
    return render(request,"index.html")

@login_required
def rules(request):
    if request.method == "POST":
        request.session["rules_seen"] = True
        return redirect("exam")
    return render(request, "rules.html")


def signup(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists ❌")
            return redirect("signup")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered ❌")
            return redirect("signup")

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        otp = str(random.randint(100000, 999999))

        EmailOTP.objects.update_or_create(
            user=user,
            defaults={
                "otp": otp,
                "verified": False,
                "created_at": now()
            }
        )

        # ----------- EMAIL HTML DESIGN INSIDE VIEW -----------
        subject = "🔐 Verify Your Email - OTP"

        html_content = f"""
        <div style="font-family:Arial, sans-serif; background:linear-gradient(135deg,#6a11cb,#2575fc); padding:30px;">
            <div style="max-width:500px; margin:auto; background:white; padding:25px; border-radius:12px; text-align:center; box-shadow:0 8px 20px rgba(0,0,0,0.2);">

                <h2 style="color:#2575fc; margin-bottom:10px;">Exam monitor System - Email Verification</h2>

                <p style="font-size:16px; color:#333;">Hi <b>{user.username}</b> 👋</p>

                <p style="color:#555;">Use the OTP below to verify your account:</p>

                <div style="margin:20px 0;">
                    <span style="display:inline-block; font-size:28px; letter-spacing:5px; background:#2575fc; color:white; padding:12px 25px; border-radius:8px;">
                        {otp}
                    </span>
                </div>

                <p style="color:#999; font-size:14px;">⏳ This OTP is valid for 5 minutes</p>

                <hr style="margin:20px 0; border:none; border-top:1px solid #eee;">

                <p style="font-size:12px; color:#aaa;">
                    If you didn't request this, please ignore this email.
                </p>

            </div>
        </div>
        """

        email_message = EmailMultiAlternatives(
            subject,
            "",
            settings.EMAIL_HOST_USER,
            [user.email]
        )

        email_message.attach_alternative(html_content, "text/html")
        email_message.send()
        # -----------------------------------------------------

        return redirect("verify", id=user.id)

    return render(request, "signup.html")


# def signup(request):
#     if request.method == "POST":
#         print("STEP 1: POST RECEIVED")

#         username = request.POST.get("username")
#         email = request.POST.get("email")
#         password = request.POST.get("password")

#         print("STEP 2:", username, email)

#         if User.objects.filter(username=username).exists():
#             print("USERNAME EXISTS")
#             messages.error(request, "Username already exists ❌")
#             return redirect("signup")

#         user = User.objects.create_user(
#             username=username,
#             email=email,
#             password=password
#         )

#         print("STEP 3: USER CREATED", user.id)

#         otp = str(random.randint(100000, 999999))
#         EmailOTP.objects.create(user=user, otp=otp)

#         print("STEP 4: OTP CREATED", otp)

#         try:
#             send_mail(
#                 "OTP Test",
#                 f"OTP: {otp}",
#                 settings.EMAIL_HOST_USER,
#                 [email],
#                 fail_silently=False,
#             )
#             print("STEP 5: EMAIL SENT")
#         except Exception as e:
#             print("❌ EMAIL ERROR:", e)
#             messages.error(request, "Email failed ❌")
#             return redirect("signup")

#         print("STEP 6: REDIRECTING")

#         return redirect("verify", id=user.id)

#     return render(request, "signup.html")


def verify(request, id):
    if request.method == "POST":
        otp_entered = request.POST.get("otp").strip()

        otp_obj = EmailOTP.objects.filter(user_id=id).order_by('-created_at').first()

        if not otp_obj:
            messages.error(request, "OTP not found ❌")
            return redirect("signup")

        if now() > otp_obj.created_at + timedelta(minutes=5):
            messages.error(request, "OTP expired ⏰")
            return redirect("login")

        if otp_obj.otp.strip() == otp_entered:
            otp_obj.verified = True
            otp_obj.save()

            user = User.objects.get(id=id)
            login(request, user)

            return redirect("rules")

        else:
            messages.error(request, "Invalid OTP ❌")

    return render(request, "verify.html")



def resend_otp(request, id):
    user = User.objects.get(id=id)

    otp = str(random.randint(100000, 999999))

    EmailOTP.objects.update_or_create(
        user=user,
        defaults={
            "otp": otp,
            "verified": False,
            "created_at": now()
        }
    )

    send_mail(
        "Resend OTP",
        f"Your new OTP is {otp}",
        settings.EMAIL_HOST_USER,
        [user.email],
    )

    return redirect("verify", id=id)





def user_login(request):
    if request.user.is_authenticated:
        return redirect("rules")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is None:
            messages.error(request, "Invalid username or password ❌")
            return redirect("login")

        otp = str(random.randint(100000, 999999))

        EmailOTP.objects.update_or_create(
            user=user,
            defaults={
                "otp": otp,
                "verified": False,
                "created_at": now()
            }
        )

        send_mail(
            "Login OTP",
            f"Your OTP is {otp}",
            settings.EMAIL_HOST_USER,
            [user.email],
            fail_silently=False,
        )

        return redirect("verify", id=user.id)

    return render(request, "login.html")




@login_required(login_url='/login')
def exam(request):

    if not request.session.get("questions"):
        questions = list(Question.objects.values_list("id", flat=True))
        random.shuffle(questions)
        request.session["questions"] = questions[:20]

    question_ids = request.session["questions"]
    questions = Question.objects.filter(id__in=question_ids)

    return render(request, "exam.html", {
        "questions": questions
    })




@login_required
def log_cheat(request):
    if request.method == "POST":

        event = request.POST.get("event")

        cheat, created = CheatLog.objects.get_or_create(
            user=request.user,
            event=event
        )

        if not created:
            cheat.count += 1
            cheat.save()

        return JsonResponse({
            "status": "ok",
            "count": cheat.count
        })




@login_required
def submit(request):
    if request.method == "POST":

        questions = Question.objects.all()
        score = 0
        total = questions.count()

        for q in questions:
            selected = request.POST.get(str(q.id))

            if selected and selected.upper() == q.correct.upper():
                score += 1

        # Save result
        Result.objects.update_or_create(
            user=request.user,
            defaults={"score": score}
        )

        return render(request, "result.html", {
            "score": score,
            "total": total,
            "user": request.user
        })
        
     # ✅ HANDLE GET REQUEST
    return redirect("exam")


from django.contrib.auth import logout

def user_logout(request):
    logout(request)
    return redirect("login")


        
        
#multiple questions upload with answer key like (A,B,C,D) like this using for loop and save to database 20 questions using admin panel

# questions=[
#     {
#         "question":"What is the capital of France?",
#         "option_a":"Berlin",
#         "option_b":"Madrid",
#         "option_c":"Paris",
#         "option_d":"Rome",
#         "correct":"C"
#     },
#     {
#         "question":"Which planet is known as the Red Planet?",
#         "option_a":"Earth",
#         "option_b":"Mars",
#         "option_c":"Jupiter",
#         "option_d":"Saturn",
#         "correct":"B"
#     },
#     {
#         "question":"What is the largest mammal?",
#         "option_a":"Elephant",
#         "option_b":"Blue Whale",
#         "option_c":"Giraffe",
#         "option_d":"Hippopotamus",
#         "correct":"B"
#     },
#     {
#         "question":"Who wrote 'Romeo and Juliet'?",
#         "option_a":"William Shakespeare",
#         "option_b":"Charles Dickens",
#         "option_c":"Jane Austen",
#         "option_d":"Mark Twain",
#         "correct":"A"
#     },
#     {
#         "question":"What is the chemical symbol for water?",
#         "option_a":"O2",
#         "option_b":"H2O",
#         "option_c":"CO2",
#         "option_d":"NaCl",
#         "correct":"B"
#     },
#     {
#         "question":"Which country is known as the Land of the Rising Sun?",
#         "option_a":"China",
#         "option_b":"Japan",
#         "option_c":"South Korea",
#         "option_d":"Thailand",
#         "correct":"B"
#     },
#     {
#         "question":"What is the smallest prime number?",
#         "option_a":"0",
#         "option_b":"1",
#         "option_c":"2",
#         "option_d":"3",
#         "correct":"C"
#     },
#     {
#         "question":"Who painted the Mona Lisa?",
#         "option_a":"Leonardo da Vinci",
#         "option_b":"Pablo Picasso",
#         "option_c":"Vincent van Gogh",
#         "option_d":"Claude Monet",
#         "correct":"A"
#     },
#     {
#         "question":"What is the largest ocean on Earth?",
#         "option_a":"Atlantic Ocean",
#         "option_b":"Indian Ocean",
#         "option_c":"Arctic Ocean",
#         "option_d":"Pacific Ocean",
#         "correct":"D"
#     },
#     {
#         "question":"Which gas do plants absorb from the atmosphere?",
#         "option_a":"Oxygen",
#         "option_b":"Carbon Dioxide",
#         "option_c":"Nitrogen",
#         "option_d":"Hydrogen",
#         "correct":"B"
#     },
#     {
#     "question":"Who is the author of 'Harry Potter' series?",
#         "option_a":"J.K. Rowling",  
#         "option_b":"J.R.R. Tolkien",
#         "option_c":"George R.R. Martin",
#         "option_d":"C.S. Lewis",
#         "correct":"A"
#     },
#     {
#         "question":"What is the largest planet in our solar system?",
#         "option_a":"Earth",
#         "option_b":"Jupiter",
#         "option_c":"Saturn",
#         "option_d":"Neptune",
#         "correct":"B"
#     },
#     {
#         "question":"Which element has the chemical symbol 'Fe'?",
#         "option_a":"Gold",
#         "option_b":"Iron",
#         "option_c":"Silver",
#         "option_d":"Copper",
#         "correct":"B"
#     },
#     {
#         "question":"Who is known as the Father of Computers?",
#         "option_a":"Alan Turing",
#         "option_b":"Charles Babbage",
#         "option_c":"Bill Gates",
#         "option_d":"Steve Jobs",
#         "correct":"B"
#     },
#     {
#         "question":"What is the capital city of Australia?",
#         "option_a":"Sydney",
#         "option_b":"Melbourne",
#         "option_c":"Canberra",
#         "option_d":"Brisbane",
#         "correct":"C"
#     },
#     {
#         "question":"Which organ in the human body is responsible for pumping blood?",
#         "option_a":"Liver",
#         "option_b":"Brain",
#         "option_c":"Heart",
#         "option_d":"Lungs",
#         "correct":"C"
#     },
#     {
#         "question":"Who discovered penicillin?",
#         "option_a":"Marie Curie",
#         "option_b":"Alexander Fleming",
#         "option_c":"Louis Pasteur",
#         "option_d":"Isaac Newton",
#         "correct":"B"
#     },
#     {
#         "question":"What is the largest desert in the world?",
#         "option_a":"Sahara Desert",
#         "option_b":"Gobi Desert",
#         "option_c":"Kalahari Desert",
#         "option_d":"Antarctic Desert",
#         "correct":"D"
#     },
#     {
#         "question":"Which country is famous for the Eiffel Tower?",
#         "option_a":"Italy",
#         "option_b":"France",
#         "option_c":"Spain",
#         "option_d":"Germany",
#         "correct":"B"
#     },
#     {
#         "question":"What is the chemical symbol for gold?",
#         "option_a":"Ag",
#         "option_b":"Au",
#         "option_c":"Gd",
#         "option_d":"Go",
#         "correct":"B"
#     },    
# ]

# for q in questions:
#     Question.objects.create(
#         question=q["question"],
#         option_a=q["option_a"],
#         option_b=q["option_b"],
#         option_c=q["option_c"],
#         option_d=q["option_d"],
#         correct=q["correct"]
#     )
    
    