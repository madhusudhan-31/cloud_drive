from django.urls import path
from . import views

app_name = 'drive_app'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('folder/<int:folder_id>/', views.folder_view, name='folder_view'),
    path('upload/', views.upload_file, name='upload'),
path("preview/<int:file_id>/", views.preview_file, name="preview"),
    path('delete/<int:id>/', views.delete_file, name='delete_file'),
    path('download/<int:id>/', views.download_file, name='download'),
    path('create_folder/', views.create_folder, name='create_folder'),
path('create_folder/<int:parent_id>/', views.create_folder, name='create_subfolder'),
path("file/<int:file_id>/rename/", views.rename_file, name="rename_file"),




    # auth
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('folder/<int:folder_id>/rename/', views.rename_folder, name='rename_folder'),
path('folder/<int:folder_id>/delete/', views.delete_folder, name='delete_folder'),
path('email-signup/', views.email_signup, name='email_signup'),
path("set-password/", views.set_password, name="set_password"),

    path("verify-otp/", views.verify_otp, name="verify_otp"),

]
