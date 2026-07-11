from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Max, Min, Count
from .models import Category, SubCategory, Quiz, Question, QuizHistory, UserAnswer
from .forms import QuizGenerationForm
from .chatbot import get_gemini_response
import json, re


# ---------------------------
# Generate quiz via Gemini
# ---------------------------
@login_required
def quiz_generate(request):
    raw_response = None
    error_msg = None
    questions_data = None

    if request.method == "POST":
        form = QuizGenerationForm(request.POST)
        if form.is_valid():
            title = form.cleaned_data["title"]
            description = form.cleaned_data["description"]
            category_name = form.cleaned_data["category"]
            subcategory_name = form.cleaned_data["subcategory"]

            category, _ = Category.objects.get_or_create(name=category_name)
            subcategory = None
            if subcategory_name:
                subcategory, _ = SubCategory.objects.get_or_create(
                    name=subcategory_name, category=category
                )

            prompt = f"""
            Generate 10 multiple-choice questions on the title '{title}'
            with description '{description}', category '{category_name}', subcategory '{subcategory_name}'.
            Each question must have:
            - a question
            - 4 options: option_a, option_b, option_c, option_d
            - correct_answer with (A/B/C/D)
            Return strictly as JSON array:
            [
              {{
                "text": "Question text",
                "option_a": "Answer A",
                "option_b": "Answer B",
                "option_c": "Answer C",
                "option_d": "Answer D",
                "correct_answer": "A"
              }}
            ]
            """

            raw_response = get_gemini_response(prompt)
            if not raw_response or raw_response.strip() == "":
                error_msg = "Chatbot returned empty response."
            else:
                try:
                    json_str = re.search(r'\[.*\]', raw_response, re.S).group()
                    questions_data = json.loads(json_str)
                except Exception as e:
                    error_msg = f"Failed to parse Gemini JSON: {e}"

            if not error_msg and questions_data:
                # Create the quiz first
                quiz = Quiz.objects.create(
                    title=f"{title} Quiz",
                    description=f"Quiz on {description}",
                    category=category,
                    subcategory=subcategory,
                )

                # Create questions for the quiz
                for q in questions_data:
                    Question.objects.create(
                        quiz=quiz,
                        text=q.get("text", ""),
                        option_a=q.get("option_a", ""),
                        option_b=q.get("option_b", ""),
                        option_c=q.get("option_c", ""),
                        option_d=q.get("option_d", ""),
                        correct_answer=q.get("correct_answer", "A"),
                    )
                return redirect("take_quiz", quiz_id=quiz.id)
    else:
        form = QuizGenerationForm()

    return render(request, "quiz_generate.html", {
        "form": form,
        "raw_response": raw_response,
        "error": error_msg
    })


# ---------------------------
# Take quiz (one question at a time)
# ---------------------------
@login_required
def take_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = list(quiz.questions.all().order_by("id"))
    total_questions = len(questions)
    current_index = request.session.get(f"quiz_{quiz_id}_current_index", 0)
    user_answers = request.session.get(f"quiz_{quiz_id}_answers", {})

    if request.method == "POST":
        action = request.POST.get("action")
        selected_answer = request.POST.get("answer", "")
        user_answers[str(current_index)] = selected_answer
        request.session[f"quiz_{quiz_id}_answers"] = user_answers

        # Navigation
        if action == "next" and current_index < total_questions - 1:
            current_index += 1
        elif action == "prev" and current_index > 0:
            current_index -= 1
        elif action == "submit":
            # Save history
            history = QuizHistory.objects.create(
                user=request.user,
                quiz=quiz,
                total_questions=total_questions,
            )
            correct_count = 0
            for idx, question in enumerate(questions):
                selected = user_answers.get(str(idx), "")
                is_correct = selected == question.correct_answer
                if is_correct:
                    correct_count += 1
                UserAnswer.objects.create(
                    history=history,
                    question=question,
                    selected_option=selected,
                    is_correct=is_correct
                )
            history.correct_answers = correct_count
            history.score = (correct_count / total_questions) * 100
            history.completed_at = timezone.now()
            history.save()

            # Clear session
            request.session.pop(f"quiz_{quiz_id}_current_index", None)
            request.session.pop(f"quiz_{quiz_id}_answers", None)
            return redirect("quiz_result", history_id=history.id)

        # Save updated index
        request.session[f"quiz_{quiz_id}_current_index"] = current_index

    question = questions[current_index]
    selected_answer = user_answers.get(str(current_index), "")

    return render(request, "take_quiz.html", {
        "quiz": quiz,
        "question": question,
        "current_index": current_index,
        "total_questions": total_questions,
        "selected_answer": selected_answer
    })


# ---------------------------
# Quiz result
# ---------------------------
@login_required
def quiz_result(request, history_id):
    history = get_object_or_404(QuizHistory, id=history_id, user=request.user)
    user_answers = {ua.question.id: ua.selected_option for ua in history.user_answers.all()}

    questions_with_answers = []
    for q in history.quiz.questions.all():
        q.user_selected = user_answers.get(q.id, None)
        questions_with_answers.append(q)

    return render(request, "quiz_result.html", {
        "history": history,
        "questions": questions_with_answers,
    })


# ---------------------------
# Quiz history
# ---------------------------
@login_required
def quiz_history(request):
    histories = QuizHistory.objects.filter(user=request.user).order_by('-completed_at')
    return render(request, "quiz_history.html", {
        "histories": histories
    })


# ---------------------------
# Quiz statistics (with category analysis)
# ---------------------------
@login_required
def quiz_statistics(request):
    histories = QuizHistory.objects.filter(user=request.user)

    total_quizzes = histories.count()
    total_questions = sum(h.total_questions for h in histories)
    total_correct = sum(h.correct_answers for h in histories)
    avg_score = histories.aggregate(avg=Avg("score"))["avg"] or 0
    best_score = histories.aggregate(max=Max("score"))["max"] or 0
    worst_score = histories.aggregate(min=Min("score"))["min"] or 0

    # Performance by category
    category_stats = (
        histories.values("quiz__category__name")
        .annotate(
            quizzes_taken=Count("id"),
            avg_score=Avg("score"),
        )
        .order_by("-avg_score")
    )

    return render(request, "quiz_statistics.html", {
        "total_quizzes": total_quizzes,
        "total_questions": total_questions,
        "total_correct": total_correct,
        "avg_score": round(avg_score, 2),
        "best_score": round(best_score, 2),
        "worst_score": round(worst_score, 2),
        "category_stats": category_stats,
        "histories": histories[:5],
    })

from django.http import JsonResponse
from .bot import ask_chatbot

def chatbot_page(request):
    return render(request, "chat.html")

def chatbot_api(request):
    q = request.GET.get("q", "").strip()
    if not q:
        return JsonResponse({"error": "No question provided"}, status=400)

    result = ask_chatbot(q)  # result should be {"answer": "...", "sources": [...]}
    # Normalize result just in case
    answer = result.get("answer") if isinstance(result, dict) else str(result)
    sources = result.get("sources") if isinstance(result, dict) else []
    return JsonResponse({"answer": answer, "sources": sources})

