from django.db import migrations

# question, answer, on the home page
QUESTIONS = [
    (
        "Is the online price final?",
        "It is an estimate from the rooms you enter. If the place needs more work than usual, we tell you the new "
        "price before we start.",
        True,
    ),
    (
        "Do I need to be home?",
        "No. You can leave a key or a lockbox code with the office after your booking is confirmed.",
        True,
    ),
    (
        "Can you clean for an end of lease inspection?",
        "Yes. Choose End of lease in the calculator and add the oven or inside windows if your agent asks for them.",
        True,
    ),
    (
        "Can I move my booking?",
        "Yes. Call the office the day before and we will find another arrival window.",
        True,
    ),
    (
        "When is my booking confirmed?",
        "After you send the form, you get a booking number and your time is held. We check the request, and you get an "
        "email when it is confirmed.",
        False,
    ),
    (
        "Can I book for today?",
        "Not on the website. The earliest day in the booking form is tomorrow.",
        False,
    ),
    (
        "Why do you only ask for my suburb?",
        "The suburb is enough to check that we can come to you. We ask for the street address after your booking is "
        "confirmed.",
        False,
    ),
    (
        "Do regular cleans cost less?",
        "Yes. Choose weekly, fortnightly or monthly house cleaning in the calculator and you see the lower price "
        "straight away.",
        False,
    ),
    (
        "How do I get a price for an office?",
        "Message us on WhatsApp with the suburb, the rough size and how often you need a clean. We quote each site "
        "separately.",
        False,
    ),
    (
        "My suburb is not on your list. Can you still come?",
        "Ask us. Call or send a WhatsApp message with your suburb and the type of clean, and we will tell you.",
        False,
    ),
]


def load(apps, schema_editor):
    Question = apps.get_model("website", "Question")
    for order, (question, answer, on_home) in enumerate(QUESTIONS, start=1):
        Question.objects.create(question=question, answer=answer, on_home=on_home, order=order)


class Migration(migrations.Migration):
    dependencies = [("website", "0003_questions_posts_photos")]

    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
