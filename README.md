# 🌿 GreenAI — Django Web Application

GreenAI is a Django-based web application focused on sustainability, innovation, and AI-driven solutions. This guide will help you set up the project on your local machine.

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/samuelcromwell/GreenAI.git
cd GreenAI
```

---

### 2. Create a Virtual Environment

Use Python 3.12 or newer and `venv` to manage your Python dependencies:

```bash
python3 -m venv .venv
```

---

The VS Code workspace uses `.venv` for Python imports and terminal activation.
If VS Code previously selected another interpreter, run **Python: Select
Interpreter** and choose this project’s `.venv`, then reload the window.

### 3. Activate the Virtual Environment

- On **Linux/macOS**:
  ```bash
  source .venv/bin/activate
  ```

- On **Windows**:
  ```cmd
  .\.venv\Scripts\activate
  ```

---

### 4. Install Dependencies

Make sure you're inside the virtual environment, then run:

```bash
pip install -r requirements.txt
```

Pillow is temporarily pinned to upstream commit
`f1d7ae17507a9131ee5f7599dd045a6ef4d40e08` to fix
[GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9).
This builds Pillow from source and requires a C compiler, Python development
headers, and JPEG/zlib development libraries (on Ubuntu: `build-essential
python3-dev libjpeg-dev zlib1g-dev`). Replace the source pin with `pillow==13.1.0`
once that fixed release is available on the package index. Run the crash regression
with `python -m unittest website.tests`.

Copy `.env.example` to `.env` and set `DJANGO_SECRET_KEY` to a new random value before running Django. You can generate one with:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

For local development, set `DJANGO_DEBUG=True`. In production, keep it `False`, set `DJANGO_ALLOWED_HOSTS` to your domain names, and configure the email and reCAPTCHA credentials through your host's environment settings.

Credentials previously committed to this repository must be revoked and replaced, including the Gmail app password, reCAPTCHA secret, and Django secret key. Replacing the Django key invalidates existing signed sessions. Removing values from the current files does not remove them from Git history.

After updating dependencies, run `python -m pip check`, `python manage.py check`, and `python manage.py test`. Audit the pinned requirements with `pip-audit -r requirements.txt` before deployment.

### Render deployment

For an existing Render service, open **Environment**, add `DJANGO_SECRET_KEY`
using a generated random value, and select **Save, rebuild, and deploy**. Generate
the value locally with `python -c "import secrets; print(secrets.token_urlsafe(64))"`.
Keep this value persistent across deployments. Set `DJANGO_DEBUG=False` and add
any custom domains to `DJANGO_ALLOWED_HOSTS` (comma-separated). The Render service
hostname is allowed automatically.

The included `render.yaml` generates the secret when provisioning through a Render
Blueprint. A normal Git push to an existing service does not apply Blueprint
environment variables; set the missing variable in that service's dashboard.

Admin image uploads are served under `/media/`, with cached display previews.
Original files remain in `MEDIA_ROOT`; `?width=240`, `480`, `960`, or `1600`
selects the preview size. Configure `DJANGO_MEDIA_ROOT` to a persistent disk path
for uploads that must survive Render redeployments. Copy existing `media/` files
to that disk before switching the path. The default repository media directory
restores the images already tracked in Git, but new admin uploads on Render's
ephemeral filesystem do not survive a redeploy. Preview caches can be regenerated.

---

### 5. Run Migrations

Before running the server, apply the database migrations:

```bash
python manage.py migrate
```

---

### 6. Run the Development Server

```bash
python manage.py runserver
```

Then open your browser and go to:
```
http://127.0.0.1:8000/
```

---

## 🔐 Admin Panel

To access the Django admin panel, visit:

```
http://127.0.0.1:8000/admin/
```

Create your own administrator account with a unique password:

```bash
python manage.py createsuperuser
```

If you previously used the credentials published here, change that account's password immediately.

---
## 🧩 Dynamic Admin Content
You can manage and update content dynamically from the Django Admin Dashboard, including:

✅ Blogs

✅ Sustainability Articles

✅ Team Members

✅ FAQs

✅ Products

✅ Solutions

✅ Opportunities

✅ Investors

✅ Case Studies

✅ Whitepapers

✅ Reviews

✅ Subscribers

✅ Feedbacks

✅ Footer Galleries

✅ Initiatives

✅ Contacts

✅ CSR Entries

The Django Admin Panel has been enhanced with Jazzmin to provide a cleaner and more modern UI.

## 📁 Project Structure

```bash
GreenAI/
├── manage.py
├── requirements.txt
├── GreenAI/           
└── website/          
```

---

## 🛠️ Technologies Used

- Django (Python)
- HTML/CSS/JS
- SQLite3 (Default DB)
- Bootstrap / Tailwind (For frontend styling)
- Cloudinary (for image hosting)

---

## 💬 Feedback or Contributions?

Feel free to open issues or contribute via pull requests.

---

© 2025 GreenAI — Built by [Samuel Cromwell Musa](https://github.com/samuelcromwell)


### Footer and news image previews

Footer and news uploads saved in admin now prepare their display previews before
visitors request them. News cards select 480px or 960px previews according to the
screen size; footer thumbnails keep their compact 240px previews. Originals
are preserved. Saving an image takes slightly longer while previews are encoded.

After deployment, prepare existing uploads with:

```bash
python manage.py warm_image_previews
```

Run this again if the preview cache is cleared. Keep `DJANGO_MEDIA_PREVIEW_ROOT`
on persistent storage to preserve prepared previews across restarts.
