from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.decorators import login_required
from .models import File, Folder,UserFile
from .forms import FileUploadForm, FolderForm
from django.http import FileResponse, Http404
from django.db.models import Sum, Q
from django.contrib import messages
from django.contrib.auth import login
import os
import random
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.http import JsonResponse

from django.conf import settings



# SIGNUP
def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('drive_app:dashboard')
    else:
        form = UserCreationForm()

    return render(request, 'drive_app/signup.html', {'form': form})


# LOGIN
def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('drive_app:dashboard')

    else:
        form = AuthenticationForm()

    return render(request, 'drive_app/login.html', {'form': form})


# LOGOUT
def logout_view(request):
    logout(request)
    return redirect('drive_app:login')


# HOME (Previously dashboard)
@login_required
def dashboard(request):
    q = request.GET.get('q', '')

    if q:
        files = File.objects.filter(user=request.user).filter(
            Q(name__icontains=q) | Q(folder__name__icontains=q)
        )
    else:
        files = File.objects.filter(user=request.user, folder__isnull=True)

    # FIXED → removed parent__isnull=True
    folders = Folder.objects.filter(user=request.user)

    total_kb = File.objects.filter(user=request.user).aggregate(total=Sum('size'))['total'] or 0
    total_mb = round(total_kb / 1024, 2)

    return render(request, 'drive_app/dashboard.html', {
        'folders': folders,
        'files': files,
        'query': q,
        'total_kb': total_kb,
        'total_mb': total_mb
    })


# FOLDER VIEW
@login_required
def folder_view(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id, user=request.user)
    subfolders = folder.children.all()
    files = File.objects.filter(user=request.user, folder=folder)

    return render(request, 'drive_app/folder_view.html', {
        'folder': folder,
        'folders': subfolders,
        'files': files
    })


# UPLOAD FILE
@login_required
@login_required
def upload_file(request):
    if request.method == 'POST':
        form = FileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            f = form.save(commit=False)
            f.user = request.user

            uploaded = request.FILES['file']
            f.name = uploaded.name
            f.size = uploaded.size / 1024  # KB

            # FIX PATH
            f.file.name = "user_files/" + uploaded.name

            f.save()
            return redirect('drive_app:dashboard')
    else:
        form = FileUploadForm()

    return render(request, 'drive_app/upload.html', {'form': form})



# PREVIEW FILE
@login_required
def preview_file(request, file_id):
    file = get_object_or_404(File, id=file_id, user=request.user)


    context = {
        "file": file,
        "file_name": file.file.name.split('/')[-1],
        "file_size": round(file.file.size / 1024, 2),
        "file_type": file.file.name.split('.')[-1].upper(),
        "uploaded_on": file.uploaded_at,
    }

    return render(request, "drive_app/preview.html", context)

@login_required
def delete_file(request, id):
    file = get_object_or_404(File, id=id, user=request.user)

    folder_id = file.folder.id if file.folder else None

    if file.file:
        file.file.delete()

    file.delete()

    messages.success(request, "File deleted successfully!")

    if folder_id:
        return redirect('drive_app:folder_view', folder_id=folder_id)
    else:
        return redirect('drive_app:dashboard')





# DOWNLOAD FILE
@login_required
def download_file(request, id):
    try:
        file = File.objects.get(id=id, user=request.user)
        return FileResponse(file.file.open('rb'), as_attachment=True, filename=file.name)
    except File.DoesNotExist:
        raise Http404






# CREATE FOLDER
@login_required
def create_folder(request, parent_id=None):
    parent_folder = None

    # Check if we are creating a subfolder
    if parent_id:
        parent_folder = get_object_or_404(Folder, id=parent_id, user=request.user)

    if request.method == 'POST':
        name = request.POST.get("name")

        if not name.strip():
            messages.error(request, "Folder name cannot be empty!")
            return redirect(request.path)

        Folder.objects.create(
            user=request.user,
            name=name,
            parent=parent_folder
        )

        # Redirect back to folder where folder was created
        if parent_folder:
            return redirect('drive_app:folder_view', folder_id=parent_folder.id)
        else:
            return redirect('drive_app:dashboard')

    # GET → Show form
    return render(request, 'drive_app/create_folder.html', {
        'parent': parent_folder
    })

@login_required
def rename_folder(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id, user=request.user)

    if request.method == "POST":
        new_name = request.POST.get("name")
        if new_name:
            folder.name = new_name
            folder.save()
            messages.success(request, "Folder renamed successfully!")
        return redirect('drive_app:folder_view', folder_id=folder.id)

    return render(request, "drive_app/rename_folder.html", {"folder": folder})
@login_required
def delete_folder(request, folder_id):
    folder = get_object_or_404(Folder, id=folder_id, user=request.user)

    # delete all files inside folder
    files = File.objects.filter(folder=folder)
    for f in files:
        f.file.delete()
        f.delete()

    # delete folder itself
    folder.delete()

    messages.success(request, "Folder deleted successfully!")
    return redirect('drive_app:dashboard')
@login_required
@login_required
def rename_file(request, file_id):
    file = get_object_or_404(File, id=file_id, user=request.user)

    if request.method == "POST":
        new_name = request.POST.get("new_name")

        ext = os.path.splitext(file.file.name)[1]
        new_filename = new_name + ext

        old_path = file.file.path

        new_path = os.path.join(settings.MEDIA_ROOT, "user_files", new_filename)

        # FIX: if old path is inside uploads/, correct it
        if "uploads/" in file.file.name:
            old_path = old_path.replace("uploads", "user_files")

        os.rename(old_path, new_path)

        file.file.name = "user_files/" + new_filename
        file.name = new_filename
        file.save()
        return redirect("drive_app:preview", file_id=file.id)


    return render(request, "drive_app/rename_file.html", {"file": file})

def email_signup(request):
    if request.method == "POST":
        email = request.POST.get("email")
        
        otp = random.randint(100000, 999999)
        request.session['signup_otp'] = otp
        request.session['signup_email'] = email

        send_mail(
            subject="Your Signup OTP",
            message=f"Your OTP is: {otp}",
            from_email="yourgmail@gmail.com",
            recipient_list=[email],
        )

        return redirect("drive_app:verify_otp")


    return render(request, "drive_app/email_signup.html")
def verify_otp(request):
    if request.method == "POST":
        user_otp = request.POST.get("otp")
        real_otp = str(request.session.get("signup_otp"))

        if user_otp == real_otp:
            return redirect("drive_app:set_password")
        else:
            messages.error(request, "Invalid OTP")

    return render(request, "drive_app/verify_otp.html")

def set_password(request):
    if request.method == 'POST':
        password = request.POST['password']
        email = request.session.get('signup_email')

        user = User.objects.get(username=email)
        user.set_password(password)
        user.save()

        del request.session['signup_email']

        return redirect('drive_app:login')

    return render(request, 'drive_app/set_password.html')
