from django.urls import path
from . import views 

urlpatterns = [
    path('generate/', views.quiz_generate, name='quiz_generate'),
    path('take/<int:quiz_id>/', views.take_quiz, name='take_quiz'),
    path('result/<int:history_id>/', views.quiz_result, name='quiz_result'),
    path('history/', views.quiz_history, name='quiz_history'),
    path("statistics/", views.quiz_statistics, name="quiz_statistics"),
    path("chat/", views.chatbot_page, name="chat_page"),
    path("chatbot_api/", views.chatbot_api, name="chatbot_api"),
    
]
