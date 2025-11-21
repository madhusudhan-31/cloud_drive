from drive_app.models import File

def fix_paths():
    all_files = File.objects.all()
    for f in all_files:
        if "uploads/" in f.file.name:
            f.file.name = f.file.name.replace("uploads/", "user_files/")
            f.save()
            print("Fixed:", f.file.name)
