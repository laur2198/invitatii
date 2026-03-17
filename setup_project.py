import os

# Structura profesională pe care o vom crea
folders = [
    "apps",
    "apps/common",
    "apps/accounts",
    "apps/events",    # Invitații, Template-uri
    "apps/guests",    # RSVP, Mese
    "apps/finance",   # Buget
    "apps/gallery",   # Foto/Video
    "apps/website",   # Pagini publice (Contact, Home)
]

files = {
    "apps/__init__.py": "",
    
    # Common
    "apps/common/__init__.py": "",
    "apps/common/utils.py": "",
    
    # Accounts
    "apps/accounts/__init__.py": "",
    "apps/accounts/models.py": "",
    "apps/accounts/views.py": "",
    "apps/accounts/urls.py": "",
    
    # Events
    "apps/events/__init__.py": "",
    "apps/events/models.py": "",
    "apps/events/forms.py": "",
    "apps/events/views.py": "",
    "apps/events/urls.py": "",
    "apps/events/services.py": "", # Business Logic
    
    # Guests
    "apps/guests/__init__.py": "",
    "apps/guests/models.py": "",
    "apps/guests/views.py": "",
    "apps/guests/urls.py": "",
    "apps/guests/services.py": "",
    
    # Finance
    "apps/finance/__init__.py": "",
    "apps/finance/models.py": "",
    "apps/finance/forms.py": "",
    "apps/finance/views.py": "",
    "apps/finance/urls.py": "",
    "apps/finance/services.py": "",

    # Gallery
    "apps/gallery/__init__.py": "",
    "apps/gallery/models.py": "",
    "apps/gallery/views.py": "",
    "apps/gallery/urls.py": "",
    "apps/gallery/services.py": "",
    
    # Website
    "apps/website/__init__.py": "",
    "apps/website/models.py": "",
    "apps/website/views.py": "",
    "apps/website/urls.py": "",
}

def setup():
    print("🚧 Generare structură foldere...")
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"✅ Folder creat: {folder}")

    print("\n📄 Generare fișiere goale...")
    for path, content in files.items():
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"✅ Fișier creat: {path}")
        else:
            print(f"⚠️  Exista deja: {path}")

    print("\n🚀 Structura este gata! Putem începe să mutăm codul.")

if __name__ == "__main__":
    setup()