# 📱 SocialApp — Complete Setup Guide (Windows)
## Django + Python | Step by Step Hindi Guide

---

## 🗂️ FOLDER STRUCTURE — Aisa Banega

```
Desktop/
└── SocialApp/
    ├── manage.py
    ├── db.sqlite3          ← Database (auto banta hai)
    ├── media/              ← Uploaded images
    ├── config/
    │   ├── __init__.py
    │   ├── settings.py
    │   └── urls.py
    └── social/
        ├── __init__.py
        ├── models.py
        ├── views.py
        ├── forms.py
        ├── urls.py
        ├── templates/
        │   ├── base.html
        │   ├── feed.html
        │   ├── profile.html
        │   ├── login.html
        │   ├── register.html
        │   ├── edit_profile.html
        │   └── search.html
        └── static/
            ├── css/
            │   └── style.css
            └── js/
                └── main.js
```

---

## ✅ STEP 1 — Python Install Karo

1. Browser mein jao: **https://www.python.org/downloads/**
2. **"Download Python 3.12"** button click karo
3. `.exe` file run karo
4. ⚠️ **IMPORTANT:** Install karte waqt neeche "Add Python to PATH" checkbox zaroor tick karo!
5. "Install Now" click karo

### Verify karo (CMD mein):
```
python --version
```
Output: `Python 3.12.x` dikhna chahiye

---

## ✅ STEP 2 — Project Folder Banao

**Windows + R** dabao → `cmd` type karo → Enter

CMD mein ye commands ek ek karke chalao:

```bash
cd Desktop
mkdir SocialApp
cd SocialApp
mkdir config
mkdir social
mkdir social\templates
mkdir social\static
mkdir social\static\css
mkdir social\static\js
mkdir media
```

---

## ✅ STEP 3 — Virtual Environment Banao

```bash
python -m venv venv
```

### Activate karo:
```bash
venv\Scripts\activate
```

Ab CMD mein `(venv)` dikhega — matlab active ho gaya! ✅

---

## ✅ STEP 4 — Django Install Karo

```bash
pip install django pillow
```

Wait karo... install ho raha hai (1-2 minute)

### Verify:
```bash
django-admin --version
```
Output: `5.x.x` dikhna chahiye

---

## ✅ STEP 5 — Django Project Banao

```bash
django-admin startproject config .
django-admin startapp social
```

Ab tumhara folder structure ready hai!

---

## ✅ STEP 6 — Files Copy Karo (Code Paste Karo)

Ab jo files maine di hain unhe copy karna hai:

### VS Code Install Karo (Recommended):
1. **https://code.visualstudio.com** se download karo
2. Install karo
3. CMD mein type karo: `code .` (dot ke saath)
4. VS Code mein SocialApp folder khulega

### Files Copy Karne Ki List:

| File | Kahan Copy Karo |
|------|-----------------|
| `models.py` | `social/models.py` |
| `views.py` | `social/views.py` |
| `forms.py` | `social/forms.py` |
| `urls.py` | `social/urls.py` |
| `settings.py` content | `config/settings.py` |
| `config_urls.py` content | `config/urls.py` |
| `base.html` | `social/templates/base.html` |
| `feed.html` | `social/templates/feed.html` |
| `profile.html` | `social/templates/profile.html` |
| `login.html` | `social/templates/login.html` |
| `register.html` | `social/templates/register.html` |
| `edit_profile.html` | `social/templates/edit_profile.html` |
| `search.html` | `social/templates/search.html` |
| `style.css` | `social/static/css/style.css` |
| `main.js` | `social/static/js/main.js` |

---

## ✅ STEP 7 — __init__.py Files Banao

CMD mein:
```bash
type nul > config\__init__.py
type nul > social\__init__.py
```

---

## ✅ STEP 8 — Database Banao

```bash
python manage.py makemigrations
python manage.py migrate
```

Output mein `OK` dikhna chahiye ✅

---

## ✅ STEP 9 — Admin User Banao

```bash
python manage.py createsuperuser
```

Puchega:
- Username: `admin` (ya apna naam)
- Email: (Enter dabao skip karne ke liye)
- Password: apna password (screen par nahi dikhega, normal hai)

---

## ✅ STEP 10 — Server Chalao! 🚀

```bash
python manage.py runserver
```

Output:
```
Starting development server at http://127.0.0.1:8000/
```

### Browser mein kholo:
- 🏠 App: **http://127.0.0.1:8000/**
- ⚙️ Admin: **http://127.0.0.1:8000/admin/**

---

## 🎯 APP KA USE KAISE KARO

1. **http://127.0.0.1:8000/register/** → Naya account banao
2. **Login** karo
3. **Post** banao
4. **Search** mein dusre users dhundho
5. **Follow** karo
6. **Like & Comment** karo

---

## ❌ COMMON ERRORS & SOLUTIONS

### Error: `ModuleNotFoundError: No module named 'PIL'`
```bash
pip install pillow
```

### Error: `TemplateDoesNotExist`
→ Check karo: `config/settings.py` mein INSTALLED_APPS mein `'social'` hai ya nahi

### Error: `Table not found`
```bash
python manage.py migrate
```

### Error: `Port already in use`
```bash
python manage.py runserver 8080
```
Phir `http://127.0.0.1:8080/` open karo

### Error: `venv not activated`
```bash
venv\Scripts\activate
```

---

## 💾 PROJECT SAVE KAISE KARO

### Option 1: Zip File (Easy)
1. `SocialApp` folder par Right Click
2. "Send to" → "Compressed (zipped) folder"
3. Zip file ready! USB ya Google Drive mein copy karo

### Option 2: GitHub (Professional - Recommended)

#### GitHub Setup:
1. **https://github.com** par account banao
2. "New Repository" click karo
3. Naam do: `social-media-app`
4. "Create repository" click karo

#### CMD mein:
```bash
git init
git add .
git commit -m "Initial commit - SocialApp"
git branch -M main
git remote add origin https://github.com/TUMHARA_USERNAME/social-media-app.git
git push -u origin main
```

#### Dobara kisi aur PC par download karne ke liye:
```bash
git clone https://github.com/TUMHARA_USERNAME/social-media-app.git
cd social-media-app
python -m venv venv
venv\Scripts\activate
pip install django pillow
python manage.py migrate
python manage.py runserver
```

---

## 📋 FEATURES SUMMARY

| Feature | Status |
|---------|--------|
| ✅ User Registration | Done |
| ✅ User Login/Logout | Done |
| ✅ User Profiles | Done |
| ✅ Profile Edit (bio, avatar) | Done |
| ✅ Create Posts (text + image) | Done |
| ✅ Like Posts | Done |
| ✅ Comment on Posts | Done |
| ✅ Follow/Unfollow Users | Done |
| ✅ Personalized Feed | Done |
| ✅ Search Users & Posts | Done |
| ✅ Admin Panel | Done |

---

## 🚀 NEXT STEPS (Future Features)

- [ ] Notifications system
- [ ] Direct Messages (DM)
- [ ] Stories (24hr posts)
- [ ] Hashtags
- [ ] Deploy on Heroku/Railway (Live website)

---

**Made with ❤️ — SocialApp v1.0**
