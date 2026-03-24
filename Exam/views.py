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
        request.session["exam_started"] = True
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
        
        request.session["exam_started"] = False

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

        # ✅ CLEAR SESSION QUESTIONS
        request.session.flush()

        return render(request, "result.html", {
            "score": score,
            "total": total,
            "user": request.user
        })

    return redirect("exam")



from django.contrib.auth import logout

def user_logout(request):
    logout(request)
    return redirect("login")


        
        
#multiple questions upload with answer key like (A,B,C,D) like this using for loop and save to database 20 questions using admin panel

# questions = [

#     {
#         "question": "Choose the word closest in meaning to 'Resilient.'",
#         "option_a": "Weak",
#         "option_b": "Fragile",
#         "option_c": "Adaptable",
#         "option_d": "Rigid",
#         "correct": "C"
#     },
#     {
#         "question": "Which organization releases the World Economic Outlook?",
#         "option_a": "World Bank",
#         "option_b": "IMF",
#         "option_c": "WTO",
#         "option_d": "UNDP",
#         "correct": "B"
#     },
#     {
#         "question": "The Union Budget 2026–27 of India emphasized which vision for national development?",
#         "option_a": "Digital India 2030",
#         "option_b": "Make in India 2.0",
#         "option_c": "Viksit Bharat",
#         "option_d": "Skill India",
#         "correct": "C"
#     },
#     {
#         "question": "Which company developed ChatGPT?",
#         "option_a": "Google",
#         "option_b": "Meta",
#         "option_c": "OpenAI",
#         "option_d": "Microsoft",
#         "correct": "C"
#     },
#     {
#         "question": "Which country recently joined the BRICS group in the expansion phase?",
#         "option_a": "Saudi Arabia",
#         "option_b": "Spain",
#         "option_c": "Italy",
#         "option_d": "Canada",
#         "correct": "A"
#     },
#     {
#         "question": "Choose the correct meaning of the idiom 'Burn the midnight oil.'",
#         "option_a": "Waste electricity",
#         "option_b": "Work late into the night",
#         "option_c": "Sleep early",
#         "option_d": "Start a fire",
#         "correct": "B"
#     },
#     {
#         "question": "Choose the correct meaning of 'Procrastinate.'",
#         "option_a": "Delay tasks",
#         "option_b": "Complete quickly",
#         "option_c": "Plan carefully",
#         "option_d": "Work efficiently",
#         "correct": "A"
#     },
#     {
#         "question": "Identify the correctly spelled word.",
#         "option_a": "Perserverance",
#         "option_b": "Perseverence",
#         "option_c": "Perseverance",
#         "option_d": "Persevarance",
#         "correct": "C"
#     },
#     {
#         "question": "Identify the part of speech of the word 'Quickly'.",
#         "option_a": "Adjective",
#         "option_b": "Verb",
#         "option_c": "Adverb",
#         "option_d": "Noun",
#         "correct": "C"
#     },
#     {
#         "question": "A sum of ₹5000 amounts to ₹6050 in 2 years at compound interest. The rate of interest is:",
#         "option_a": "8%",
#         "option_b": "10%",
#         "option_c": "12%",
#         "option_d": "15%",
#         "correct": "B"
#     },
#     {
#         "question": "A train 150 m long crosses a pole in 10 seconds. Its speed is:",
#         "option_a": "45 km/h",
#         "option_b": "54 km/h",
#         "option_c": "60 km/h",
#         "option_d": "72 km/h",
#         "correct": "B"
#     },
#     {
#         "question": "The probability of getting a head when tossing a fair coin three times is:",
#         "option_a": "1/2",
#         "option_b": "3/8",
#         "option_c": "1/8",
#         "option_d": "1/4",
#         "correct": "B"
#     },
#     {
#         "question": "If 12 men complete a work in 15 days, how many men are needed to complete it in 10 days?",
#         "option_a": "15",
#         "option_b": "18",
#         "option_c": "20",
#         "option_d": "22",
#         "correct": "B"
#     },
#     {
#         "question": "The headquarters of the International Monetary Fund (IMF) is located in:",
#         "option_a": "Geneva",
#         "option_b": "Washington D.C.",
#         "option_c": "New York",
#         "option_d": "London",
#         "correct": "B"
#     },
#     {
#         "question": "Choose the word that best completes the sentence: The professor's explanation was so ___ that everyone understood the complex theory.",
#         "option_a": "Ambiguous",
#         "option_b": "Lucid",
#         "option_c": "Obscure",
#         "option_d": "Vague",
#         "correct": "B"
#     },
#     {
#         "question": "GST in India was implemented in which year?",
#         "option_a": "2015",
#         "option_b": "2016",
#         "option_c": "2017",
#         "option_d": "2018",
#         "correct": "C"
#     },
#     {
#         "question": "Which international group will be hosted by India in 2026 with the theme related to resilience and cooperation?",
#         "option_a": "G7",
#         "option_b": "BRICS",
#         "option_c": "ASEAN",
#         "option_d": "OECD",
#         "correct": "B"
#     },
#     {
#         "question": "India upgraded its relations with which European country to a 'Special Global Strategic Partnership'?",
#         "option_a": "Germany",
#         "option_b": "France",
#         "option_c": "Italy",
#         "option_d": "Spain",
#         "correct": "B"
#     },
#     {
#         "question": "Which sector is receiving major policy focus under India’s Semiconductor Mission?",
#         "option_a": "Textile manufacturing",
#         "option_b": "Chip manufacturing",
#         "option_c": "Automobile production",
#         "option_d": "Aerospace engineering",
#         "correct": "B"
#     },
#     {
#         "question": "Who won the ICC Men's Cricket World Cup 2023?",
#         "option_a": "India",
#         "option_b": "England",
#         "option_c": "Australia",
#         "option_d": "New Zealand",
#         "correct": "C"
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
